"""
Orchestrator for the litmus drafting pipeline (#1996, design #1333).

A taxonomy's litmus library starts empty, and a test is only worth asking once
it is measured reliable. This pipeline fills it where extraction goes wrong:

1. Find confusable class pairs (pairs.py): those gold says people retyped one
   into the other, then siblings whose embeddings are close. A pair a test
   already sits on (not retired), or one an open proposal would put on it, is skipped, and so is one whose gold has too
   few passages to measure a draft on (fewer than the keep rule's minimum).
2. For each pair (one item each), an LLM drafts one yes/no question from both
   classes and a few gold passages of each (drafting.py).
3. Measure the draft on other gold passages of both classes with the litmus
   decision model (LitmusMeasurement.measure_draft: nothing is recorded).
4. Propose the drafts the keep rule would keep as one proposal on the taxonomy,
   for a person to review (never applied by the approval policy): per test its
   create, an attachment toward the class a yes means and one away from the
   other, and the gold passages it was measured on as examples.

The tests advise only: nothing is retyped, and a proposed test is a draft until
it is measured in the library. The library is Context Studio's own, so a
mirrored taxonomy takes these proposals as it takes a reviewer's why (#1995).

Input: taxonomy_id (required); max_pairs (optional, the configuration's by
default); exclude_dataset_ids (optional): gold from proposals in these datasets
is not read (a holdout benchmark document's, say).
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, replace
from typing import Any, cast
from uuid import uuid4

from domain.extraction.llm_calls import TokenTally, failure_fields
from domain.litmus.drafting import free_identifier, pair_identifier
from domain.litmus.entities import LitmusExample
from domain.litmus.measurement import DraftMeasurement, LitmusMeasurement
from domain.litmus.services import LitmusService
from domain.litmus.value_objects import AttachedKind, ExampleOrigin, LitmusState, Polarity
from domain.ontology.entities import Class
from domain.ontology.ports import OntologyRepository
from domain.pipelines.entities import PipelineRunStatus
from domain.pipelines.exceptions import PipelineExecutionError, PipelineInputError
from domain.pipelines.orchestration.base import (
    PipelineOrchestrator,
    PipelineState,
    llm_parameters,
)
from domain.pipelines.ports import LLMProvider, PipelineRunStatusWriter
from domain.pipelines.pricing import run_cost_usd
from domain.versioning.gold import DECIDED_BY_USER, DecisionFilter, ProposalDecision
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    OperationDraft,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
    ProposalStatus,
)

from .configurations.default import get_default_config
from .drafting import Draft, draft_test
from .pairs import ConfusablePair, GoldIndex, GoldPassage, confusable_pairs, gold_index

_logger = logging.getLogger(__name__)

# A pair's outcome in the run's result
PROPOSED, NOT_KEPT, FAILED = "proposed", "not_kept", "failed"
ALREADY_TESTED, TOO_FEW_GOLD = "already_tested", "too_few_gold"
# The most skipped pairs listed in the result (all are counted)
MAX_LISTED_SKIPS = 50
# Open proposals read at a time when looking for tests they would create
_PROPOSAL_PAGE = 200


@dataclass
class LitmusDraftingState(PipelineState):
    """State for a litmus drafting run (the input names the taxonomy)."""


@dataclass(frozen=True)
class _Selected:
    """A pair to draft, with the gold shown to the LLM and the gold measured."""

    pair: ConfusablePair
    shown_a: list[GoldPassage]
    shown_b: list[GoldPassage]
    measured_a: list[GoldPassage]
    measured_b: list[GoldPassage]


@dataclass
class _Outcome:
    """What became of one selected pair."""

    selected: _Selected
    draft: Draft | None = None
    examples: list[LitmusExample] | None = None
    measurement: DraftMeasurement | None = None
    tokens: dict[str, int] | None = None
    failure_reason: str | None = None

    @property
    def kept(self) -> bool:
        return self.measurement is not None and self.measurement.state is LitmusState.KEPT


class LitmusDraftingOrchestrator(PipelineOrchestrator):
    """Drafts, measures and proposes litmus tests for confusable class pairs."""

    def __init__(
        self,
        llm_provider: LLMProvider,
        ontology_repo: OntologyRepository,
        proposal_service: ProposalService,
        litmus_service: LitmusService,
        litmus_measurement: LitmusMeasurement,
        config: dict[str, Any] | None = None,
        run_id: str | None = None,
        status_writer: PipelineRunStatusWriter | None = None,
    ) -> None:
        """
        Args:
            llm_provider: Drafts the questions
            ontology_repo: The taxonomy's classes
            proposal_service: The gold (decisions) read, and where the proposal goes
            litmus_service: The tests the taxonomy already has
            litmus_measurement: Measures each draft, with the keep rule
            config: The run's configuration (see configurations/default.py)
        """
        super().__init__(llm_provider, run_id, status_writer)
        self._repo = ontology_repo
        self._proposals = proposal_service
        self._litmus = litmus_service
        self._measurement = litmus_measurement
        self._config = {**get_default_config(), **(config or {})}

    async def execute(self, state: PipelineState) -> PipelineState:
        self._write_running_status()
        started = time.monotonic()
        taxonomy_id = state.input_data.get("taxonomy_id")
        if not isinstance(taxonomy_id, str) or not taxonomy_id:
            raise PipelineInputError("taxonomy_id is required")
        taxonomy = self._repo.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise PipelineInputError(f"No taxonomy {taxonomy_id}")
        max_pairs = _positive_int(
            state.input_data.get("max_pairs", self._config.get("max_pairs")), "max_pairs"
        )
        excluded = state.input_data.get("exclude_dataset_ids") or []
        if not isinstance(excluded, list) or not all(isinstance(d, str) for d in excluded):
            raise PipelineInputError("exclude_dataset_ids must be a list of dataset ids")
        run_llm = llm_parameters(state.input_data, self._config, 1000)

        classes = await asyncio.to_thread(
            self._repo.list_classes, taxonomy_id=taxonomy_id, limit=None
        )
        gold = await asyncio.to_thread(
            lambda: gold_index(self._gold_decisions(taxonomy_id, set(excluded)), self._landed_class)
        )
        pairs = confusable_pairs(classes, gold, float(self._config.get("min_similarity") or 0.0))
        tested, pending_identifiers = await asyncio.to_thread(self._tested_pairs, taxonomy_id)
        selected, skipped = self._select(pairs, gold, tested, max_pairs)

        total = len(selected)
        done = 0
        self._report_progress(0, total)
        limit = asyncio.Semaphore(max(1, int(self._config.get("concurrency") or 1)))

        async def run(one: _Selected) -> _Outcome:
            nonlocal done
            async with limit:
                try:
                    return await self._draft_and_measure(one, run_llm)
                finally:
                    done += 1
                    self._report_progress(done, total)

        outcomes = list(await asyncio.gather(*(run(one) for one in selected)))
        kept = [o for o in outcomes if o.kept]
        llm_metadata = _llm_metadata(outcomes, run_llm["model"], started)
        if outcomes and all(o.failure_reason for o in outcomes):
            raise PipelineExecutionError(
                f"No pair could be drafted and measured: {outcomes[0].failure_reason}",
                llm_metadata=llm_metadata,
            )
        try:
            proposal_id = await asyncio.to_thread(
                self._propose, taxonomy_id, taxonomy.title, kept, state.run_id, pending_identifiers
            )
        except Exception as exc:
            raise PipelineExecutionError(
                f"Proposing the drafted tests failed: {exc}", llm_metadata=llm_metadata
            ) from exc
        llm_metadata["wall_ms"] = _since(started)

        warnings = [
            {"stage": "draft", "pair": _pair_label(o.selected.pair), "error": o.failure_reason}
            for o in outcomes
            if o.failure_reason
        ]
        result = {
            "status": "completed_with_warnings" if warnings else "completed",
            "taxonomy_id": taxonomy_id,
            "pairs_found": len(pairs),
            "pairs_drafted": total,
            "tests_proposed": len(kept),
            "proposal_id": proposal_id,
            "keep_rule": {
                "min_agreement": self._measurement.keep_rule.min_agreement,
                "min_examples": self._measurement.keep_rule.min_examples,
            },
            "pairs": [_pair_report(o) for o in outcomes],
            "skipped": skipped[:MAX_LISTED_SKIPS],
            "skipped_count": len(skipped),
            "cost_usd": llm_metadata.get("cost_usd"),
            "wall_ms": llm_metadata["wall_ms"],
        }
        _logger.info(
            "Litmus drafting on %s: %d pairs found, %d drafted, %d proposed (proposal %s)",
            taxonomy_id,
            len(pairs),
            total,
            len(kept),
            proposal_id,
        )
        return replace(
            cast(LitmusDraftingState, state),
            current_status=PipelineRunStatus.COMPLETED,
            result=result,
            llm_metadata=llm_metadata,
            parse_warnings=[*state.parse_warnings, *warnings],
        )

    # ------------------------------------------------------------------ gold

    def _gold_decisions(self, taxonomy_id: str, excluded: set[str]) -> list[ProposalDecision]:
        """The taxonomy's decisions on individual creates, without the excluded datasets'."""
        decisions = self._proposals.list_decisions(
            DecisionFilter(
                taxonomy_id=taxonomy_id,
                kind=OperationKind.INDIVIDUAL,
                op=OperationType.CREATE,
                decided_by=DECIDED_BY_USER,
            )
        )
        if not excluded:
            return decisions
        proposals = self._proposals.get_many(
            list({d.proposal_id for d in decisions}), with_operations=False
        )
        return [
            d
            for d in decisions
            if d.proposal_id not in proposals or proposals[d.proposal_id].dataset_id not in excluded
        ]

    def _landed_class(self, individual_id: str) -> str | None:
        """The first class of the individual a decided copy landed as."""
        individual = self._repo.get_individual(individual_id)
        return individual.class_ids[0] if individual and individual.class_ids else None

    def _tested_pairs(self, taxonomy_id: str) -> tuple[set[tuple[str, str]], set[str]]:
        """
        Each pair of classes a test of the taxonomy sits on together: a test in
        the library (not retired), or one an open proposal on the taxonomy is to
        create (a run not yet reviewed, a reviewer's why); and the identifiers
        those proposed tests take.
        """
        classes_of: list[set[str]] = []
        for test in self._litmus.list_tests(taxonomy_id):
            if test.state is LitmusState.RETIRED:
                continue
            classes_of.append(
                {
                    a.entity_id
                    for a in self._litmus.list_attachments(test.id)
                    if a.entity_kind is AttachedKind.CLASS
                }
            )
        proposed_classes, identifiers = self._proposed_tests(taxonomy_id)
        pairs: set[tuple[str, str]] = set()
        for on in [*classes_of, *proposed_classes]:
            ordered = sorted(on)
            pairs |= {(x, y) for i, x in enumerate(ordered) for y in ordered[i + 1 :]}
        return pairs, identifiers

    def _proposed_tests(self, taxonomy_id: str) -> tuple[list[set[str]], set[str]]:
        """The classes and identifiers of the tests open proposals on the taxonomy would create."""
        undecided = (OperationStatus.PENDING, OperationStatus.FAILED)
        classes: list[set[str]] = []
        identifiers: set[str] = set()
        offset = 0
        while True:
            page = self._proposals.list_proposals(
                taxonomy_id=taxonomy_id,
                status=ProposalStatus.OPEN,
                limit=_PROPOSAL_PAGE,
                offset=offset,
            )
            for proposal in page:
                on: dict[str, set[str]] = {}
                for operation in proposal.operations:
                    if (
                        operation.status not in undecided
                        or operation.op is not OperationType.CREATE
                    ):
                        continue
                    if operation.kind is OperationKind.LITMUS_TEST and operation.ref:
                        identifier = operation.fields.get("identifier")
                        if isinstance(identifier, str):
                            identifiers.add(identifier)
                        on.setdefault(f"${operation.ref}", set())
                    elif (
                        operation.kind is OperationKind.LITMUS_ATTACHMENT
                        and operation.fields.get("entity_kind") == AttachedKind.CLASS.value
                    ):
                        on.setdefault(str(operation.fields.get("test_id")), set()).add(
                            str(operation.fields.get("entity_id"))
                        )
                classes.extend(on.values())
            if len(page) < _PROPOSAL_PAGE:
                return classes, identifiers
            offset += _PROPOSAL_PAGE

    def _select(
        self,
        pairs: list[ConfusablePair],
        gold: GoldIndex,
        tested: set[tuple[str, str]],
        max_pairs: int,
    ) -> tuple[list[_Selected], list[dict[str, Any]]]:
        """
        The pairs to draft, in order, up to max_pairs, each with its gold split
        into what the LLM is shown and what the draft is measured on; and the
        pairs left out, with why.
        """
        shown = int(self._config.get("shown_per_class") or 0)
        measured = int(self._config.get("measured_per_class") or 1)
        needed = self._measurement.keep_rule.min_examples
        selected: list[_Selected] = []
        skipped: list[dict[str, Any]] = []
        for pair in pairs:
            if len(selected) >= max_pairs:
                break
            if pair.key in tested:
                skipped.append(_skip(pair, ALREADY_TESTED))
                continue
            a, b = gold.passages(pair.a.id), gold.passages(pair.b.id)
            measured_a, measured_b = a[shown : shown + measured], b[shown : shown + measured]
            if not measured_a or not measured_b or len(measured_a) + len(measured_b) < needed:
                skipped.append(
                    {**_skip(pair, TOO_FEW_GOLD), "gold": {pair.a.id: len(a), pair.b.id: len(b)}}
                )
                continue
            selected.append(_Selected(pair, a[:shown], b[:shown], measured_a, measured_b))
        return selected, skipped

    # ------------------------------------------------------- draft & measure

    async def _draft_and_measure(self, one: _Selected, run_llm: dict[str, Any]) -> _Outcome:
        """Draft the pair's question and measure it; a failure is the pair's, not the run's."""
        outcome = _Outcome(one)
        spent = TokenTally()
        pair = one.pair
        try:
            assert self._llm_provider is not None
            outcome.draft = await asyncio.to_thread(
                draft_test,
                self._llm_provider,
                pair.a,
                pair.b,
                one.shown_a,
                one.shown_b,
                model=run_llm["model"],
                temperature=run_llm.get("temperature") or 0.0,
                max_tokens=run_llm.get("max_tokens") or 1000,
                spent=spent,
            )
            outcome.examples = _examples(one, outcome.draft)
            outcome.measurement = await self._measurement.measure_draft(
                outcome.draft.question, outcome.examples, self._config.get("decision_model")
            )
        except (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
            raise
        except Exception as exc:
            _logger.error("Drafting a litmus test for %s failed: %s", _pair_label(pair), exc)
            outcome.failure_reason = failure_fields(exc)["failure_reason"]
        outcome.tokens = spent.usage()
        return outcome

    # --------------------------------------------------------------- propose

    def _propose(
        self,
        taxonomy_id: str,
        taxonomy_title: str,
        kept: list[_Outcome],
        run_id: str,
        proposed_identifiers: set[str],
    ) -> str | None:
        """
        The kept drafts as one review-only proposal; None when there are none.
        An identifier a test has, or an open proposal's test is to have, is not reused.
        """
        if not kept:
            return None
        taken = {t.identifier for t in self._litmus.list_tests(taxonomy_id)} | proposed_identifiers
        drafts: list[OperationDraft] = []
        for n, outcome in enumerate(kept):
            assert outcome.draft is not None and outcome.measurement is not None
            assert outcome.examples is not None
            draft, measurement = outcome.draft, outcome.measurement
            identifier = free_identifier(pair_identifier(draft.yes_means, draft.no_means), taken)
            taken.add(identifier)
            ref = f"test{n}"
            rationale = (
                f"{draft.reason} Measured {measurement.agreement:.0%} agreement on"
                f" {measurement.examples} gold passages with {measurement.decision_model}"
                f" ({_pair_label(outcome.selected.pair)})."
            )
            drafts.append(
                OperationDraft(
                    seq=len(drafts),
                    op=OperationType.CREATE,
                    kind=OperationKind.LITMUS_TEST,
                    ref=ref,
                    fields={"identifier": identifier, "question": draft.question},
                    rationale=rationale,
                )
            )
            for cls, polarity in (
                (draft.yes_means, Polarity.TOWARD),
                (draft.no_means, Polarity.AWAY),
            ):
                drafts.append(
                    OperationDraft(
                        seq=len(drafts),
                        op=OperationType.CREATE,
                        kind=OperationKind.LITMUS_ATTACHMENT,
                        fields={
                            "test_id": f"${ref}",
                            "entity_kind": AttachedKind.CLASS.value,
                            "entity_id": cls.id,
                            "polarity": polarity.value,
                        },
                    )
                )
            for example in outcome.examples:
                drafts.append(
                    OperationDraft(
                        seq=len(drafts),
                        op=OperationType.CREATE,
                        kind=OperationKind.LITMUS_EXAMPLE,
                        fields={
                            "test_id": f"${ref}",
                            "snippet": example.snippet,
                            "expected_answer": example.expected_answer,
                            "reason": example.reason,
                            "origin": ExampleOrigin.GOLD.value,
                        },
                    )
                )
        proposal = self._proposals.propose(
            taxonomy_id,
            f"Litmus tests for {len(kept)} confusable class pairs",
            drafts,
            source=ProposalSource.PIPELINE,
            rationale=(
                f"Litmus tests drafted for class pairs of {taxonomy_title} that gold or"
                " embeddings say are confused, each measured on gold passages and kept"
                " by the keep rule. They advise only, and start as drafts: measure one"
                " once it is applied to keep it."
            ),
            source_detail=f"litmus_drafting run {run_id}",
            review_only=True,
        )
        return proposal.id


def _examples(one: _Selected, draft: Draft) -> list[LitmusExample]:
    """The measured gold passages as examples: yes for the class a yes means."""
    titles = {one.pair.a.id: one.pair.a.title, one.pair.b.id: one.pair.b.title}
    return [
        LitmusExample(
            id=str(uuid4()),
            test_id="",
            snippet=p.snippet,
            expected_answer=p.class_id == draft.yes_means.id,
            reason=(
                f"A person classed '{p.title}' as {titles[p.class_id]}"
                + (" (proposed as another class)" if p.retyped_from else "")
            ),
            origin=ExampleOrigin.GOLD,
        )
        for p in [*one.measured_a, *one.measured_b]
    ]


def _pair_label(pair: ConfusablePair) -> str:
    return f"{pair.a.title} / {pair.b.title}"


def _skip(pair: ConfusablePair, reason: str) -> dict[str, Any]:
    return {"a": pair.a.id, "b": pair.b.id, "label": _pair_label(pair), "reason": reason}


def _pair_report(outcome: _Outcome) -> dict[str, Any]:
    pair = outcome.selected.pair
    measurement = outcome.measurement
    report: dict[str, Any] = {
        "a": pair.a.id,
        "b": pair.b.id,
        "label": _pair_label(pair),
        "source": pair.source.value,
        "confusions": pair.confusions,
        "similarity": pair.similarity,
        "outcome": FAILED if outcome.failure_reason else PROPOSED if outcome.kept else NOT_KEPT,
        "failure_reason": outcome.failure_reason,
    }
    if outcome.draft is not None:
        report["question"] = outcome.draft.question
        report["yes_means"] = outcome.draft.yes_means.id
        report["reason"] = outcome.draft.reason
    if measurement is not None:
        report["agreement"] = round(measurement.agreement, 4)
        report["examples"] = measurement.examples
        report["disagreed"] = [
            {"snippet": a.snippet[:200], "expected": a.expected_answer, "p_yes": a.p_yes}
            for a in measurement.answers
            if not a.agrees
        ]
    return report


def _llm_metadata(outcomes: list[_Outcome], model: str, started: float) -> dict[str, Any]:
    """The drafting calls' tokens and cost, and the decision model's cost."""
    usage = {"tokens_used": 0, "tokens_in": 0, "tokens_cached": 0, "tokens_out": 0}
    for outcome in outcomes:
        for key, value in (outcome.tokens or {}).items():
            usage[key] = usage.get(key, 0) + value
    llm_cost = run_cost_usd(usage, model)
    measured = [o.measurement for o in outcomes if o.measurement is not None]
    decision_costs = [m.cost_usd for m in measured]
    # A measurement that failed part way spent an amount it can't report
    cut_short = any(o.draft is not None and o.measurement is None for o in outcomes)
    decision_cost = (
        None
        if cut_short or any(c is None for c in decision_costs)
        else round(sum(c for c in decision_costs if c is not None), 6)
    )
    return {
        **usage,
        "model": model,
        "requests": len(outcomes),
        "failed_requests": sum(1 for o in outcomes if o.failure_reason),
        "llm_cost_usd": llm_cost,
        "decision_model": measured[0].decision_model if measured else None,
        "decision_cost_usd": decision_cost,
        "cost_usd": (
            None
            if llm_cost is None or decision_cost is None
            else round(llm_cost + decision_cost, 6)
        ),
        "wall_ms": _since(started),
    }


def _positive_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise PipelineInputError(f"{name} must be a positive whole number")
    return value


def _since(started: float) -> float:
    return round((time.monotonic() - started) * 1000, 1)
