"""
Unit tests (#1679): a reviewer splits an element that names several things
into one element per part; its relationships are carried over to the parts,
and reopening it undoes the split.
"""

import pytest

from domain.versioning.exceptions import ChangeProposalStateError, ProposalValidationError
from domain.versioning.gold import DecisionKind
from domain.versioning.proposal_service import UNSPLIT_REASON
from domain.versioning.proposals import (
    CopyDecision,
    OperationDraft,
    OperationRef,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
    RejectionReason,
)
from tests.unit.domain.versioning.test_proposal_service import (  # noqa: F401 - fixtures
    K,
    T,
    graph,
    ontology,
    proposals,
    publisher,
    repo,
    reverter,
)
from tests.unit.domain.versioning.test_reviewer_additions import (  # noqa: F401 - fixtures
    TEXT,
    entity_sources,
    passage_of,
    service,
    source,
    source_repo,
)


def extracted(service, graph, source):
    """
    An extraction naming "Study and Pantry" as one room (seq 1), the Hall
    (seq 2), and the room near the Den (seq 3, an existing individual) and the
    Hall near it (seq 4, another create).
    """
    quote = {**passage_of("Study", source), "page": 1}
    return service.propose(
        graph["taxonomy"],
        "Extracted",
        [
            OperationDraft(
                seq=1,
                op=T.CREATE,
                kind=K.INDIVIDUAL,
                ref="both",
                fields={"class_ids": [graph["room"]], "title": "Study and Pantry"},
                evidence=[quote],
                probability=0.8,
            ),
            OperationDraft(
                seq=2,
                op=T.CREATE,
                kind=K.INDIVIDUAL,
                ref="hall",
                fields={"class_ids": [graph["room"]], "title": "Hall"},
            ),
            OperationDraft(
                seq=3,
                op=T.CREATE,
                kind=K.RELATIONSHIP,
                fields={
                    "property_definition_id": graph["near"],
                    "source_id": "$both",
                    "target_id": graph["den"],
                },
                evidence=[quote],
            ),
            OperationDraft(
                seq=4,
                op=T.CREATE,
                kind=K.RELATIONSHIP,
                fields={
                    "property_definition_id": graph["near"],
                    "source_id": "$hall",
                    "target_id": "$both",
                },
            ),
        ],
        ProposalSource.PIPELINE,
        client_metadata={"source_id": source.id, "pipeline": "individual_extraction"},
    )


def by_seq(proposal):
    return {o.seq: o for o in proposal.operations}


def split(service, proposal, parts=("Study", "Pantry"), **extra):
    return service.split(proposal.id, by_seq(proposal)[1].id, list(parts), **extra)


class TestSplit:
    def test_each_part_keeps_the_class_and_quote_and_is_applied_as_added(
        self, service, graph, source, repo, proposals, entity_sources
    ):
        proposal = extracted(service, graph, source)
        original = by_seq(proposal)[1]

        result = split(service, proposal, review_ms=4100)

        ops = by_seq(result)
        study, pantry = ops[5], ops[6]
        for part, title in ((study, "Study"), (pantry, "Pantry")):
            assert part.fields == {"title": title, "class_ids": [graph["room"]]}
            assert part.evidence == original.evidence
            assert part.added_by_reviewer and part.split_from == original.id
            assert part.status is OperationStatus.APPLIED
            assert repo.get_individual(part.result_entity_id).title == title
            [passage] = entity_sources.list_for_entity(part.result_entity_id)
            assert passage.quote == "Study"
        assert study.ref != pantry.ref

    def test_the_original_is_rejected_as_split_with_the_review_time(
        self, service, graph, source, proposals
    ):
        proposal = extracted(service, graph, source)

        result = split(service, proposal, review_ms=4100)

        original = by_seq(result)[1]
        assert original.status is OperationStatus.REJECTED
        assert original.reason_code is RejectionReason.SPLIT
        assert original.reason == "split into Study; Pantry"
        rejected, *applied = proposals.decisions
        assert rejected.operation_id == original.id
        assert rejected.decision is DecisionKind.REJECTED
        assert rejected.reason_code is RejectionReason.SPLIT and rejected.review_ms == 4100
        assert [d.decision for d in applied] == [DecisionKind.APPLIED] * 2
        assert all(d.added for d in applied)
        assert [d.proposed["split_from"] for d in applied] == [original.id] * 2

    def test_its_relationships_are_carried_to_every_part_by_default(
        self, service, graph, source, proposals
    ):
        proposal = extracted(service, graph, source)

        result = split(service, proposal)

        ops = by_seq(result)
        study_ref, pantry_ref = ops[5].ref, ops[6].ref
        carried = [ops[s] for s in (7, 8, 9, 10)]
        assert [(c.fields["source_id"], c.fields["target_id"]) for c in carried] == [
            (f"${study_ref}", graph["den"]),
            (f"${pantry_ref}", graph["den"]),
            ("$hall", f"${study_ref}"),
            ("$hall", f"${pantry_ref}"),
        ]
        assert [c.split_from for c in carried] == [ops[3].id, ops[3].id, ops[4].id, ops[4].id]
        assert all(c.status is OperationStatus.PENDING for c in carried)
        assert not any(c.added_by_reviewer for c in carried)
        assert carried[0].evidence == ops[3].evidence
        for seq in (3, 4):
            assert ops[seq].status is OperationStatus.REJECTED
            assert ops[seq].reason_code is RejectionReason.SPLIT
        # Nobody judged the relationships: only the split and the parts are decisions.
        assert {d.operation_id for d in proposals.decisions} == {
            ops[1].id,
            ops[5].id,
            ops[6].id,
        }
        assert result.status is ProposalStatus.OPEN

    def test_a_relationship_goes_only_to_the_parts_carry_names(self, service, graph, source):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)

        result = split(service, proposal, carry={ops[3].id: [1], ops[4].id: [0]})

        after = by_seq(result)
        assert len(after) == 8
        assert after[7].fields["source_id"] == f"${after[6].ref}"
        assert after[8].fields["target_id"] == f"${after[5].ref}"

    def test_a_carried_relationship_applies_to_its_part(self, service, graph, source, repo):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        ops = by_seq(result)

        applied = service.apply(result.id, [ops[7].id])

        relationship = repo.get_relationship(by_seq(applied)[7].result_entity_id)
        assert relationship.source_id == ops[5].result_entity_id
        assert relationship.target_id == graph["den"]

    def test_a_decided_relationship_is_not_carried(self, service, graph, source):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)
        service.reject(proposal.id, [ops[3].id], reason_code=RejectionReason.INCORRECT)

        result = split(service, proposal)

        after = by_seq(result)
        assert after[3].reason_code is RejectionReason.INCORRECT
        assert [after[s].split_from for s in (7, 8)] == [ops[4].id, ops[4].id]
        assert 9 not in after

    @pytest.mark.parametrize(
        "parts",
        [["Study"], ["Study", " "], ["Study", "Study "], "Study, Pantry", ["Study", 3]],
    )
    def test_bad_parts_change_nothing(self, service, graph, source, proposals, parts):
        proposal = extracted(service, graph, source)

        with pytest.raises(ValueError):
            split(service, proposal, parts=parts)

        assert proposals.get(proposal.id).operations == proposal.operations
        assert proposals.decisions == []

    @pytest.mark.parametrize("carry_to", [[], [2], [0, 0], [True], "0"])
    def test_a_bad_carry_changes_nothing(self, service, graph, source, proposals, carry_to):
        proposal = extracted(service, graph, source)

        with pytest.raises(ValueError):
            split(service, proposal, carry={by_seq(proposal)[2].id: carry_to})

        assert proposals.get(proposal.id).operations == proposal.operations

    def test_carry_names_only_the_elements_relationships(self, service, graph, source):
        proposal = extracted(service, graph, source)

        with pytest.raises(ValueError, match="Not relationships"):
            split(service, proposal, carry={by_seq(proposal)[2].id: [0]})

    def test_a_part_whose_title_is_taken_changes_nothing(self, service, graph, source, proposals):
        proposal = extracted(service, graph, source)

        with pytest.raises(ProposalValidationError) as raised:
            split(service, proposal, parts=["Study", "Den"])

        assert [e.code for e in raised.value.errors] == ["duplicate_title"]
        assert proposals.get(proposal.id).operations == proposal.operations

    def test_only_an_individual_create_splits(self, service, graph, source):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)

        with pytest.raises(ValueError, match="only an individual create"):
            service.split(proposal.id, ops[3].id, ["a", "b"])
        service.apply(proposal.id, [ops[1].id, ops[3].id])
        with pytest.raises(ValueError, match="only an individual create"):
            service.split(proposal.id, ops[3].id, ["a", "b"])

    def test_a_withdrawn_element_refuses(self, service, graph, source):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        service.reopen(result.id, [by_seq(result)[1].id])
        withdrawn = by_seq(service.get(result.id))[5]
        assert withdrawn.status is OperationStatus.WITHDRAWN

        with pytest.raises(ChangeProposalStateError, match="withdrawn"):
            service.split(result.id, withdrawn.id, ["Snug", "Nook"])

    def test_a_proposal_not_extracted_from_a_source_refuses(self, service, graph):
        proposal = service.propose(
            graph["taxonomy"],
            "By hand",
            [
                OperationDraft(
                    seq=1,
                    op=T.CREATE,
                    kind=K.INDIVIDUAL,
                    fields={"class_ids": [graph["room"]], "title": "Study and Pantry"},
                )
            ],
            ProposalSource.USER,
        )

        with pytest.raises(ChangeProposalStateError):
            split(service, proposal)

    def test_a_plain_reject_cant_claim_a_split(self, service, graph, source):
        proposal = extracted(service, graph, source)

        with pytest.raises(ValueError, match="split"):
            service.reject(proposal.id, [by_seq(proposal)[1].id], reason_code=RejectionReason.SPLIT)
        with pytest.raises(ValueError, match="split"):
            CopyDecision(
                close=(OperationRef(proposal.id, by_seq(proposal)[1].id),),
                reason_code=RejectionReason.SPLIT,
            )


class TestUndoSplit:
    def test_reopening_the_element_withdraws_the_parts_and_reopens_its_relationships(
        self, service, graph, source, reverter, proposals, entity_sources
    ):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        ops = by_seq(result)
        applied = service.apply(result.id, [ops[7].id])
        part_ids = [ops[5].result_entity_id, ops[6].result_entity_id]
        relationship_id = by_seq(applied)[7].result_entity_id

        undone = service.reopen(result.id, [ops[1].id])

        after = by_seq(undone)
        for seq in (1, 3, 4):
            assert after[seq].status is OperationStatus.PENDING
            assert after[seq].reason_code is None and after[seq].reason is None
        for seq in (5, 6, 7, 8, 9, 10):
            assert after[seq].status is OperationStatus.WITHDRAWN
            assert after[seq].reason == UNSPLIT_REASON
            assert after[seq].result_entity_id is None
        assert reverter.entities == [sorted([*part_ids, relationship_id])]
        assert all(not entity_sources.list_for_entity(i) for i in part_ids)
        assert all(d.superseded_at is not None for d in proposals.decisions)
        assert undone.status is ProposalStatus.OPEN

    def test_the_element_can_be_split_again(self, service, graph, source):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        service.reopen(result.id, [by_seq(result)[1].id])

        # (The stub reverter undoes nothing, so the first parts' titles are still taken.)
        again = split(service, proposal, parts=["Snug", "Larder", "Scullery"])

        after = by_seq(again)
        assert [after[s].fields["title"] for s in (11, 12, 13)] == ["Snug", "Larder", "Scullery"]
        assert all(after[s].status is OperationStatus.APPLIED for s in (11, 12, 13))
        assert len({after[s].ref for s in (5, 6, 11, 12, 13)}) == 5

    def test_a_carried_relationship_cant_be_reopened_alone(self, service, graph, source):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)

        with pytest.raises(ChangeProposalStateError, match="reopen the element"):
            service.reopen(result.id, [by_seq(result)[3].id])

    def test_a_part_reopens_alone(self, service, graph, source):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        ops = by_seq(result)

        reopened = service.reopen(result.id, [ops[5].id])

        after = by_seq(reopened)
        assert after[5].status is OperationStatus.PENDING
        assert after[6].status is OperationStatus.APPLIED
        assert after[1].reason_code is RejectionReason.SPLIT

    def test_a_split_whose_part_was_split_again_cant_be_undone(self, service, graph, source):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        service.reopen(result.id, [by_seq(result)[5].id])
        service.split(result.id, by_seq(result)[5].id, ["Snug", "Nook"])

        with pytest.raises(ChangeProposalStateError, match="split again"):
            service.reopen(result.id, [by_seq(result)[1].id])

    def test_a_split_whose_part_an_undecided_operation_names_cant_be_undone(
        self, service, graph, source
    ):
        proposal = extracted(service, graph, source)
        result = split(service, proposal)
        part = by_seq(result)[5]
        service.amend(
            result.id,
            add=[
                OperationDraft(
                    seq=11,
                    op=T.CREATE,
                    kind=K.RELATIONSHIP,
                    fields={
                        "property_definition_id": graph["near"],
                        "source_id": f"${part.ref}",
                        "target_id": graph["den"],
                    },
                )
            ],
        )

        with pytest.raises(ChangeProposalStateError, match="use the parts"):
            service.reopen(result.id, [by_seq(result)[1].id])


def standing(proposals, operation_id):
    return [
        d for d in proposals.decisions if d.operation_id == operation_id and not d.superseded_at
    ]


def summary(proposal):
    """What a split leaves, operation by operation: status, reason code, split_from's seq."""
    seq_of = {o.id: o.seq for o in proposal.operations}
    return {
        o.seq: (
            o.status,
            o.reason_code,
            seq_of.get(o.split_from),
            o.fields.get("title"),
        )
        for o in proposal.operations
    }


class TestSplitDecided:
    """#2137: an element already accepted or rejected can still be split."""

    def test_an_accepted_element_is_reopened_then_split(
        self, service, graph, source, reverter, proposals
    ):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)
        accepted = by_seq(service.apply(proposal.id, [ops[1].id]))[1]

        result = split(service, proposal, review_ms=900)

        after = by_seq(result)
        assert after[1].status is OperationStatus.REJECTED
        assert after[1].reason_code is RejectionReason.SPLIT
        assert [after[s].fields["title"] for s in (5, 6)] == ["Study", "Pantry"]
        assert all(after[s].status is OperationStatus.APPLIED for s in (5, 6))
        # What the accept created is undone, as reopen undoes it.
        assert reverter.entities == [[accepted.result_entity_id]]
        # The accept is kept, superseded; the split is the decision that stands.
        decisions = [d for d in proposals.decisions if d.operation_id == ops[1].id]
        assert [d.decision for d in decisions] == [
            DecisionKind.APPLIED,
            DecisionKind.REJECTED,
        ]
        assert decisions[0].superseded_at is not None
        [split_decision] = standing(proposals, ops[1].id)
        assert split_decision.reason_code is RejectionReason.SPLIT
        assert split_decision.review_ms == 900

    def test_the_parts_keep_a_class_corrected_in_the_accept(self, service, graph, source):
        proposal = extracted(service, graph, source)
        op = by_seq(proposal)[1]
        service.apply(proposal.id, [op.id], edits={op.id: {"class_ids": [graph["kitchen"]]}})

        after = by_seq(split(service, proposal))

        assert [after[s].fields["class_ids"] for s in (5, 6)] == [[graph["kitchen"]]] * 2

    def test_undoing_a_split_leaves_what_the_other_end_s_split_carried(
        self, service, graph, source
    ):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)
        # The Study and Pantry's split carries the Hall-near-it relationship (seq 4).
        split(service, proposal)
        hall = ops[2].id
        service.split(proposal.id, hall, ["East Hall", "West Hall"])

        after = by_seq(service.reopen(proposal.id, [hall]))

        assert after[4].status is OperationStatus.REJECTED
        assert after[4].reason_code is RejectionReason.SPLIT
        # Its copies, which name the Study and Pantry's parts, stand.
        assert all(after[s].status is OperationStatus.PENDING for s in (7, 8))

    def test_its_applied_relationships_reopen_and_are_carried(
        self, service, graph, source, proposals
    ):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)
        service.apply(proposal.id, [o.id for o in ops.values()])

        result = split(service, proposal)

        after = by_seq(result)
        for seq in (3, 4):
            assert after[seq].status is OperationStatus.REJECTED
            assert after[seq].reason_code is RejectionReason.SPLIT
            assert standing(proposals, ops[seq].id) == []
            assert [after[s].split_from for s in range(7, 11)].count(ops[seq].id) == 2
        assert all(after[s].status is OperationStatus.PENDING for s in range(7, 11))
        # The Hall, which nothing split, keeps its accept.
        assert after[2].status is OperationStatus.APPLIED
        assert len(standing(proposals, ops[2].id)) == 1

    def test_a_rejected_element_splits(self, service, graph, source, proposals):
        proposal = extracted(service, graph, source)
        ops = by_seq(proposal)
        service.reject(proposal.id, [ops[1].id], reason_code=RejectionReason.OTHER)

        result = split(service, proposal)

        assert by_seq(result)[1].reason_code is RejectionReason.SPLIT
        reasons = [
            (d.reason_code, d.superseded_at is None)
            for d in proposals.decisions
            if d.operation_id == ops[1].id
        ]
        assert reasons == [
            (RejectionReason.OTHER, False),
            (RejectionReason.SPLIT, True),
        ]

    def test_a_split_element_splits_again_in_one_call(self, service, graph, source):
        proposal = extracted(service, graph, source)
        split(service, proposal)

        again = split(service, proposal, parts=["Snug", "Larder", "Scullery"])

        after = by_seq(again)
        assert all(after[s].status is OperationStatus.WITHDRAWN for s in range(5, 11))
        titles = [after[s].fields["title"] for s in (11, 12, 13)]
        assert titles == ["Snug", "Larder", "Scullery"]
        assert after[1].reason == "split into Snug; Larder; Scullery"

    def test_reads_as_a_split_before_the_decision(self, service, graph, source):
        before = split(service, extracted(service, graph, source))
        proposal = extracted(service, graph, source)
        service.apply(proposal.id, [o.id for o in proposal.operations])

        after = split(service, proposal, parts=("Study 2", "Pantry 2"))

        def shape(result):
            return {
                seq: (status, code, origin)
                for seq, (status, code, origin, _title) in summary(result).items()
                if seq != 2  # the Hall: accepted in one, not the other
            }

        assert shape(after) == shape(before)

    @pytest.mark.parametrize("parts", [["Study"], ["Study", "Study"]])
    def test_bad_parts_leave_the_decision_as_it_was(self, service, graph, source, proposals, parts):
        proposal = extracted(service, graph, source)
        applied = service.apply(proposal.id, [by_seq(proposal)[1].id])
        decisions = list(proposals.decisions)

        with pytest.raises(ValueError):
            split(service, proposal, parts=parts)

        assert proposals.get(proposal.id).operations == applied.operations
        assert proposals.decisions == decisions

    def test_a_refused_reopen_changes_nothing(self, service, graph, source, reverter, proposals):
        proposal = extracted(service, graph, source)
        applied = service.apply(proposal.id, [by_seq(proposal)[1].id])
        decisions = list(proposals.decisions)
        reverter.error = ChangeProposalStateError("in use")

        with pytest.raises(ChangeProposalStateError, match="in use"):
            split(service, proposal)

        assert proposals.get(proposal.id).operations == applied.operations
        assert proposals.decisions == decisions
