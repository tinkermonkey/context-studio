"""
Unit tests for #1468: a proposal deletes or moves every individual of a class
with one bulk filter, expanded into ordinary operations when it is written.
"""

import pytest

from domain.versioning import bulk as bulk_module
from domain.versioning import proposal_service as service_module
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposals import (
    BulkDraft,
    ChangeScope,
    OperationStatus,
    ProposalSource,
)
from tests.unit.domain.versioning.test_proposal_service import (  # noqa: F401 - fixtures
    K,
    T,
    by_seq,
    draft,
    graph,
    ontology,
    proposals,
    publisher,
    repo,
    reverter,
    service,
)


@pytest.fixture()
def rooms(ontology, graph):
    """Room holds Den (the graph's), Lounge and Study; Kitchen (a subclass) holds Galley."""
    lounge = ontology.create_individual(graph["room"], "Lounge")
    study = ontology.create_individual([graph["room"], graph["place"]], "Study")
    galley = ontology.create_individual(graph["kitchen"], "Galley")
    return {"lounge": lounge.id, "study": study.id, "galley": galley.id}


def bulk_of(graph, op, class_id="room", **options):
    return BulkDraft(op, graph[class_id], **options)


def propose(service, graph, operations=(), bulk=(), **options):
    return service.propose(
        graph["taxonomy"], "Bulk", list(operations), ProposalSource.MCP, bulk=list(bulk), **options
    )


def codes(raised):
    return [(e.seq, e.code) for e in raised.value.errors]


class TestExpansion:
    def test_a_delete_becomes_one_delete_per_direct_member(self, service, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])

        operations = sorted(proposal.operations, key=lambda o: o.seq)
        assert [o.op for o in operations] == [T.DELETE] * 3
        # Direct members only: Galley is a Kitchen, a subclass of Room
        assert {o.target_id for o in operations} == {graph["den"], rooms["lounge"], rooms["study"]}
        assert [o.seq for o in operations] == [1, 2, 3]
        assert all(o.status is OperationStatus.PENDING for o in operations)
        assert all(o.scope is ChangeScope.BREAKING for o in operations)
        assert all(o.base["title"] for o in operations)  # a delete's base is the whole entity
        assert {o.bulk["op"] for o in operations} == {"delete"}
        assert {o.bulk["class_id"] for o in operations} == {graph["room"]}
        assert {o.rationale for o in operations} == {"Delete every individual of Room"}

    def test_expanded_operations_are_in_title_order(self, service, repo, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])

        titles = [
            repo.get_individual(o.target_id).title
            for o in sorted(proposal.operations, key=lambda o: o.seq)
        ]
        assert titles == ["Den", "Lounge", "Study"]

    def test_a_move_swaps_the_class_in_each_individuals_class_ids(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            bulk=[
                bulk_of(graph, "move", to_class_id=graph["kitchen"], rationale="Rooms are kitchens")
            ],
        )

        operations = by_seq(proposal)
        assert {o.op for o in operations.values()} == {T.UPDATE}
        fields = {o.target_id: o.fields for o in operations.values()}
        assert fields[graph["den"]] == {"class_ids": [graph["kitchen"]]}
        # Study keeps its other class, and the new one takes the old one's place
        assert fields[rooms["study"]] == {"class_ids": [graph["kitchen"], graph["place"]]}
        assert {o.rationale for o in operations.values()} == {"Rooms are kitchens"}
        assert {o.bulk["to_class_id"] for o in operations.values()} == {graph["kitchen"]}

    def test_an_individual_already_in_the_destination_just_leaves_the_class(
        self, service, ontology, graph
    ):
        both = ontology.create_individual([graph["room"], graph["place"]], "Annexe")

        proposal = propose(
            service, graph, bulk=[bulk_of(graph, "move", to_class_id=graph["place"])]
        )

        fields = {o.target_id: o.fields for o in proposal.operations}
        assert fields[both.id] == {"class_ids": [graph["place"]]}

    def test_expanded_operations_are_numbered_after_the_explicit_ones(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            [draft(7, T.UPDATE, K.CLASS, graph["place"], description="Somewhere")],
            [bulk_of(graph, "delete")],
        )

        assert sorted(o.seq for o in proposal.operations) == [7, 8, 9, 10]
        assert by_seq(proposal)[7].bulk is None

    def test_several_filters_are_numbered_one_after_the_other(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            bulk=[
                bulk_of(graph, "delete", "kitchen"),
                bulk_of(graph, "move", "room", to_class_id=graph["place"]),
            ],
        )

        operations = by_seq(proposal)
        assert sorted(operations) == [1, 2, 3, 4]
        assert [operations[seq].bulk["op"] for seq in (1, 2)] == ["delete", "move"]

    def test_a_dry_run_expands_and_stores_nothing(self, service, proposals, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")], dry_run=True)

        assert len(proposal.operations) == 3
        assert proposals._proposals == {}

    def test_the_expanded_operations_are_stored_with_their_filter(self, service, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])

        stored = service.get(proposal.id)
        assert {o.bulk["class_id"] for o in stored.operations} == {graph["room"]}
        assert service.bulk_class_titles(stored) == {graph["room"]: "Room"}

    def test_the_set_is_frozen_when_the_proposal_is_written(self, service, ontology, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])
        later = ontology.create_individual(graph["room"], "Pantry")

        assert later.id not in {o.target_id for o in service.get(proposal.id).operations}
        # What changed since is stale, as for any operation
        ontology.update_individual(rooms["lounge"], title="Parlour")
        [lounge] = [o for o in proposal.operations if o.target_id == rooms["lounge"]]
        assert service.stale_operation_ids(service.get(proposal.id)) == {lounge.id}

    def test_applying_it_deletes_the_individuals(self, service, repo, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])

        service.apply(proposal.id, [o.id for o in proposal.operations])

        assert repo.list_individuals(class_id=graph["room"], limit=None) == []
        assert repo.get_individual(rooms["galley"]) is not None

    def test_applying_a_move_changes_the_classes(self, service, repo, graph, rooms):
        proposal = propose(
            service, graph, bulk=[bulk_of(graph, "move", to_class_id=graph["kitchen"])]
        )

        service.apply(proposal.id, [o.id for o in proposal.operations])

        assert repo.get_individual(rooms["study"]).class_ids == [graph["kitchen"], graph["place"]]
        assert repo.list_individuals(class_id=graph["room"], limit=None) == []

    def test_a_dataset_narrows_the_filter(self, service, ontology, graph):
        annex = ontology.create_dataset(graph["taxonomy"], "annex", "Annex")
        annex_den = ontology.create_individual(graph["room"], "Annex den", dataset_id=annex.id)

        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")], dataset_id=annex.id)

        assert [o.target_id for o in proposal.operations] == [annex_den.id]
        assert proposal.operations[0].bulk["dataset_id"] == annex.id

    def test_several_datasets_need_one_named(self, service, ontology, graph):
        ontology.create_dataset(graph["taxonomy"], "annex", "Annex")

        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, bulk=[bulk_of(graph, "delete")])

        assert codes(raised) == [(None, "dataset_required")]


class TestRefusals:
    def test_a_filter_that_matches_nothing_is_refused(self, service, graph):
        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, bulk=[bulk_of(graph, "delete", "kitchen")])

        assert codes(raised) == [(None, "bulk_empty")]

    @pytest.mark.parametrize(
        "make",
        [
            lambda g: BulkDraft("purge", g["room"]),
            lambda g: BulkDraft("move", g["room"]),
            lambda g: BulkDraft("move", g["room"], to_class_id=g["room"]),
            lambda g: BulkDraft("delete", g["room"], to_class_id=g["kitchen"]),
            lambda g: BulkDraft("delete", ""),
        ],
    )
    def test_a_malformed_filter_is_invalid(self, service, graph, make):
        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, bulk=[make(graph)])

        assert codes(raised) == [(None, "invalid")]

    def test_a_class_of_another_taxonomy_is_refused(self, service, ontology, graph):
        elsewhere = ontology.create_taxonomy(title="Garden")
        scheme = ontology.create_scheme(taxonomy_id=elsewhere.id, title="Plants")
        tree = ontology.create_class(scheme.id, "Tree")

        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, bulk=[bulk_of(graph, "move", to_class_id=tree.id)])

        assert codes(raised) == [(None, "endpoint_not_found")]

    def test_an_unknown_class_is_refused(self, service, graph):
        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, bulk=[BulkDraft("delete", "nope")])

        assert codes(raised) == [(None, "endpoint_not_found")]

    def test_a_proposal_with_nothing_in_it_is_still_refused(self, service, graph):
        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph)

        assert codes(raised) == [(None, "invalid")]


class TestDataset:
    def test_a_failed_dataset_lookup_expands_nothing(self, service, graph, rooms, monkeypatch):
        def refuse(*args, **kwargs):
            raise service_module._Invalid("dataset_required", "Name a dataset")

        monkeypatch.setattr(service, "_proposal_dataset", refuse)

        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, bulk=[bulk_of(graph, "delete")])

        assert codes(raised) == [(None, "dataset_required")]


class TestOverlap:
    @pytest.mark.parametrize(
        "make",
        [
            lambda g, r: draft(1, T.DELETE, K.INDIVIDUAL, r["lounge"]),
            lambda g, r: draft(1, T.UPDATE, K.INDIVIDUAL, r["lounge"], title="Parlour"),
            lambda g, r: draft(1, T.MERGE, K.INDIVIDUAL, g["den"], merged_ids=[r["lounge"]]),
            lambda g, r: draft(1, T.MERGE, K.INDIVIDUAL, r["lounge"], merged_ids=[r["galley"]]),
        ],
    )
    def test_an_explicit_operation_on_a_covered_individual_is_a_conflict(
        self, service, graph, rooms, make
    ):
        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, [make(graph, rooms)], [bulk_of(graph, "delete")])

        assert codes(raised) == [(1, "conflicting_op")]
        assert "bulk[0]" in raised.value.errors[0].message

    def test_an_operation_on_an_individual_the_filter_skips_is_fine(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            [draft(1, T.UPDATE, K.INDIVIDUAL, rooms["galley"], title="Kitchenette")],
            [bulk_of(graph, "delete")],
        )

        assert len(proposal.operations) == 4

    def test_two_filters_cant_match_the_same_individual(self, service, graph, rooms):
        with pytest.raises(ProposalValidationError) as raised:
            propose(
                service,
                graph,
                bulk=[
                    bulk_of(graph, "delete"),
                    bulk_of(graph, "move", to_class_id=graph["kitchen"]),
                ],
            )

        assert codes(raised) == [(None, "conflicting_op")]
        assert "bulk[1]" in raised.value.errors[0].message


class TestLimit:
    @pytest.fixture(autouse=True)
    def small_limit(self, monkeypatch):
        monkeypatch.setattr(service_module, "MAX_OPERATIONS", 3)
        monkeypatch.setattr(bulk_module, "MAX_OPERATIONS", 3)

    def test_the_limit_counts_what_the_filter_expands_into(self, service, graph, rooms):
        explicit = [draft(1, T.UPDATE, K.CLASS, graph["place"], description="Somewhere")]

        with pytest.raises(ProposalValidationError) as raised:
            propose(service, graph, explicit, [bulk_of(graph, "delete")])

        [error] = raised.value.errors
        assert (error.seq, error.code) == (None, "too_many_operations")
        assert "has 4 operations; at most 3" in error.message
        assert "bundle" in error.message

    def test_a_proposal_at_the_limit_is_fine(self, service, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])

        assert len(proposal.operations) == 3


class TestAmend:
    def test_add_bulk_numbers_after_every_seq_the_proposal_has(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            [
                draft(5, T.UPDATE, K.CLASS, graph["place"], description="Somewhere"),
                draft(6, T.UPDATE, K.CLASS, graph["place"], title="Spot"),
            ],
        )
        service.amend(proposal.id, remove=[6])

        amended = service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert sorted(o.seq for o in amended.operations if o.bulk) == [7, 8, 9]
        assert by_seq(amended)[6].status is OperationStatus.WITHDRAWN

    def test_an_amendment_may_be_nothing_but_a_filter(self, service, graph, rooms):
        proposal = propose(service, graph, [draft(1, T.UPDATE, K.CLASS, graph["place"], title="A")])

        amended = service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")], dry_run=True)

        assert len(amended.operations) == 4
        assert len(service.get(proposal.id).operations) == 1

    def test_a_replaced_operation_leaves_its_group(self, service, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])
        [lounge] = [o for o in proposal.operations if o.target_id == rooms["lounge"]]

        amended = service.amend(
            proposal.id,
            replace=[draft(lounge.seq, T.UPDATE, K.INDIVIDUAL, rooms["lounge"], title="Parlour")],
        )

        operations = by_seq(amended)
        assert operations[lounge.seq].bulk is None
        assert sum(1 for o in operations.values() if o.bulk) == 2

    def test_a_removed_operation_stays_in_its_group_withdrawn(self, service, graph, rooms):
        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")])

        amended = service.amend(proposal.id, remove=[1])

        assert by_seq(amended)[1].status is OperationStatus.WITHDRAWN
        assert by_seq(amended)[1].bulk is not None

    def test_an_added_operation_on_a_covered_individual_is_a_conflict(self, service, graph, rooms):
        proposal = propose(service, graph, [draft(1, T.UPDATE, K.CLASS, graph["place"], title="A")])

        with pytest.raises(ProposalValidationError) as raised:
            service.amend(
                proposal.id,
                add=[draft(2, T.UPDATE, K.INDIVIDUAL, rooms["lounge"], title="Parlour")],
                add_bulk=[bulk_of(graph, "delete")],
            )

        assert codes(raised) == [(2, "conflicting_op")]

    def test_a_kept_operation_on_a_covered_individual_is_a_conflict(self, service, graph, rooms):
        proposal = propose(
            service, graph, [draft(1, T.UPDATE, K.INDIVIDUAL, rooms["lounge"], title="Parlour")]
        )

        with pytest.raises(ProposalValidationError) as raised:
            service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert codes(raised) == [(1, "conflicting_op")]

    def test_an_applied_change_to_another_field_does_not_conflict(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            [
                draft(1, T.UPDATE, K.INDIVIDUAL, rooms["lounge"], title="Parlour"),
                draft(2, T.UPDATE, K.CLASS, graph["place"], title="A"),
            ],
        )
        service.apply(proposal.id, [by_seq(proposal)[1].id])

        amended = service.amend(
            proposal.id, add_bulk=[bulk_of(graph, "move", to_class_id=graph["place"])]
        )

        assert sum(1 for o in amended.operations if o.bulk) == 3

    def test_a_rejected_delete_of_a_member_does_not_block_a_delete_filter(
        self, service, graph, rooms
    ):
        proposal = propose(
            service,
            graph,
            [
                draft(1, T.DELETE, K.INDIVIDUAL, rooms["lounge"]),
                draft(2, T.UPDATE, K.CLASS, graph["place"], title="A"),
            ],
        )
        service.reject(proposal.id, [by_seq(proposal)[1].id])

        amended = service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert sum(1 for o in amended.operations if o.bulk) == 3

    def test_an_applied_title_change_does_not_block_a_delete_filter(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            [
                draft(1, T.UPDATE, K.INDIVIDUAL, rooms["lounge"], title="Parlour"),
                draft(2, T.UPDATE, K.CLASS, graph["place"], title="A"),
            ],
        )
        service.apply(proposal.id, [by_seq(proposal)[1].id])

        amended = service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert sum(1 for o in amended.operations if o.bulk) == 3

    def test_a_pending_operation_still_conflicts_with_the_expansion(self, service, graph, rooms):
        proposal = propose(
            service,
            graph,
            [draft(1, T.UPDATE, K.INDIVIDUAL, rooms["lounge"], title="Parlour")],
        )

        with pytest.raises(ProposalValidationError) as raised:
            service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert codes(raised) == [(1, "conflicting_op")]

    def test_seqs_past_the_limit_are_one_clear_error(self, service, graph, rooms):
        proposal = propose(
            service, graph, [draft(1_000_000, T.UPDATE, K.CLASS, graph["place"], title="A")]
        )

        with pytest.raises(ProposalValidationError) as raised:
            service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert codes(raised) == [(None, "invalid")]

    def test_the_limit_counts_the_proposals_operations(self, service, graph, rooms, monkeypatch):
        monkeypatch.setattr(service_module, "MAX_OPERATIONS", 4)
        monkeypatch.setattr(bulk_module, "MAX_OPERATIONS", 4)
        proposal = propose(
            service,
            graph,
            [
                draft(1, T.UPDATE, K.CLASS, graph["place"], title="A"),
                draft(2, T.UPDATE, K.CLASS, graph["room"], title="B"),
            ],
        )

        with pytest.raises(ProposalValidationError) as raised:
            service.amend(proposal.id, add_bulk=[bulk_of(graph, "delete")])

        assert codes(raised) == [(None, "too_many_operations")]
        assert len(service.get(proposal.id).operations) == 2


class TestSupersede:
    def test_a_bulk_proposal_can_supersede_another(self, service, graph, rooms):
        old = propose(service, graph, [draft(1, T.UPDATE, K.CLASS, graph["place"], title="A")])

        proposal = propose(service, graph, bulk=[bulk_of(graph, "delete")], supersedes=[old.id])

        assert len(proposal.operations) == 3
