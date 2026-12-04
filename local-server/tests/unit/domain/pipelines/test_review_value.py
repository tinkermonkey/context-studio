"""The review value of each extraction pipeline, from people's decisions (#1616)."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import pytest

from domain.pipelines.from_scratch import FROM_SCRATCH_ORIGIN
from domain.pipelines.review_value import (
    ElementVerdict,
    ReviewedProposal,
    ReviewValueService,
    element_verdict,
    review_value,
    spent_on_run,
)
from domain.versioning.gold import DecisionFilter, DecisionKind, ProposalDecision
from domain.versioning.proposals import (
    OperationKind,
    OperationType,
    ProposalOrigin,
    RejectionReason,
)

NOW = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)

SINGLE = ProposalOrigin(
    "individual_extraction", "single_call", "extraction-single-call", 2, "d1", "claude-opus-5-5"
)
FIND = ProposalOrigin(
    "individual_extraction", "find_then_type", "extraction-find-then-type", 1, "d2", "m"
)
SCHEMA = ProposalOrigin("schema_extraction", "default", "schema-default", 1, "d3")

_seq = iter(range(1, 10_000))


def _decision(
    proposal_id: str = "p1",
    origin: ProposalOrigin | None = SINGLE,
    decision: DecisionKind = DecisionKind.APPLIED,
    classes: tuple[str, ...] = ("c1",),
    applied_classes: tuple[str, ...] | None = None,
    kind: OperationKind = OperationKind.INDIVIDUAL,
    op: OperationType = OperationType.CREATE,
    review_ms: int | None = None,
    reason_code: RejectionReason | None = None,
    added: bool = False,
    comparison: dict[str, Any] | None = None,
    split_from: str | None = None,
    operation_id: str | None = None,
) -> ProposalDecision:
    seq = next(_seq)
    fields = {"title": f"e{seq}", "class_ids": list(classes)}
    applied: dict[str, Any] | None = None
    if decision is not DecisionKind.REJECTED:
        applied = dict(fields)
        if applied_classes is not None:
            applied["class_ids"] = list(applied_classes)
    return ProposalDecision(
        operation_id=operation_id or f"op{seq}",
        proposal_id=proposal_id,
        taxonomy_id="t",
        seq=seq,
        kind=kind,
        op=op,
        decision=decision,
        decided_at=NOW,
        decided_by="user",
        proposed={"fields": fields, "split_from": split_from},
        applied_fields=applied,
        reason_code=reason_code,
        review_ms=review_ms,
        origin=origin.to_json() if origin else None,
        added=added,
        comparison=comparison,
    )


class TestElementVerdict:
    def test_applied_with_its_classes_is_kept(self):
        assert element_verdict(_decision()) is ElementVerdict.KEPT

    def test_a_title_edit_alone_is_still_kept(self):
        assert (
            element_verdict(_decision(decision=DecisionKind.APPLIED_WITH_EDITS))
            is ElementVerdict.KEPT
        )

    def test_applied_with_other_classes_is_class_changed(self):
        decision = _decision(decision=DecisionKind.APPLIED_WITH_EDITS, applied_classes=("c2",))
        assert element_verdict(decision) is ElementVerdict.CLASS_CHANGED

    def test_matched_to_an_existing_individual_is_kept(self):
        decision = _decision()
        decision.applied_fields = {}
        assert element_verdict(decision) is ElementVerdict.KEPT

    def test_rejected_is_rejected(self):
        decision = _decision(
            decision=DecisionKind.REJECTED, reason_code=RejectionReason.TOO_GENERIC
        )
        assert element_verdict(decision) is ElementVerdict.REJECTED

    def test_added_by_the_reviewer_and_split_parts_are_added(self):
        assert element_verdict(_decision(added=True)) is ElementVerdict.ADDED
        assert element_verdict(_decision(split_from="op-x")) is ElementVerdict.ADDED

    def test_a_compared_copy_closed_as_a_duplicate_keeps_its_own_verdict(self):
        decision = _decision(
            decision=DecisionKind.REJECTED,
            reason_code=RejectionReason.DUPLICATE,
            comparison={"verdict": "class_changed"},
        )
        assert element_verdict(decision) is ElementVerdict.CLASS_CHANGED

    def test_relationships_and_updates_are_not_counted(self):
        assert element_verdict(_decision(kind=OperationKind.RELATIONSHIP)) is None
        assert element_verdict(_decision(op=OperationType.UPDATE)) is None


class TestReviewValue:
    def test_counts_each_origin_apart_and_in_total(self):
        decisions = [
            _decision("p1"),
            _decision("p1", decision=DecisionKind.APPLIED_WITH_EDITS, applied_classes=("c9",)),
            _decision(
                "p1", decision=DecisionKind.REJECTED, reason_code=RejectionReason.NOT_IN_TEXT
            ),
            _decision("p1", added=True),
            _decision("p2", origin=FIND, decision=DecisionKind.REJECTED),
        ]

        report = review_value(decisions, {})

        # As many reviews each: by implementation id
        find, single = report.by_origin
        assert (find.origin, single.origin) == (FIND, SINGLE)
        assert (single.value.reviews, single.value.kept, single.value.class_changed) == (1, 1, 1)
        assert (single.value.rejected, single.value.added) == (1, 1)
        assert single.value.share(single.value.kept) == pytest.approx(1 / 3)
        assert single.value.reasons == {"not_in_text": 1}
        assert find.value.reasons == {"none": 1}
        assert report.total.reviews == 2
        assert report.total.proposed == 4
        assert report.total.reasons == {"not_in_text": 1, "none": 1}

    def test_leaves_out_other_pipelines_and_proposals_no_pipeline_made(self):
        report = review_value([_decision(origin=SCHEMA), _decision(origin=None)], {})

        assert report.by_origin == []
        assert report.total.reviews == 0
        assert report.total.share(0) is None

    def test_counts_only_an_operations_latest_decision(self):
        first = _decision(decision=DecisionKind.REJECTED, operation_id="op-a")
        again = _decision(operation_id="op-a")

        report = review_value([first, again], {})

        assert (report.total.kept, report.total.rejected) == (1, 0)

    def test_a_decision_without_an_origin_takes_its_proposals(self):
        decisions = [_decision("p1", origin=None), _decision("p2", origin=None)]
        proposals = {
            "p1": ReviewedProposal(None, None, SINGLE),
            "p2": ReviewedProposal(None, None, SCHEMA),
        }

        report = review_value(decisions, proposals)

        (row,) = report.by_origin
        assert row.origin == SINGLE
        assert report.total.kept == 1

    def test_a_decision_s_own_origin_wins_over_its_proposals(self):
        report = review_value([_decision("p1")], {"p1": ReviewedProposal(None, None, FIND)})

        assert [r.origin for r in report.by_origin] == [SINGLE]

    def test_gold_checks_of_several_documents_are_one_row(self):
        other_document = ProposalOrigin("individual_extraction", "gold_check", "gold", 1, "doc2")
        first_document = ProposalOrigin("individual_extraction", "gold_check", "gold", 1, "doc1")
        report = review_value(
            [_decision("p1", origin=first_document), _decision("p2", origin=other_document)], {}
        )

        (row,) = report.by_origin
        assert row.value.reviews == 2

    def test_a_run_that_named_another_model_is_its_own_row(self):
        haiku = ProposalOrigin(
            SINGLE.pipeline_type,
            SINGLE.implementation_id,
            SINGLE.configuration_ref,
            SINGLE.configuration_version,
            SINGLE.digest,
            "claude-haiku-5-5",
        )
        report = review_value([_decision("p1"), _decision("p2", origin=haiku)], {})

        assert {r.origin.model for r in report.by_origin} == {SINGLE.model, "claude-haiku-5-5"}

    def test_a_new_configuration_version_is_its_own_row(self):
        newer = ProposalOrigin(
            SINGLE.pipeline_type, SINGLE.implementation_id, SINGLE.configuration_ref, 3, "d9"
        )
        report = review_value([_decision("p1"), _decision("p2", origin=newer)], {})

        assert len(report.by_origin) == 2

    def test_minutes_per_kept_element_counts_timed_reviews_only(self):
        decisions = [
            # p1 is timed: 3 minutes over 2 kept (one kept, one added) and a rejection
            _decision("p1", review_ms=60_000),
            _decision("p1", added=True, review_ms=60_000),
            _decision("p1", decision=DecisionKind.REJECTED, review_ms=60_000),
            # p2 is not timed: its kept elements don't dilute the time
            _decision("p2"),
            _decision("p2"),
        ]

        value = review_value(decisions, {}).total

        assert value.timed_reviews == 1
        assert value.minutes_per_kept_element == pytest.approx(1.5)

    def test_without_timing_there_are_no_minutes(self):
        assert review_value([_decision()], {}).total.minutes_per_kept_element is None

    def test_cost_per_review_counts_each_run_once_and_skips_unknown_costs(self):
        decisions = [_decision("p1"), _decision("p2"), _decision("p3"), _decision("p4")]
        proposals = {
            "p1": ReviewedProposal("r1", 1.0),
            # A second proposal of the same run is not a second run's cost
            "p2": ReviewedProposal("r1", 1.0),
            "p3": ReviewedProposal("r3", 0.5),
            "p4": ReviewedProposal(None, None),
        }

        value = review_value(decisions, proposals).total

        assert value.costed_runs == 2
        assert value.cost_per_review_usd == pytest.approx(0.75)
        assert value.added_per_review == 0


class TestFromScratchBaseline:
    """#1974: from-scratch reviews are the baseline row, apart from the pipelines' total."""

    def _decisions(self) -> list[ProposalDecision]:
        return [
            _decision("p1", review_ms=60_000),
            _decision("p2", origin=FIND),
            _decision("p2", origin=FIND),
            _decision("s1", origin=FROM_SCRATCH_ORIGIN, added=True, review_ms=120_000),
            _decision("s1", origin=FROM_SCRATCH_ORIGIN, added=True, review_ms=60_000),
        ]

    def test_it_is_a_row_of_its_own_flagged_as_the_baseline_and_first(self) -> None:
        report = review_value(self._decisions(), {})

        first, *rest = report.by_origin
        assert first.baseline and first.origin == FROM_SCRATCH_ORIGIN
        assert not any(row.baseline for row in rest)
        assert (first.value.reviews, first.value.added, first.value.proposed) == (1, 2, 0)
        # Three minutes over the two elements the reviewer added
        assert first.value.minutes_per_kept_element == 1.5

    def test_it_comes_first_even_when_reviewed_least(self) -> None:
        decisions = [_decision(f"p{i}") for i in range(3)] + [
            _decision("s1", origin=FROM_SCRATCH_ORIGIN, added=True)
        ]

        assert review_value(decisions, {}).by_origin[0].baseline

    def test_the_total_is_over_the_pipelines_alone(self) -> None:
        total = review_value(self._decisions(), {}).total

        assert (total.reviews, total.kept, total.added) == (2, 3, 0)
        assert total.timed_reviews == 1

    def test_a_baseline_alone_leaves_an_empty_total(self) -> None:
        report = review_value([_decision("s1", origin=FROM_SCRATCH_ORIGIN, added=True)], {})

        assert report.total.reviews == 0 and [r.baseline for r in report.by_origin] == [True]


class TestSpentOnRun:
    def test_adds_every_attempts_cost(self):
        metadata = {"cost_usd": 0.5, "earlier_attempts": [{"cost_usd": 0.25}, {"tokens_in": 9}]}
        assert spent_on_run(metadata) == 0.75

    def test_none_without_a_cost(self):
        assert spent_on_run({"tokens_in": 9}) is None
        assert spent_on_run({"cost_usd": True}) is None


class _Proposals:
    def __init__(
        self,
        decisions: list[ProposalDecision],
        metadata: dict[str, dict[str, Any]],
        origins: dict[str, ProposalOrigin] | None = None,
    ):
        self.decisions = decisions
        self.metadata = metadata
        self.origins = origins or {}
        self.filters: list[DecisionFilter] = []

    def list_decisions(self, filters: DecisionFilter) -> list[ProposalDecision]:
        self.filters.append(filters)
        return self.decisions

    def get(self, proposal_id: str) -> SimpleNamespace:
        return SimpleNamespace(
            client_metadata=self.metadata.get(proposal_id, {}),
            origin=self.origins.get(proposal_id),
        )


class _Runs:
    def __init__(self, runs: dict[str, dict[str, Any]]):
        self.runs = runs

    def get(self, run_id: str) -> SimpleNamespace | None:
        metadata = self.runs.get(run_id)
        return None if metadata is None else SimpleNamespace(llm_metadata=metadata)


class TestReviewValueService:
    def test_reads_people_s_individual_decisions_in_the_period_and_their_runs_cost(self):
        proposals = _Proposals(
            [_decision("p1"), _decision("p2"), _decision("p3", origin=SCHEMA)],
            {"p1": {"run_id": "r1"}, "p2": {"run_id": "gone"}},
        )
        service = ReviewValueService(proposals, _Runs({"r1": {"cost_usd": 0.4}}))  # type: ignore[arg-type]

        report = service.report(30, NOW)

        (asked,) = proposals.filters
        assert asked.decided_by == "user"
        assert (asked.kind, asked.op) == (OperationKind.INDIVIDUAL, OperationType.CREATE)
        assert asked.decided_from == NOW - timedelta(days=30)
        assert report.decided_from == NOW - timedelta(days=30)
        assert report.total.reviews == 2
        assert report.total.cost_per_review_usd == pytest.approx(0.4)

    def test_reads_the_origin_of_a_proposal_its_decisions_predate(self):
        proposals = _Proposals(
            [_decision("p1", origin=None), _decision("p2", origin=None)],
            {"p1": {"run_id": "r1"}},
            {"p1": SINGLE},
        )
        service = ReviewValueService(proposals, _Runs({"r1": {"cost_usd": 0.4}}))  # type: ignore[arg-type]

        report = service.report(None, NOW)

        assert [r.origin for r in report.by_origin] == [SINGLE]
        assert report.total.cost_per_review_usd == pytest.approx(0.4)

    def test_all_time_reads_every_decision(self):
        proposals = _Proposals([], {})
        report = ReviewValueService(proposals, _Runs({})).report(None, NOW)  # type: ignore[arg-type]

        assert proposals.filters[0].decided_from is None
        assert report.decided_from is None

    def test_refuses_a_period_under_a_day(self):
        with pytest.raises(ValueError):
            ReviewValueService(_Proposals([], {}), _Runs({})).report(0, NOW)  # type: ignore[arg-type]
