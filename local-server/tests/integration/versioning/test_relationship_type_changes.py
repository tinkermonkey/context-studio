"""
Schema changes to a relationship type, end to end on a small made-up taxonomy
(no DR data): a reverse swaps the ends of every relationship of the type in
place (ids, attributes, provenance and creation time kept) and a rename keeps
them, in one transaction with the type's change; an in-use retarget waits for
a resolution, and a move resolution carries the relationships to a type they
fit; a triple edit (predicate, domain and range together) applies as any
update does; and reverting the proposal restores types and relationships, and
reverting the run that made a relationship still removes it after a reverse.

On file-backed SQLite with foreign keys enforced, the services wired as app.py
wires them (transaction scope, change recording).
"""

import dataclasses
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.interchange.services import get_current_batch_run_id, set_batch_run_context
from domain.ontology.entities import Relationship
from domain.ontology.services import OntologyService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    InUseResolution,
    OperationDraft,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
    ResolutionStrategy,
)
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder
from tests.utils.parent_rows import create_batch_run_row
from tests.utils.reverted_proposals import revert

MOVE = ResolutionStrategy.MOVE


@pytest.fixture(scope="module")
def library_db():
    """A small library taxonomy, built once and copied per test."""
    with tempfile.TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "library.db"
        engine = create_local_db_engine(f"sqlite:///{path}")
        Base.metadata.create_all(engine)
        repo = SQLiteOntologyRepository(session_factory=sessionmaker(bind=engine))
        ontology = OntologyService(repo, FakeEmbeddingService(), InProcessEventPublisher())
        taxonomy = ontology.create_taxonomy(title="Library", identifier="library")
        for predicate in ("holds", "lends", "shelves", "borrows", "cites"):
            ontology.create_predicate(taxonomy.id, predicate)
        scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Collection")
        branch = ontology.create_class(scheme.id, "Branch")
        book = ontology.create_class(scheme.id, "Book")
        member = ontology.create_class(scheme.id, "Member")
        journal = ontology.create_class(scheme.id, "Journal")
        # branch holds book (3 relationships); branch lends book (one more), so a
        # type with the same ends already exists; member borrows book is reversed
        # in the tests; branch holds journal is used by one relationship.
        for identifier, predicate, domain, range_ in (
            ("branch_holds_book", "holds", branch, book),
            ("branch_lends_book", "lends", branch, book),
            ("member_borrows_book", "borrows", member, book),
            ("branch_holds_journal", "holds", branch, journal),
            ("branch_shelves_journal", "shelves", branch, journal),
        ):
            ontology.create_property_definition(
                identifier,
                identifier.replace("_", " "),
                canonical_predicate=predicate,
                domain_class_id=domain.id,
                range_class_id=range_.id,
            )
        branches = [ontology.create_individual(branch.id, f"Branch {n}") for n in (1, 2)]
        books = [ontology.create_individual(book.id, f"Book {n}") for n in (1, 2, 3)]
        members = [ontology.create_individual(member.id, f"Member {n}") for n in (1, 2)]
        journal_1 = ontology.create_individual(journal.id, "Journal 1")
        props = {p.identifier: p for p in repo.list_property_definitions(limit=None)}
        for holder, held in (
            (branches[0], books[0]),
            (branches[0], books[1]),
            (branches[1], books[2]),
        ):
            ontology.create_relationship(holder.id, held.id, props["branch_holds_book"].id)
        ontology.create_relationship(branches[1].id, books[0].id, props["branch_lends_book"].id)
        for lender, held in ((members[0], books[0]), (members[1], books[1])):
            ontology.create_relationship(lender.id, held.id, props["member_borrows_book"].id)
        ontology.create_relationship(branches[0].id, journal_1.id, props["branch_holds_journal"].id)
        engine.dispose()
        yield path


@pytest.fixture()
def parts(library_db, tmp_path):
    db = tmp_path / "local.db"
    db.write_bytes(library_db.read_bytes())
    engine = create_local_db_engine(f"sqlite:///{db}")
    factory = SharedSessionFactory(sessionmaker(bind=engine))
    repo = SQLiteOntologyRepository(session_factory=factory)
    change_repo = SQLiteChangeRepository(session_factory=factory)
    publisher = InProcessEventPublisher()
    wire_change_recorder(publisher, change_repo)
    ontology = OntologyService(repo, FakeEmbeddingService(), publisher)
    revert_service = RevertService(
        change_repo=change_repo,
        ontology_repo=repo,
        transaction_scope=SqliteTransactionScope(factory),
    )
    proposals = ProposalService(
        SQLiteChangeProposalRepository(factory),
        ontology,
        repo,
        revert_service,
        transaction_scope=SqliteTransactionScope(factory),
        event_publisher=publisher,
    )
    yield SimpleNamespace(
        repo=repo,
        proposals=proposals,
        ontology=ontology,
        revert=revert_service,
        factory=factory,
        taxonomy=repo.get_by_identifier("library"),
    )
    engine.dispose()


def prop(repo, identifier):
    return next(p for p in repo.list_property_definitions(limit=None) if p.identifier == identifier)


def cls(repo, identifier):
    return next(c for c in repo.list_classes(limit=None) if c.title.lower() == identifier)


def edges(repo, type_):
    """Each relationship of the type: id, ends, attributes, provenance and creation time."""
    return {
        (
            r.id,
            r.source_id,
            r.target_id,
            json.dumps(r.attributes, sort_keys=True),
            r.source_run_id,
            r.created_at,
        )
        for r in repo.list_relationships(property_id=type_.id, limit=None)
    }


def swapped(found):
    return {(i, t, s, a, run, at) for i, s, t, a, run, at in found}


def snap(entity):
    return {
        k: v for k, v in dataclasses.asdict(entity).items() if k not in {"last_modified", "version"}
    }


def propose_edits(parts, title, *types):
    """A proposal of title updates of the types, to apply with edits."""
    return parts.proposals.propose(
        parts.taxonomy.id,
        title,
        [
            OperationDraft(
                seq=seq, op="update", kind="property", target_id=t.id, fields={"title": "x"}
            )
            for seq, t in enumerate(types, start=1)
        ],
        ProposalSource.MCP,
    )


def reverse_and_rename(parts):
    """One proposal: reverse member_borrows_book (seq 1), rename branch_holds_book's predicate (seq 2)."""
    reversed_type = prop(parts.repo, "member_borrows_book")
    renamed_type = prop(parts.repo, "branch_holds_book")
    proposal = propose_edits(parts, "Reverse and rename", reversed_type, renamed_type)
    first, second = proposal.operations
    edits = {
        first.id: {
            "domain_class_id": reversed_type.range_class_id,
            "range_class_id": reversed_type.domain_class_id,
        },
        second.id: {"canonical_predicate": "shelves"},
    }
    return parts.proposals.apply(proposal.id, [first.id, second.id], edits=edits)


def test_the_library_uses_the_types_under_test(parts):
    """A type with no relationships would let its tests pass on empty edge sets."""
    for identifier, count in (
        ("member_borrows_book", 2),
        ("branch_holds_book", 3),
        ("branch_holds_journal", 1),
    ):
        assert len(edges(parts.repo, prop(parts.repo, identifier))) == count


def test_a_reverse_swaps_in_place_and_a_rename_keeps_the_relationships(parts):
    repo = parts.repo
    reversed_type, renamed_type = (
        prop(repo, "member_borrows_book"),
        prop(repo, "branch_holds_book"),
    )
    reversed_before, renamed_before = edges(repo, reversed_type), edges(repo, renamed_type)

    proposal = reverse_and_rename(parts)

    assert [o.status for o in proposal.operations] == [OperationStatus.APPLIED] * 2, [
        o.reason for o in proposal.operations
    ]
    after_reverse = repo.get_property_definition(reversed_type.id)
    assert after_reverse.domain_class_id == reversed_type.range_class_id
    assert after_reverse.range_class_id == reversed_type.domain_class_id
    assert repo.get_property_definition(renamed_type.id).canonical_predicate == "shelves"
    # Same ids, attributes, provenance and creation time; ends swapped.
    assert edges(repo, reversed_type) == swapped(reversed_before)
    assert edges(repo, renamed_type) == renamed_before


def test_a_reverse_swaps_a_pair_running_both_ways(parts):
    """On SQLite's (source, target, type) unique constraint: each keeps its id."""
    repo = parts.repo
    reversed_type = prop(repo, "member_borrows_book")
    one = repo.list_relationships(property_id=reversed_type.id, limit=1)[0]
    # The mirror breaks the type's domain and range, so the service refuses it
    # (#1574); data stored before that was enforced may still hold one.
    mirror = repo.save_relationship(
        Relationship(
            id=str(uuid4()),
            source_id=one.target_id,
            target_id=one.source_id,
            property_definition_id=reversed_type.id,
        )
    )
    before = edges(repo, reversed_type)

    proposal = reverse_and_rename(parts)

    assert proposal.operations[0].status is OperationStatus.APPLIED, proposal.operations[0].reason
    assert edges(repo, reversed_type) == swapped(before)
    assert repo.get_relationship(mirror.id).source_id == one.source_id

    revert(parts.proposals, proposal.id)

    assert edges(repo, reversed_type) == before


def test_a_triple_edit_applies_whole(parts):
    """Predicate, domain and range edited together: one update, relationships moved with it."""
    repo = parts.repo
    book_type = prop(repo, "branch_holds_journal")
    before = edges(repo, book_type)
    proposal = propose_edits(parts, "Journals are held by members", book_type)
    (op,) = proposal.operations
    edit = {
        "canonical_predicate": "borrows",
        "domain_class_id": cls(repo, "member").id,
        "range_class_id": cls(repo, "journal").id,
    }

    (failed,) = parts.proposals.apply(proposal.id, [op.id], edits={op.id: edit}).operations

    # It is used, so a retarget waits for a resolution
    assert failed.status is OperationStatus.FAILED
    assert "a retarget needs a resolution" in failed.reason
    assert edges(repo, book_type) == before

    unused = prop(repo, "branch_shelves_journal")
    proposal = propose_edits(parts, "Journals are borrowed", unused)
    (op,) = proposal.operations

    (applied,) = parts.proposals.apply(proposal.id, [op.id], edits={op.id: edit}).operations

    assert applied.status is OperationStatus.APPLIED, applied.reason
    after = repo.get_property_definition(unused.id)
    assert after.identifier == unused.identifier
    assert (after.canonical_predicate, after.domain_class_id, after.range_class_id) == (
        "borrows",
        edit["domain_class_id"],
        edit["range_class_id"],
    )
    assert applied.applied_fields["canonical_predicate"] == "borrows"

    revert(parts.proposals, proposal.id)

    restored = repo.get_property_definition(unused.id)
    assert snap(restored) == snap(unused)


def test_an_in_use_retarget_waits_for_a_resolution(parts):
    repo = parts.repo
    held = prop(repo, "branch_holds_book")
    before = edges(repo, held)
    proposal = propose_edits(parts, "Retarget", held)
    (op,) = proposal.operations
    edit = {"range_class_id": cls(repo, "journal").id}

    (failed,) = parts.proposals.apply(proposal.id, [op.id], edits={op.id: edit}).operations

    assert failed.status is OperationStatus.FAILED
    assert "a retarget needs a resolution" in failed.reason
    assert edges(repo, held) == before
    assert repo.get_property_definition(held.id).range_class_id == held.range_class_id


def test_a_retarget_moves_the_relationships_to_a_type_they_fit(parts):
    """Books move to branch_lends_book, which already fits them; the retargeted type is then free."""
    repo = parts.repo
    held, lent = prop(repo, "branch_holds_book"), prop(repo, "branch_lends_book")
    held_before, lent_before = edges(repo, held), edges(repo, lent)
    proposal = propose_edits(parts, "Retarget", held)
    (op,) = proposal.operations
    edit = {"range_class_id": cls(repo, "journal").id}
    resolutions = {
        op.id: InUseResolution(strategy=MOVE, replacement_property_id=lent.id),
    }

    (applied,) = parts.proposals.apply(
        proposal.id, [op.id], edits={op.id: edit}, resolutions=resolutions
    ).operations

    assert applied.status is OperationStatus.APPLIED, applied.reason
    assert repo.get_property_definition(held.id).range_class_id == edit["range_class_id"]
    assert edges(repo, held) == set()
    moved = {(s, t) for _, s, t, *_ in held_before} | {(s, t) for _, s, t, *_ in lent_before}
    assert {(s, t) for _, s, t, *_ in edges(repo, lent)} == moved

    revert(parts.proposals, proposal.id)

    assert edges(repo, held) == held_before
    assert edges(repo, lent) == lent_before
    assert repo.get_property_definition(held.id).range_class_id == held.range_class_id


def test_reverting_restores_the_types_and_their_relationships(parts):
    repo = parts.repo
    types = {i: prop(repo, i) for i in ("member_borrows_book", "branch_holds_book")}
    before = {i: snap(t) for i, t in types.items()}
    relationships = {
        r.id: snap(r)
        for t in types.values()
        for r in repo.list_relationships(property_id=t.id, limit=None)
    }
    proposal = reverse_and_rename(parts)

    revert(parts.proposals, proposal.id)

    assert parts.proposals.get(proposal.id).status is ProposalStatus.REVERSED
    assert {i: snap(repo.get_property_definition(t.id)) for i, t in types.items()} == before
    after = {
        r.id: snap(r)
        for t in types.values()
        for r in repo.list_relationships(property_id=t.id, limit=None)
    }
    assert after == relationships


def test_reverting_the_run_that_made_a_relationship_removes_it_after_a_reverse(parts):
    repo = parts.repo
    reversed_type = prop(repo, "member_borrows_book")
    member = parts.ontology.create_individual(cls(repo, "member").id, "Extracted member")
    book = parts.ontology.create_individual(cls(repo, "book").id, "Extracted book")
    previous = get_current_batch_run_id()
    run_id = create_batch_run_row(parts.factory)
    set_batch_run_context(run_id)
    try:
        made = parts.ontology.create_relationship(
            member.id, book.id, reversed_type.id, source_run_id=run_id
        )
    finally:
        set_batch_run_context(previous)
    reverse_and_rename(parts)
    assert repo.get_relationship(made.id).source_id == book.id

    parts.revert.revert(run_id)

    assert repo.get_relationship(made.id) is None
