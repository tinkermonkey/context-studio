"""
Integration tests for proposal storage (#1353): the SQLite repository and the
in-memory fake behave the same, and a proposal is a batch run that change
events can be tagged with.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.models import (
    Base,
    BatchRun,
    ChangeEvent,
    ChangeProposalRun,
    ProposalOperation,
)
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from domain.ontology.value_objects import SourceRevision
from domain.versioning.proposals import (
    ChangeProposal,
    ChangeScope,
    Landing,
    OperationKind,
    OperationStatus,
    OperationCount,
    OperationType,
    ProposalFilter,
    ProposalLink,
    ProposalLinkKind,
    ProposalSource,
    ProposalStatus,
    ProposedOperation,
)
from tests.fakes.fake_proposal_repository import FakeChangeProposalRepository

NOW = datetime(2026, 10, 26, 12, tzinfo=timezone.utc)


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")

        @event.listens_for(engine, "connect")
        def _fk_on(dbapi_connection, _):
            dbapi_connection.execute("PRAGMA foreign_keys=ON")

        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


@pytest.fixture(params=["sqlite", "fake"])
def repo(request, session_factory):
    if request.param == "sqlite":
        return SQLiteChangeProposalRepository(session_factory)
    return FakeChangeProposalRepository()


def _proposal(id="p1", taxonomy_id="t1", source=ProposalSource.MCP, created_at=NOW):
    return ChangeProposal(
        id=id,
        taxonomy_id=taxonomy_id,
        title="Add Furniture",
        rationale="2c decided furniture is a resource subkind.",
        source=source,
        source_detail="claude-code",
        created_at=created_at,
        operations=[
            ProposedOperation(
                seq=1,
                op=OperationType.CREATE,
                kind=OperationKind.INDIVIDUAL,
                ref="credenza",
                fields={"title": "Credenza", "class_ids": ["$furniture"]},
                evidence=[{"quote": "the credenza", "url": None, "entity_id": None}],
                probability=0.8,
                scope=ChangeScope.ADDITIVE,
            ),
            ProposedOperation(
                seq=0,
                op=OperationType.CREATE,
                kind=OperationKind.CLASS,
                ref="furniture",
                fields={"title": "Furniture", "identifier": "house_resource_furniture"},
                scope=ChangeScope.ADDITIVE,
            ),
            ProposedOperation(
                seq=2,
                op=OperationType.UPDATE,
                kind=OperationKind.CLASS,
                target_id="class-room",
                fields={"description": "A room on a floor."},
                base={"description": "A room."},
                notes="Maintainer: floors matter here.",
                scope=ChangeScope.EDITORIAL,
            ),
        ],
    )


def test_round_trip_keeps_every_field_in_seq_order(repo):
    repo.create(_proposal())

    stored = repo.get("p1")

    assert stored.title == "Add Furniture" and stored.source is ProposalSource.MCP
    assert stored.source_detail == "claude-code"
    assert stored.created_at == NOW
    assert stored.status is ProposalStatus.OPEN
    assert [o.seq for o in stored.operations] == [0, 1, 2]
    credenza = stored.operations[1]
    assert credenza.fields == {"title": "Credenza", "class_ids": ["$furniture"]}
    assert credenza.evidence == [{"quote": "the credenza", "url": None, "entity_id": None}]
    assert credenza.probability == 0.8 and credenza.ref == "credenza"
    assert stored.operations[2].base == {"description": "A room."}
    assert stored.operations[2].scope is ChangeScope.EDITORIAL
    assert stored.operations[2].notes == "Maintainer: floors matter here."
    assert credenza.notes is None


def test_get_unknown_is_none(repo):
    assert repo.get("missing") is None


def test_list_filters_and_orders_newest_first(repo):
    repo.create(_proposal("old", created_at=NOW - timedelta(hours=1)))
    repo.create(_proposal("new", created_at=NOW))
    repo.create(_proposal("chat", source=ProposalSource.CHAT))
    repo.create(_proposal("other", taxonomy_id="t2"))
    repo.set_status("old", ProposalStatus.DONE)

    assert [
        p.id
        for p in repo.list_proposals(ProposalFilter(taxonomy_id="t1", source=ProposalSource.MCP))
    ] == [
        "new",
        "old",
    ]
    assert [p.id for p in repo.list_proposals(ProposalFilter(status=ProposalStatus.DONE))] == [
        "old"
    ]
    assert repo.count_proposals(ProposalFilter(taxonomy_id="t1")) == 3
    assert repo.count_proposals(ProposalFilter(source=ProposalSource.CHAT)) == 1
    assert len(repo.list_proposals(ProposalFilter(), limit=2)) == 2


def test_list_by_the_implementation_its_origin_names(repo):
    """#1614: total and paging count only the matching proposals."""

    def made_by(proposal_id, implementation_id, created_at):
        proposal = _proposal(proposal_id, source=ProposalSource.PIPELINE, created_at=created_at)
        proposal.client_metadata = {
            "origin": {
                "pipeline_type": "individual_extraction",
                "implementation_id": implementation_id,
                "configuration_ref": "gold",
                "configuration_version": 1,
                "digest": "0123456789ab",
            }
        }
        return proposal

    for hour, (proposal_id, implementation) in enumerate(
        [("g1", "gold_check"), ("s1", "single_call"), ("g2", "gold_check"), ("g3", "gold_check")]
    ):
        repo.create(made_by(proposal_id, implementation, NOW + timedelta(hours=hour)))
    repo.create(_proposal("none"))  # no origin at all

    listed = repo.list_proposals(ProposalFilter(implementation_id="gold_check"))
    assert [p.id for p in listed] == ["g3", "g2", "g1"]
    assert repo.count_proposals(ProposalFilter(implementation_id="gold_check")) == 3
    assert repo.count_proposals(ProposalFilter(implementation_id="single_call")) == 1
    assert repo.count_proposals(ProposalFilter(implementation_id="nope")) == 0
    page = repo.list_proposals(ProposalFilter(implementation_id="gold_check"), limit=1, offset=1)
    assert [p.id for p in page] == ["g2"]
    assert (
        repo.count_proposals(
            ProposalFilter(implementation_id="gold_check", source=ProposalSource.MCP)
        )
        == 0
    )


def _decided(proposal_id, statuses, source=ProposalSource.MCP, dataset_id=None, hour=0):
    """A done proposal whose operations ended as `statuses`, in seq order."""
    proposal = _proposal(proposal_id, source=source, created_at=NOW + timedelta(hours=hour))
    proposal.status = ProposalStatus.DONE
    proposal.dataset_id = dataset_id
    for operation, status in zip(proposal.operations, statuses):
        operation.status = status
    return proposal


def test_unlanded_lists_only_what_a_client_can_land(repo):
    """#1634: landed=false leaves out proposals with nothing to land, and total agrees."""
    applied, rejected = OperationStatus.APPLIED, OperationStatus.REJECTED
    repo.create(_decided("lands", [rejected, applied, rejected], hour=1))
    repo.create(_decided("all-rejected", [rejected] * 3, hour=2))
    repo.create(_decided("re-import", [applied] * 3, source=ProposalSource.BUNDLE, hour=3))
    repo.create(_decided("into-a-dataset", [applied] * 3, dataset_id="ds-1", hour=4))
    repo.create(_decided("landed", [applied] * 3, hour=5))
    repo.set_landed("landed", Landing(revision=SourceRevision(commit="abc"), landed_at=NOW))
    unlanded = ProposalFilter(status=ProposalStatus.DONE, landed=False)

    assert [p.id for p in repo.list_proposals(unlanded)] == ["lands"]
    assert repo.count_proposals(unlanded) == 1
    assert [p.id for p in repo.list_proposals(ProposalFilter(landed=True))] == ["landed"]
    assert repo.count_proposals(ProposalFilter(status=ProposalStatus.DONE)) == 5


def test_list_by_dataset_source_and_pipeline_type(repo):
    """#1626: the filters apply in the query, so total and paging count only matches."""

    def made(proposal_id, hour, dataset_id=None, source_id=None, pipeline_type=None):
        proposal = _proposal(proposal_id, source=ProposalSource.PIPELINE)
        proposal.created_at = NOW + timedelta(hours=hour)
        proposal.dataset_id = dataset_id
        if source_id:
            proposal.client_metadata["source_id"] = source_id
        if pipeline_type:
            proposal.client_metadata["origin"] = {
                "pipeline_type": pipeline_type,
                "implementation_id": "single_call",
                "configuration_ref": "default",
                "configuration_version": 1,
                "digest": "0123456789ab",
            }
        return proposal

    repo.create(made("a", 1, dataset_id="ds-1", source_id="src-1", pipeline_type="individual"))
    repo.create(made("b", 2, dataset_id="ds-1", source_id="src-2", pipeline_type="schema"))
    repo.create(made("c", 3, dataset_id="ds-2", source_id="src-1", pipeline_type="individual"))
    repo.create(made("d", 4))

    def ids(filters, **page):
        return [p.id for p in repo.list_proposals(filters, **page)]

    assert ids(ProposalFilter(dataset_id="ds-1")) == ["b", "a"]
    assert ids(ProposalFilter(source_id="src-1")) == ["c", "a"]
    assert ids(ProposalFilter(pipeline_type="individual")) == ["c", "a"]
    assert ids(ProposalFilter(dataset_id="ds-1", source_id="src-1")) == ["a"]
    assert ids(ProposalFilter(source_id="src-1"), limit=1, offset=1) == ["a"]
    assert repo.count_proposals(ProposalFilter(pipeline_type="individual")) == 2
    assert repo.count_proposals(ProposalFilter(dataset_id="nope")) == 0


def test_a_summary_list_counts_operations_without_loading_them(repo):
    """#1626: with_operations=False leaves them out; operation_tallies counts them."""
    proposal = _proposal()
    proposal.operations[0].status = OperationStatus.APPLIED
    repo.create(proposal)
    repo.create(_proposal("p2", created_at=NOW - timedelta(hours=1)))

    listed, _ = repo.list_proposals(ProposalFilter(), with_operations=False)

    assert listed.id == "p1" and listed.operations == []
    tallies = repo.operation_tallies(["p1", "p2", "missing"])
    assert sorted(tallies) == ["p1", "p2"]
    assert sorted(tallies["p1"], key=lambda c: (c.kind.value, c.op.value)) == [
        OperationCount(
            OperationType.CREATE,
            OperationKind.CLASS,
            OperationStatus.APPLIED,
            ChangeScope.ADDITIVE,
            1,
        ),
        OperationCount(
            OperationType.UPDATE,
            OperationKind.CLASS,
            OperationStatus.PENDING,
            ChangeScope.EDITORIAL,
            1,
        ),
        OperationCount(
            OperationType.CREATE,
            OperationKind.INDIVIDUAL,
            OperationStatus.PENDING,
            ChangeScope.ADDITIVE,
            1,
        ),
    ]
    assert repo.operation_tallies([]) == {}


def test_ties_on_created_at_order_by_id_descending(repo):
    for proposal_id in ("a", "b", "c"):
        repo.create(_proposal(proposal_id))

    assert [p.id for p in repo.list_proposals(ProposalFilter())] == ["c", "b", "a"]


def test_created_at_with_an_offset_keeps_its_instant(repo):
    pacific = timezone(timedelta(hours=-7))
    repo.create(_proposal(created_at=datetime(2026, 10, 26, 5, tzinfo=pacific)))

    assert repo.get("p1").created_at == datetime(2026, 10, 26, 12, tzinfo=timezone.utc)


def test_creating_an_existing_proposal_is_rejected(repo):
    repo.create(_proposal())

    with pytest.raises(ValueError, match="already exists"):
        repo.create(_proposal())


def test_save_operations_on_an_unknown_proposal_is_rejected(repo):
    with pytest.raises(ValueError, match="No proposal"):
        repo.save_operations("missing", [])


def test_save_operations_records_outcomes(repo):
    created = repo.create(_proposal())
    furniture, credenza, _ = created.operations
    furniture.status, furniture.result_entity_id = OperationStatus.APPLIED, "class-furniture"
    credenza.status, credenza.reason = OperationStatus.FAILED, "unresolved_ref"

    repo.save_operations("p1", [furniture, credenza])

    stored = repo.get("p1").operations
    assert (stored[0].status, stored[0].result_entity_id) == (
        OperationStatus.APPLIED,
        "class-furniture",
    )
    assert (stored[1].status, stored[1].reason) == (OperationStatus.FAILED, "unresolved_ref")
    assert stored[2].status is OperationStatus.PENDING


def test_save_operations_rejects_unknown_operations(repo):
    repo.create(_proposal())
    stranger = ProposedOperation(
        seq=9, op=OperationType.DELETE, kind=OperationKind.CLASS, target_id="c9"
    )

    with pytest.raises(ValueError, match="no operations"):
        repo.save_operations("p1", [stranger])


def test_a_proposal_is_a_batch_run_change_events_can_reference(session_factory):
    repo = SQLiteChangeProposalRepository(session_factory)
    repo.create(_proposal())

    with session_factory() as session:
        run = session.get(BatchRun, "p1")
        assert isinstance(run, ChangeProposalRun) and run.run_type == "proposal"
        session.add(
            ChangeEvent(
                id="e1",
                entity_id="class-furniture",
                entity_type="class",
                operation="create",
                new_state={},
                batch_run_id="p1",
            )
        )
        session.commit()
        assert session.query(ChangeEvent).filter_by(batch_run_id="p1").count() == 1


def test_deleting_the_run_deletes_the_proposal_and_its_operations(session_factory):
    repo = SQLiteChangeProposalRepository(session_factory)
    repo.create(_proposal())

    with session_factory() as session:
        session.delete(session.get(BatchRun, "p1"))
        session.commit()
        assert session.query(ProposalOperation).count() == 0
    assert repo.get("p1") is None


def test_links_are_read_from_either_end_and_recorded_once(repo):
    """#1624: one link model for supersede and reversal."""
    repo.create(_proposal("old"))
    repo.create(_proposal("new"))
    link = ProposalLink("new", ProposalLinkKind.SUPERSEDES, "old", NOW, note="reworded")

    repo.add_link(link)
    repo.add_link(link)

    assert repo.links_of("old") == [link]
    assert repo.links_of("new") == [link]
    assert repo.links_of("p-none") == []


def test_links_of_many_reads_each_proposals_links_as_links_of_does(repo):
    """#1746: a page's links in one read."""
    for proposal_id in ("a", "b", "c"):
        repo.create(_proposal(proposal_id))
    repo.add_link(ProposalLink("b", ProposalLinkKind.SUPERSEDES, "a", NOW))
    repo.add_link(ProposalLink("c", ProposalLinkKind.REVERSES, "b", NOW))

    many = repo.links_of_many(["a", "b", "p-none"])

    assert many == {"a": repo.links_of("a"), "b": repo.links_of("b"), "p-none": []}
    assert len(many["b"]) == 2
    assert repo.links_of_many([]) == {}


def test_get_many_reads_the_existing_proposals_with_or_without_operations(repo):
    repo.create(_proposal("a"))
    repo.create(_proposal("b"))

    full = repo.get_many(["a", "b", "p-none"])
    bare = repo.get_many(["a"], with_operations=False)

    assert set(full) == {"a", "b"}
    assert full["a"] == repo.get("a")
    assert bare["a"].operations == []
    assert repo.get_many([]) == {}


def test_amend_operations_rewrites_what_an_amendment_changes(repo):
    """#1624: fields, base, scope, status and the amendment history, by id."""
    created = repo.create(_proposal())
    _, _, update = created.operations
    update.fields = {"description": "A room on a floor, with a door."}
    update.status = OperationStatus.WITHDRAWN
    update.amended_at = NOW
    update.amendments = [{"fields": {"description": "A room on a floor."}, "amended_at": "x"}]

    repo.amend_operations("p1", [update])

    stored = repo.get("p1").operations[2]
    assert stored.fields == {"description": "A room on a floor, with a door."}
    assert stored.status is OperationStatus.WITHDRAWN
    assert stored.amended_at == NOW
    assert stored.amendments == update.amendments
    with pytest.raises(ValueError):
        repo.amend_operations("missing", [update])
