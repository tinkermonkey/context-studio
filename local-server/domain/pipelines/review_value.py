"""
What each extraction pipeline saves the person reviewing it (#1616).

A pipeline is worth running when people keep most of what it proposes, change
few classes, add few elements it missed, and spend little time per element they
keep. Those are measured here from normal reviews: the decisions people took on
individual extraction proposals (gold, `domain.versioning.gold`), grouped by the
origin each decision copied from its proposal (implementation, configuration
and its version, digest, model), or its proposal's own origin for a decision
recorded before decisions copied it, with the cost the proposal's run recorded.

Only individual creates are counted: a decision on a relationship has no class
to change, and its time is not part of minutes per kept element. Only a
person's decisions count (decided_by "user"): the approval policy's take no
review time. The report holds totals only, never elements, so a holdout
benchmark document's errors never show (its gold check counts in aggregate).

A from-scratch review (`domain.pipelines.from_scratch`) has its own origin
and is the baseline: its row comes first, flagged, and is left out of the
total, which is over the pipelines' reviews alone. Everything in it is added,
so its minutes per kept element is the time a person takes to model a source
unaided.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import TYPE_CHECKING, Iterable, Mapping

from domain.pipelines.from_scratch import is_from_scratch
from domain.pipelines.ports import PipelineRunRepository
from domain.versioning.gold import (
    DECIDED_BY_USER,
    DecisionFilter,
    DecisionKind,
    ProposalDecision,
    by_operation,
)
from domain.versioning.proposals import (
    INDIVIDUAL_EXTRACTION,
    OperationKind,
    OperationType,
    ProposalOrigin,
)

if TYPE_CHECKING:
    from domain.versioning.proposal_service import ProposalService

# The client_metadata key an extraction run's proposal names its run under
# (domain.pipelines.source_proposals)
RUN_ID = "run_id"


class ElementVerdict(str, Enum):
    """What became of one element in a review, from its pipeline's view."""

    # Applied with the classes it was proposed with (or matched to an
    # individual already in the dataset)
    KEPT = "kept"
    # Applied with other classes
    CLASS_CHANGED = "class_changed"
    # Rejected: not an element (a split rejects the original too)
    REJECTED = "rejected"
    # Added by the reviewer: an element the pipeline missed, or a part of a split
    ADDED = "added"


def element_verdict(decision: ProposalDecision) -> ElementVerdict | None:
    """
    What a decision on an individual create says of its pipeline; None for a
    decision on anything else.

    A decision taken comparing two pipelines' proposals keeps its verdict from
    its own pipeline's view (its copy closed as a duplicate of the other's is
    still kept, or class changed, for this one).
    """
    if decision.kind is not OperationKind.INDIVIDUAL or decision.op is not OperationType.CREATE:
        return None
    if decision.added or decision.proposed.get("split_from"):
        return ElementVerdict.ADDED
    compared = (decision.comparison or {}).get("verdict")
    if compared == "kept":
        return ElementVerdict.KEPT
    if compared == "class_changed":
        return ElementVerdict.CLASS_CHANGED
    if compared == "not_element" or decision.decision is DecisionKind.REJECTED:
        return ElementVerdict.REJECTED
    applied = decision.applied_fields
    if not applied or "class_ids" not in applied:
        # Matched to an existing individual (applied nothing), or edited
        # without touching its classes
        return ElementVerdict.KEPT
    proposed_classes = set((decision.proposed.get("fields") or {}).get("class_ids") or ())
    if set(applied.get("class_ids") or ()) == proposed_classes:
        return ElementVerdict.KEPT
    return ElementVerdict.CLASS_CHANGED


@dataclass(frozen=True)
class ReviewValue:
    """
    What reviews of one pipeline origin (or of all of them) came to.

    Attributes:
        reviews: Proposals a person decided at least one individual of
        kept, class_changed, rejected: The proposed individuals decided so
        added: Individuals the reviewers added (missed, or split out)
        review_ms: The review time recorded on the decisions of timed reviews
            (reviews with any time recorded)
        timed_reviews: How many reviews recorded time
        kept_in_timed_reviews: Individuals kept, class changed or added in them
        cost_usd: What the runs behind the costed reviews cost, each run once
        costed_runs: How many runs recorded a cost
        reasons: Rejection reason code -> how many rejected individuals gave it
            ("none" for a rejection without a code)
    """

    reviews: int = 0
    kept: int = 0
    class_changed: int = 0
    rejected: int = 0
    added: int = 0
    review_ms: int = 0
    timed_reviews: int = 0
    kept_in_timed_reviews: int = 0
    cost_usd: float = 0.0
    costed_runs: int = 0
    reasons: dict[str, int] = field(default_factory=dict)

    @property
    def proposed(self) -> int:
        """The proposed individuals decided: kept, class changed or rejected."""
        return self.kept + self.class_changed + self.rejected

    def share(self, count: int) -> float | None:
        """A count as a share of the proposed individuals decided; None when none were."""
        return count / self.proposed if self.proposed else None

    @property
    def added_per_review(self) -> float | None:
        """Individuals added per review; None without reviews."""
        return self.added / self.reviews if self.reviews else None

    @property
    def minutes_per_kept_element(self) -> float | None:
        """
        Review minutes per individual that ended up in the dataset (kept,
        class changed or added), over timed reviews only; None when no review
        was timed or nothing was kept in them.
        """
        if not self.timed_reviews or not self.kept_in_timed_reviews:
            return None
        return self.review_ms / 60000 / self.kept_in_timed_reviews

    @property
    def cost_per_review_usd(self) -> float | None:
        """What a run cost on average, over the runs that recorded a cost; None when none did."""
        return self.cost_usd / self.costed_runs if self.costed_runs else None


@dataclass(frozen=True)
class OriginValue:
    """The review value of one pipeline origin."""

    origin: ProposalOrigin
    value: ReviewValue

    @property
    def baseline(self) -> bool:
        """Whether this is the from-scratch reviews' row: no pipeline, the baseline."""
        return is_from_scratch(self.origin)


@dataclass(frozen=True)
class ReviewValueReport:
    """
    Attributes:
        decided_from: The start of the period (None: all time)
        total: Over every pipeline origin (the from-scratch baseline left out)
        by_origin: Per origin, the baseline first, then the most reviewed first
    """

    decided_from: datetime | None
    total: ReviewValue
    by_origin: list[OriginValue]


@dataclass(frozen=True)
class ReviewedProposal:
    """
    What the report needs to know of a reviewed proposal: the run that made it,
    what that run cost (None when it recorded no cost), and the origin it
    recorded (None when no pipeline run made it, or it predates origins).
    """

    run_id: str | None
    cost_usd: float | None
    origin: ProposalOrigin | None = None


def _extraction_origin(
    decision: ProposalDecision, proposals: Mapping[str, ReviewedProposal]
) -> ProposalOrigin | None:
    """
    The origin of an individual extraction's decision; None for any other
    decision. A decision recorded before decisions copied their proposal's
    origin takes it from its proposal.
    """
    origin = ProposalOrigin.from_json(decision.origin)
    if origin is None:
        proposal = proposals.get(decision.proposal_id)
        origin = proposal.origin if proposal is not None else None
    return origin if origin is not None and origin.pipeline_type == INDIVIDUAL_EXTRACTION else None


def _origin_key(origin: ProposalOrigin) -> tuple[str, str, int, str]:
    """
    A row's key: the implementation, its configuration version and the model
    (a run may name its own model without a new configuration version). Not
    the digest: a configuration's version changes with its content, and a gold
    check's digest is its document's, so keying on it would give each
    benchmark document (holdout ones too) a row of its own.
    """
    return (
        origin.implementation_id,
        origin.configuration_ref,
        origin.configuration_version,
        origin.model or "",
    )


def review_value(
    decisions: Iterable[ProposalDecision],
    proposals: Mapping[str, ReviewedProposal],
    decided_from: datetime | None = None,
) -> ReviewValueReport:
    """
    Aggregate decisions on individual extraction proposals by origin.

    Args:
        decisions: People's decisions, oldest first; only those on individual
            creates of proposals an individual extraction run made count, and
            only an operation's latest
        proposals: Proposal id -> its run and cost, for the reviewed proposals
        decided_from: The start of the period the decisions were listed from
    """
    by_key: dict[tuple[str, str, int, str], list[ProposalDecision]] = {}
    origins: dict[tuple[str, str, int, str], ProposalOrigin] = {}
    counted: list[ProposalDecision] = []
    for decision in by_operation(list(decisions)).values():
        origin = _extraction_origin(decision, proposals)
        if origin is None or element_verdict(decision) is None:
            continue
        key = _origin_key(origin)
        by_key.setdefault(key, []).append(decision)
        # The latest decision's origin names the group (its model included)
        origins[key] = origin
        if not is_from_scratch(origin):
            counted.append(decision)
    rows = [OriginValue(origins[key], _value(group, proposals)) for key, group in by_key.items()]
    rows.sort(
        key=lambda r: (
            not r.baseline,
            -r.value.reviews,
            r.origin.implementation_id,
            _origin_key(r.origin),
        )
    )
    return ReviewValueReport(decided_from, _value(counted, proposals), rows)


def _value(
    decisions: list[ProposalDecision], proposals: Mapping[str, ReviewedProposal]
) -> ReviewValue:
    verdicts: Counter[ElementVerdict] = Counter()
    reasons: Counter[str] = Counter()
    review_ms: Counter[str] = Counter()
    timed: set[str] = set()
    kept_by_proposal: Counter[str] = Counter()
    for decision in decisions:
        verdict = element_verdict(decision)
        if verdict is None:
            continue
        verdicts[verdict] += 1
        if verdict is ElementVerdict.REJECTED:
            reasons[decision.reason_code.value if decision.reason_code else "none"] += 1
        else:
            kept_by_proposal[decision.proposal_id] += 1
        if decision.review_ms is not None:
            timed.add(decision.proposal_id)
            review_ms[decision.proposal_id] += decision.review_ms
    reviewed = {d.proposal_id for d in decisions}
    runs: dict[str, float] = {}
    for proposal_id in reviewed:
        proposal = proposals.get(proposal_id)
        if proposal is None or proposal.cost_usd is None:
            continue
        runs[proposal.run_id or proposal_id] = proposal.cost_usd
    return ReviewValue(
        reviews=len(reviewed),
        kept=verdicts[ElementVerdict.KEPT],
        class_changed=verdicts[ElementVerdict.CLASS_CHANGED],
        rejected=verdicts[ElementVerdict.REJECTED],
        added=verdicts[ElementVerdict.ADDED],
        review_ms=sum(review_ms[p] for p in timed),
        timed_reviews=len(timed),
        kept_in_timed_reviews=sum(kept_by_proposal[p] for p in timed),
        cost_usd=round(sum(runs.values()), 6),
        costed_runs=len(runs),
        reasons=dict(reasons.most_common()),
    )


def spent_on_run(llm_metadata: Mapping[str, object]) -> float | None:
    """
    What a run cost, every attempt of it included, from its llm_metadata;
    None when its current attempt recorded no cost.
    """
    cost = llm_metadata.get("cost_usd")
    if not isinstance(cost, (int, float)) or isinstance(cost, bool):
        return None
    earlier = llm_metadata.get("earlier_attempts")
    total = float(cost)
    if isinstance(earlier, list):
        for attempt in earlier:
            spent = attempt.get("cost_usd") if isinstance(attempt, dict) else None
            if isinstance(spent, (int, float)) and not isinstance(spent, bool):
                total += float(spent)
    return total


class ReviewValueService:
    """Reports the review value of each extraction pipeline origin."""

    def __init__(self, proposals: "ProposalService", runs: PipelineRunRepository) -> None:
        self._proposals = proposals
        self._runs = runs

    def report(self, days: int | None, now: datetime) -> ReviewValueReport:
        """
        The review value of the decisions people took in the last `days` days
        before `now` (None: all time).

        Raises:
            ValueError: If days is not positive
        """
        if days is not None and days < 1:
            raise ValueError("days must be at least 1")
        decided_from = now - timedelta(days=days) if days is not None else None
        decisions = self._proposals.list_decisions(
            DecisionFilter(
                kind=OperationKind.INDIVIDUAL,
                op=OperationType.CREATE,
                decided_by=DECIDED_BY_USER,
                decided_from=decided_from,
            )
        )
        reviewed = {d.proposal_id for d in decisions}
        return review_value(
            decisions,
            {proposal_id: self._reviewed(proposal_id) for proposal_id in reviewed},
            decided_from,
        )

    def _reviewed(self, proposal_id: str) -> ReviewedProposal:
        """A reviewed proposal's run, that run's cost, and the proposal's origin."""
        proposal = self._proposals.get(proposal_id)
        origin = proposal.origin
        run_id = (proposal.client_metadata or {}).get(RUN_ID)
        if not isinstance(run_id, str) or not run_id:
            return ReviewedProposal(None, None, origin)
        run = self._runs.get(run_id)
        if run is None:
            return ReviewedProposal(run_id, None, origin)
        return ReviewedProposal(run_id, spent_on_run(run.llm_metadata or {}), origin)
