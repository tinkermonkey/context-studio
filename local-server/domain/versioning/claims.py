"""
Claims: atomic statements about a taxonomy, split from reviewer and maintainer notes.

A note often mixes several points ("the definition overlaps X, and attribute y
should be required"). A claim is one of them, naming the entities it affects.
Triage asks a decision model about each claim (is it a real defect, how severe,
how big a fix), and a person may record a verdict that becomes benchmark gold.

A claim changes nothing. It is not a proposal operation: it can name several
entities and outlives any one proposal. Changes come from proposals, which a
claim may later point to.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Optional, Sequence
from uuid import uuid4

from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.ports import OntologyRepository
from domain.versioning.gold import DECIDED_BY_USER

if TYPE_CHECKING:
    # The port module imports the entities below
    from domain.versioning.ports import ClaimRepository

# The refs of the notes a proposal gives: a maintainer's note on an operation,
# a reviewer's decision reason and an advocate's opinion
OPERATION_NOTE_PREFIX = "op:"
DECISION_NOTE_PREFIX = "decision:"
OPINION_NOTE_PREFIX = "opinion:"
# A decision's schema-change claim (#2131) is keyed "decision:<id>#schema": it
# is not split from the decision's reason, so a re-split never retires it
SCHEMA_CHANGE_KEY_SUFFIX = "#schema"


def decision_note_ref(decision_id: str) -> str:
    """The note ref of a decision's reason (and of its schema-change claim)."""
    return f"{DECISION_NOTE_PREFIX}{decision_id}"


def schema_change_key(decision_id: str) -> str:
    """The key of the claim that the schema needs to change, flagged on a decision."""
    return f"{decision_note_ref(decision_id)}{SCHEMA_CHANGE_KEY_SUFFIX}"


# Severity and fix scope are DR's four-level scores, 0 to 3.
#   severity:  0 cosmetic, 1 minor, 2 significant, 3 blocking
#   fix_scope: 0 wording, 1 additive, 2 breaking, 3 roadmap
SCORE_LEVELS = range(0, 4)


class NoteSource(str, Enum):
    """
    Whose note a claim came from: a maintainer's or a reviewer's (people), or an
    agent's (an advocate's concern or a client's own observation), kept apart
    from the people's in gold and measures.
    """

    MAINTAINER = "maintainer"
    REVIEWER = "reviewer"
    AGENT = "agent"


# The notes people wrote: what triage is scored against
HUMAN_SOURCES = (NoteSource.MAINTAINER, NoteSource.REVIEWER)


class Validity(str, Enum):
    """Whether a claim points at a real problem."""

    REAL_DEFECT = "real_defect"
    WORKS_AS_DESIGNED = "works_as_designed"
    JUDGMENT_CALL = "judgment_call"
    OUT_OF_SCOPE = "out_of_scope"


class ClaimState(str, Enum):
    """
    Where a claim stands, from the first matching line:

    - `superseded`: a re-split of its note no longer produced it (stored)
    - `resolved`: an applied proposal operation names it (a rejected, withdrawn
      or reverted one leaves it standing)
    - `not_a_defect`: a person judged it something other than a real defect
    - `judged`: a person judged it a real defect
    - `triaged`: a decision model answered about it
    - `open`: none of the above

    Only superseded is stored; the rest are derived when a claim is read.
    """

    OPEN = "open"
    TRIAGED = "triaged"
    JUDGED = "judged"
    RESOLVED = "resolved"
    NOT_A_DEFECT = "not_a_defect"
    SUPERSEDED = "superseded"


# The states a claim is still waiting on someone in
NEEDS_ATTENTION = (ClaimState.OPEN, ClaimState.TRIAGED, ClaimState.JUDGED)


class ClaimStateFilter(str, Enum):
    """
    Which claims a list shows: the claims in one state, those still needing
    attention (open, triaged and judged: the default of the Claims page and the
    list routes), or all of them, superseded ones included.
    """

    NEEDS_ATTENTION = "needs_attention"
    ALL = "all"
    OPEN = "open"
    TRIAGED = "triaged"
    JUDGED = "judged"
    RESOLVED = "resolved"
    NOT_A_DEFECT = "not_a_defect"
    SUPERSEDED = "superseded"

    def states(self) -> tuple[ClaimState, ...]:
        """The claim states this filter lets through."""
        if self is ClaimStateFilter.NEEDS_ATTENTION:
            return NEEDS_ATTENTION
        if self is ClaimStateFilter.ALL:
            return tuple(ClaimState)
        return (ClaimState(self.value),)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _check_score(name: str, value: Optional[int]) -> None:
    if value is not None and value not in SCORE_LEVELS:
        raise ValueError(f"{name} must be 0 to 3, not {value}")


@dataclass
class ClaimTriage:
    """
    A decision model's answers about one claim.

    Attributes:
        validity: The most likely validity
        validity_probabilities: Probability per validity option
        category: The most likely category (the taxonomy's own vocabulary)
        category_probabilities: Probability per category
        severity, fix_scope: Scores 0 to 3
        addressed_by_proposal: Probability that the pending definition already
            resolves the claim; None when there was no pending definition
        model: The decision model instance that answered
        calibrated: False when the probabilities came from an uncalibrated model
        cost_usd, latency_ms: What the answer cost
        run_id: The triage run, if one produced it
        triaged_at: When
    """

    validity: Validity
    model: str
    validity_probabilities: dict[str, float] = field(default_factory=dict)
    category: Optional[str] = None
    category_probabilities: dict[str, float] = field(default_factory=dict)
    severity: Optional[int] = None
    fix_scope: Optional[int] = None
    addressed_by_proposal: Optional[float] = None
    calibrated: bool = True
    cost_usd: Optional[float] = None
    latency_ms: Optional[float] = None
    run_id: Optional[str] = None
    triaged_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.validity = Validity(self.validity)
        _check_score("severity", self.severity)
        _check_score("fix_scope", self.fix_scope)


@dataclass
class ClaimVerdict:
    """
    A person's judgment of a claim: the gold triage is scored against.

    Attributes:
        validity, category, severity, fix_scope: As in ClaimTriage
        rationale: Why
        adjudicated_by: Who: "user", or an import's name such as "dr-bench-gold"
        adjudicated_at: When
    """

    validity: Validity
    adjudicated_by: str
    rationale: str = ""
    category: Optional[str] = None
    severity: Optional[int] = None
    fix_scope: Optional[int] = None
    adjudicated_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.validity = Validity(self.validity)
        _check_score("severity", self.severity)
        _check_score("fix_scope", self.fix_scope)
        if not self.adjudicated_by.strip():
            raise ValueError("adjudicated_by is required")

    def same_judgment_as(self, other: ClaimVerdict) -> bool:
        """Whether the same person gave the same answer (the time aside)."""
        return (
            self.validity,
            self.category,
            self.severity,
            self.fix_scope,
            self.rationale,
            self.adjudicated_by,
        ) == (
            other.validity,
            other.category,
            other.severity,
            other.fix_scope,
            other.rationale,
            other.adjudicated_by,
        )


@dataclass
class ClaimVerdictEntry:
    """
    One line of a claim's verdict history: a verdict a person gave, or (with no
    validity) the clearing of the verdict before it.

    Attributes:
        validity: What the person judged; None when they cleared the verdict
        adjudicated_by: Who gave or cleared it
        adjudicated_at: When
        rationale, category, severity, fix_scope: As in ClaimVerdict
    """

    validity: Optional[Validity]
    adjudicated_by: str
    adjudicated_at: datetime = field(default_factory=_now)
    rationale: str = ""
    category: Optional[str] = None
    severity: Optional[int] = None
    fix_scope: Optional[int] = None


@dataclass
class Claim:
    """
    One atomic claim about a taxonomy.

    Attributes:
        taxonomy_id: The taxonomy it is about
        key: Stable within the taxonomy: "<note_ref>#<n>" (DR's claim_id)
        text: The claim, in one sentence or two
        note_ref: The note it came from (a client's note id, an operation or a decision)
        note_source: A maintainer's, a reviewer's or an agent's note
        note_agent: The agent that wrote the note (an advocate and its persona
            version, e.g. "Newcomer v2", or a client such as "Claude Code");
            required of an agent's note and of no other. Stored with the note
        note_text: The note's full text (stored once, with the note, and read
            into each claim split from it)
        subject_id: The entity the note was about, if any
        category_hint: The splitter's guess at a category
        affected_ids: The entities the claim names
        unresolved_refs: Names in the claim that matched no entity
        proposed_change: The change the note suggests, if it suggests one
        source_run_id: The run that split it, if one did
        triage: The decision model's answers, once triaged
        verdict: A person's judgment, once given (the latest; None once cleared)
        verdict_history: Every verdict given on the claim and every clearing of
            one, oldest first. Set when the claim is read
        superseded_at: When a re-split of the claim's note no longer produced it;
            None for a current claim
        superseded_by: The run of that re-split, if a run did it
        resolved_by_operation_id: The applied proposal operation that names the
            claim in resolves_claim_ids; None while no such operation applied.
            Set when the claim is read (the proposal's operations own it)
        resolved_by_proposal_id: That operation's proposal
        note_proposal_id: The proposal the claim's note came from, when the note is
            an operation's ("op:<id>") or a decision's ("decision:<id>"); None for
            a client's note. Set when the claim is read
        note_decided_by: Who made the decision the note is the reason for ("user",
            "policy", an agent source); None unless the note is a decision's.
            Set when the claim is read
        note_advocate_id, note_advocate_version: The advocate and the persona
            version whose opinion ("opinion:<id>") the note is; None for any
            other note. Set when the claim is read, so a claim's advocate
            version is one lookup away
        id, created_at, updated_at: Identity and timestamps
    """

    taxonomy_id: str
    key: str
    text: str
    note_ref: str
    note_source: NoteSource
    note_text: Optional[str] = None
    note_agent: Optional[str] = None
    subject_id: Optional[str] = None
    category_hint: Optional[str] = None
    affected_ids: list[str] = field(default_factory=list)
    unresolved_refs: list[str] = field(default_factory=list)
    proposed_change: Optional[str] = None
    source_run_id: Optional[str] = None
    triage: Optional[ClaimTriage] = None
    verdict: Optional[ClaimVerdict] = None
    verdict_history: list[ClaimVerdictEntry] = field(default_factory=list)
    superseded_at: Optional[datetime] = None
    superseded_by: Optional[str] = None
    resolved_by_operation_id: Optional[str] = None
    resolved_by_proposal_id: Optional[str] = None
    note_proposal_id: Optional[str] = None
    note_decided_by: Optional[str] = None
    note_advocate_id: Optional[str] = None
    note_advocate_version: Optional[int] = None
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    @property
    def state(self) -> ClaimState:
        """See ClaimState."""
        if self.superseded_at is not None:
            return ClaimState.SUPERSEDED
        if self.resolved_by_operation_id is not None:
            return ClaimState.RESOLVED
        if self.verdict is not None:
            if self.verdict.validity is Validity.REAL_DEFECT:
                return ClaimState.JUDGED
            return ClaimState.NOT_A_DEFECT
        if self.triage is not None:
            return ClaimState.TRIAGED
        return ClaimState.OPEN

    def __post_init__(self) -> None:
        self.note_source = NoteSource(self.note_source)
        self.key = str(self.key or "").strip()
        self.note_ref = str(self.note_ref or "").strip()
        self.note_agent = str(self.note_agent or "").strip() or None
        if self.note_source is NoteSource.AGENT and self.note_agent is None:
            raise ValueError(f"Claim {self.key}: an agent's note names the agent (note_agent)")
        if self.note_source is not NoteSource.AGENT and self.note_agent is not None:
            raise ValueError(f"Claim {self.key}: only an agent's note names an agent")
        for name in ("key", "text", "note_ref"):
            if not str(getattr(self, name) or "").strip():
                raise ValueError(f"A claim's {name} is required")


@dataclass(frozen=True)
class ClaimFilter:
    """
    Which of a taxonomy's claims to list. Unset fields don't filter.

    Attributes:
        taxonomy_id: The taxonomy
        subject_id: Only claims about this entity
        note_ref: Only claims from this note
        note_sources: Only claims from notes of these sources
        triaged: Only triaged (True) or untriaged (False) claims
        has_verdict: Only claims with (True) or without (False) a verdict
        validity: Only claims whose triage found this validity
        states: Only claims in one of these states; unset, every state but
            superseded (a superseded claim is listed only when asked for)
        proposal_id: Only claims split from a note of this proposal: its
            operations' notes, its decisions' reasons and its advocates' opinions
        keys: Only these claim keys
    """

    taxonomy_id: str
    subject_id: Optional[str] = None
    note_ref: Optional[str] = None
    note_sources: Optional[tuple[NoteSource, ...]] = None
    triaged: Optional[bool] = None
    has_verdict: Optional[bool] = None
    validity: Optional[Validity] = None
    states: Optional[tuple[ClaimState, ...]] = None
    proposal_id: Optional[str] = None
    keys: Optional[tuple[str, ...]] = None


@dataclass(frozen=True)
class RetiredClaims:
    """What retiring a note's claims did: how many were deleted and how many superseded."""

    deleted: int = 0
    superseded: int = 0


class ClaimService:
    """Submit, list, triage and judge a taxonomy's claims."""

    def __init__(self, claims: ClaimRepository, ontology_repo: OntologyRepository) -> None:
        self._claims = claims
        self._repo = ontology_repo

    def submit(self, taxonomy_id: str, claims: Sequence[Claim]) -> list[Claim]:
        """
        Add or replace claims, matched by key within the taxonomy.

        An `affected_ids` entry that names nothing in the taxonomy moves to
        `unresolved_refs`. A replaced claim keeps its id and creation time. When
        its text changes, a claim never triaged or judged is rewritten in place;
        one that was is superseded (kept, with its answers) and the new text is
        a new claim under the same key. A claim that carries `superseded_at` is
        stored as it is, superseded, with its verdict and history (an export read
        back in); it is not matched by key.

        Raises:
            EntityNotFoundError: If the taxonomy doesn't exist
            ValueError: If a claim names another taxonomy or a subject outside
                this one, or two current claims share a key
        """
        self._require_taxonomy(taxonomy_id)
        keys = [c.key for c in claims if c.superseded_at is None]
        duplicates = sorted({k for k in keys if keys.count(k) > 1})
        if duplicates:
            raise ValueError(f"Claim keys repeat: {', '.join(duplicates)}")
        for claim in claims:
            if claim.taxonomy_id != taxonomy_id:
                raise ValueError(f"Claim {claim.key} names another taxonomy")
        known = self._in_taxonomy(
            taxonomy_id,
            {c.subject_id for c in claims if c.subject_id}
            | {i for c in claims for i in c.affected_ids},
        )
        for claim in claims:
            if claim.subject_id and claim.subject_id not in known:
                raise ValueError(
                    f"Claim {claim.key}: subject {claim.subject_id} is not in this taxonomy"
                )
        resolved = [
            replace(
                c,
                affected_ids=list(dict.fromkeys(i for i in c.affected_ids if i in known)),
                unresolved_refs=list(
                    dict.fromkeys(
                        [*c.unresolved_refs, *(i for i in c.affected_ids if i not in known)]
                    )
                ),
            )
            for c in claims
        ]
        return self._claims.upsert(resolved)

    def retire_note_claims(
        self,
        taxonomy_id: str,
        note_ref: str,
        keep_keys: Sequence[str] = (),
        superseded_by: Optional[str] = None,
    ) -> RetiredClaims:
        """
        Retire a note's current claims, except those whose keys are in keep_keys
        and a decision's schema-change claim (#2131), which no split produces.

        A re-split submits its claims first and then retires the keys it no
        longer produced, so a claim it keeps (same key, same text) keeps its
        triage and verdict. A retired claim that was triaged, judged or
        resolved by a proposal is superseded, pointing at the run of the
        re-split; one that never was is deleted.

        Raises:
            EntityNotFoundError: If the taxonomy doesn't exist
        """
        self._require_taxonomy(taxonomy_id)
        kept = list(keep_keys)
        if note_ref.startswith(DECISION_NOTE_PREFIX):
            kept.append(f"{note_ref}{SCHEMA_CHANGE_KEY_SUFFIX}")
        return self._claims.retire_for_note(taxonomy_id, note_ref, kept, superseded_by)

    def in_taxonomy(self, taxonomy_id: str, ids: set[str]) -> set[str]:
        """
        The ids a claim of this taxonomy may name: the taxonomy itself, or one
        of its schemes, classes, attribute definitions, or property definitions
        (a property definition belongs to the taxonomy of a class it joins; one
        joining none is shared).
        """
        return self._in_taxonomy(taxonomy_id, ids)

    def get(self, claim_id: str) -> Claim:
        """
        Raises:
            EntityNotFoundError: If there is no such claim
        """
        claim = self._claims.get(claim_id)
        if claim is None:
            raise EntityNotFoundError("Claim", claim_id)
        return claim

    def list_claims(
        self, filters: ClaimFilter, limit: Optional[int] = None, offset: int = 0
    ) -> list[Claim]:
        """
        The taxonomy's claims, oldest first.

        Raises:
            EntityNotFoundError: If the taxonomy doesn't exist
        """
        self._require_taxonomy(filters.taxonomy_id)
        return self._claims.list_claims(filters, limit, offset)

    def count_claims(self, filters: ClaimFilter) -> int:
        """How many claims `list_claims` would return without a limit."""
        self._require_taxonomy(filters.taxonomy_id)
        return self._claims.count_claims(filters)

    def save_triage(self, claim_id: str, triage: ClaimTriage) -> Claim:
        """
        Record a decision model's answers on a claim.

        Raises:
            EntityNotFoundError: If there is no such claim
        """
        self.get(claim_id)
        self._claims.save_triage(claim_id, triage)
        return self.get(claim_id)

    def set_verdict(self, claim_id: str, verdict: ClaimVerdict) -> Claim:
        """
        Record a person's verdict on a claim. An earlier verdict stays in the
        claim's history. The same person giving the same answer again changes
        nothing.

        Raises:
            EntityNotFoundError: If there is no such claim
        """
        claim = self.get(claim_id)
        if claim.verdict is not None and verdict.same_judgment_as(claim.verdict):
            return claim
        self._claims.set_verdict(claim_id, verdict)
        return self.get(claim_id)

    def clear_verdict(self, claim_id: str, cleared_by: str) -> Claim:
        """
        Clear a claim's verdict. The cleared verdict stays in the claim's
        history, with who cleared it and when.

        Raises:
            EntityNotFoundError: If there is no such claim
            ValueError: If cleared_by is empty
        """
        if not cleared_by.strip():
            raise ValueError("cleared_by is required")
        claim = self.get(claim_id)
        if claim.verdict is None:
            return claim
        self._claims.clear_verdict(claim_id, cleared_by)
        return self.get(claim_id)

    def agree_with_reason(self, claim_id: str, person: str) -> Claim:
        """
        Record a person's verdict on a claim split from their own decision
        reason, following the claim's triage: its validity, category, severity
        and fix scope, with the reason as the rationale. It is the one-click
        form of judging the claim, and the person chooses nothing in it, so it
        needs a triage to follow.

        Raises:
            EntityNotFoundError: If there is no such claim
            ValueError: If the claim was not split from a reason the person
                gave when deciding an operation, or has not been triaged
        """
        claim = self.get(claim_id)
        if claim.note_decided_by != DECIDED_BY_USER:
            raise ValueError(
                f"Claim {claim.key} was not split from a decision reason the person gave"
            )
        triage = claim.triage
        if triage is None:
            raise ValueError(f"Claim {claim.key} has not been triaged: triage it first")
        verdict = ClaimVerdict(
            validity=triage.validity,
            adjudicated_by=person,
            rationale=claim.note_text or claim.text,
            category=triage.category,
            severity=triage.severity,
            fix_scope=triage.fix_scope,
        )
        return self.set_verdict(claim_id, verdict)

    def _require_taxonomy(self, taxonomy_id: str) -> None:
        if self._repo.get_taxonomy(taxonomy_id) is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

    def _in_taxonomy(self, taxonomy_id: str, ids: set[str]) -> set[str]:
        """
        The ids that name the taxonomy itself, or one of its schemes, classes,
        attribute definitions, or property definitions (a property definition
        belongs to the taxonomy of a class it joins; one joining none is shared).
        """
        repo = self._repo

        def class_in(class_id: Optional[str]) -> bool:
            cls = repo.get_class(class_id) if class_id else None
            return cls is not None and cls.taxonomy_id == taxonomy_id

        def belongs(entity_id: str) -> bool:
            if entity_id == taxonomy_id or class_in(entity_id):
                return True
            scheme = repo.get_concept_scheme(entity_id)
            if scheme is not None:
                return scheme.taxonomy_id == taxonomy_id
            attribute = repo.get_attribute_definition(entity_id)
            if attribute is not None:
                if attribute.property_definition_id:  # an edge attribute: its type decides
                    return belongs(attribute.property_definition_id)
                return class_in(attribute.class_id)
            prop = repo.get_property_definition(entity_id)
            if prop is not None:
                joined = [c for c in (prop.domain_class_id, prop.range_class_id) if c]
                return not joined or any(class_in(c) for c in joined)
            return False

        return {entity_id for entity_id in ids if belongs(entity_id)}


@dataclass(frozen=True)
class TriageScore:
    """
    How a decision model's triage compares with people's verdicts, with the
    metrics of DR's triage-bench.ts.

    Attributes:
        n: Claims with both a triage and a verdict
        validity_accuracy: Share whose triage validity matches the verdict
        mean_p_gold_validity: Mean probability the triage gave the verdict's validity
            (0 when the model gave no probability for it; DR's bench falls back to
            the answer's confidence, which a triage doesn't keep)
        category_accuracy: Share whose category matches (verdicts with a category)
        severity_mae, severity_within_1: Severity error (verdicts with a severity),
            on the saved 0-3 level where DR scores the expected (fractional) level
        fix_scope_mae: Fix-scope error (verdicts with a fix scope)
        median_latency_ms, mean_cost_usd: Per claim
        misses: Keys whose triage validity differs from the verdict
    """

    n: int
    validity_accuracy: Optional[float]
    mean_p_gold_validity: Optional[float]
    category_accuracy: Optional[float]
    severity_mae: Optional[float]
    severity_within_1: Optional[float]
    fix_scope_mae: Optional[float]
    median_latency_ms: Optional[float]
    mean_cost_usd: Optional[float]
    misses: tuple[str, ...] = ()


def _mean(values: Sequence[float]) -> Optional[float]:
    return sum(values) / len(values) if values else None


def score_triage(claims: Sequence[Claim]) -> TriageScore:
    """Score the triage of the claims that have both a triage and a verdict."""
    rows = [(c, c.triage, c.verdict) for c in claims if c.triage and c.verdict]
    triages = [t for _, t, _ in rows]
    verdicts = [v for _, _, v in rows]
    pairs = list(zip(triages, verdicts))
    categorised = [(t, v) for t, v in pairs if v.category is not None]
    severities = [
        abs(t.severity - v.severity)
        for t, v in pairs
        if t.severity is not None and v.severity is not None
    ]
    fix_scopes = [
        abs(t.fix_scope - v.fix_scope)
        for t, v in pairs
        if t.fix_scope is not None and v.fix_scope is not None
    ]
    latencies = sorted(t.latency_ms for t in triages if t.latency_ms is not None)
    return TriageScore(
        n=len(rows),
        validity_accuracy=_mean([float(t.validity == v.validity) for t, v in pairs]),
        mean_p_gold_validity=_mean(
            [t.validity_probabilities.get(v.validity.value, 0.0) for t, v in pairs]
        ),
        category_accuracy=_mean([float(t.category == v.category) for t, v in categorised]),
        severity_mae=_mean([float(e) for e in severities]),
        severity_within_1=_mean([float(e <= 1) for e in severities]),
        fix_scope_mae=_mean([float(e) for e in fix_scopes]),
        median_latency_ms=latencies[len(latencies) // 2] if latencies else None,
        mean_cost_usd=_mean([t.cost_usd or 0.0 for t in triages]),
        misses=tuple(c.key for c, t, v in rows if t.validity != v.validity),
    )
