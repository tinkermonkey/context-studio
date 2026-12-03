"""
Integration tests (#1778): advocates' opinions on a proposal over real SQLite,
with proposals amended by ProposalService as app.py wires it. Amending an
operation makes its earlier opinions stale and leaves the other operations'
current; editing an advocate makes its earlier opinions stale and keeps the
persona they were given under.
"""

import tempfile
from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.advocate_repo import (
    SQLiteAdvocateOpinionRepository,
    SQLiteAdvocateRepository,
)
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base, ProposalDecisionRecord
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.advocacy.exceptions import AdvocateEditConflictError
from domain.advocacy.opinions import AdvocateOpinion, OpinionService, StaleReason
from domain.advocacy.services import AdvocateService
from domain.ontology.services import OntologyService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


class World:
    """A taxonomy with two classes, its proposals, an advocate and the opinion service."""

    def __init__(self, session_factory):
        shared = SharedSessionFactory(session_factory)
        self.session_factory = session_factory
        repo = SQLiteOntologyRepository(session_factory=shared)
        changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, changes)
        ontology = OntologyService(repo, FakeEmbeddingService(), publisher)
        scope = SqliteTransactionScope(shared)
        proposals = SQLiteChangeProposalRepository(shared)
        self.proposals = ProposalService(
            proposals,
            ontology,
            repo,
            RevertService(change_repo=changes, ontology_repo=repo, transaction_scope=scope),
            transaction_scope=scope,
        )
        self.advocate_repo = SQLiteAdvocateRepository(shared)
        self.advocates = AdvocateService(self.advocate_repo, repo, scope)
        self.opinion_repo = SQLiteAdvocateOpinionRepository(shared)
        self.opinions = OpinionService(self.opinion_repo, self.advocate_repo, proposals)

        self.taxonomy = ontology.create_taxonomy(title="DR spec", identifier="dr_spec")
        scheme = ontology.create_scheme(
            taxonomy_id=self.taxonomy.id, title="Security", identifier="security"
        )
        self.actor = ontology.create_class(scheme.id, "Actor", identifier="actor")
        self.role = ontology.create_class(scheme.id, "Role", identifier="role")
        self.ontologist = self.advocates.create(
            "Senior Ontologist", "the maintainers", "Cares about class boundaries."
        )

    def describe(self, seq, entity, text):
        return OperationDraft(
            seq, T.UPDATE, K.CLASS, target_id=entity.id, fields={"description": text}
        )

    def propose(self):
        return self.proposals.propose(
            self.taxonomy.id,
            "Describe the security classes",
            [
                self.describe(1, self.actor, "Someone who acts."),
                self.describe(2, self.role, "A part someone plays."),
            ],
            ProposalSource.MCP,
        )

    def give(self, proposal, seq=None, stance="support", advocate=None):
        return self.opinions.record(
            proposal.id,
            (advocate or self.ontologist).id,
            "run-1",
            stance,
            "Reads well.",
            seq=seq,
            cited_ids=[self.actor.id],
        )


@pytest.fixture
def world(session_factory):
    return World(session_factory)


def _stale(assessed):
    return {(a.opinion.seq, a.opinion.advocate_id): a.stale_reasons for a in assessed}


def test_an_opinion_round_trips(world):
    proposal = world.propose()
    given = world.give(proposal, seq=1)
    [read] = world.opinion_repo.list_opinions(proposal.id)
    assert read == given
    assert read.operation_id == proposal.operations[0].id
    assert read.advocate_version == 1
    assert read.advocate_digest == world.ontologist.digest
    assert read.cited_ids == [world.actor.id]


def test_amending_an_operation_makes_its_opinions_stale_and_no_others(world):
    proposal = world.propose()
    world.give(proposal, seq=1)
    world.give(proposal, seq=2)
    world.give(proposal)  # on the whole proposal
    assert not any(a.stale for a in world.opinions.opinions(proposal.id))

    world.proposals.amend(proposal.id, replace=[world.describe(1, world.actor, "One who acts.")])

    stale = _stale(world.opinions.opinions(proposal.id))
    me = world.ontologist.id
    assert stale[(1, me)] == (StaleReason.OPERATION_AMENDED,)
    assert stale[(2, me)] == ()
    assert stale[(None, me)] == (StaleReason.PROPOSAL_CHANGED,)
    # Stale opinions are kept, and opinions after the amendment are current
    world.give(proposal, seq=1, stance="concern")
    by_seq = world.opinions.opinions(proposal.id, seq=1)
    assert [(a.opinion.stance.value, a.stale) for a in by_seq] == [
        ("support", True),
        ("concern", False),
    ]


def test_removing_an_operation_makes_its_opinions_stale(world):
    proposal = world.propose()
    world.give(proposal, seq=2)
    world.proposals.amend(proposal.id, remove=[2])
    [assessed] = world.opinions.opinions(proposal.id, seq=2)
    assert assessed.stale_reasons == (StaleReason.OPERATION_WITHDRAWN,)


def test_editing_the_advocate_makes_its_opinions_stale_and_keeps_its_persona(world):
    proposal = world.propose()
    given = world.give(proposal, seq=1)
    world.advocates.update(world.ontologist.id, perspective="Cares about definitions.")

    [assessed] = world.opinions.opinions(proposal.id)
    assert assessed.stale_reasons == (StaleReason.ADVOCATE_EDITED,)
    persona = world.advocate_repo.get_version(world.ontologist.id, given.advocate_version)
    assert persona.perspective == "Cares about class boundaries."
    assert persona.digest == given.advocate_digest
    assert [v.version for v in world.advocate_repo.list_versions(world.ontologist.id)] == [1, 2]


def test_a_retire_keeps_no_new_version(world):
    world.advocates.retire(world.ontologist.id)
    assert [v.version for v in world.advocate_repo.list_versions(world.ontologist.id)] == [1]


def test_an_opinion_needs_a_kept_advocate_version(world):
    proposal = world.propose()
    with pytest.raises(IntegrityError):
        world.opinion_repo.save_opinion(
            AdvocateOpinion(
                proposal_id=proposal.id,
                advocate_id=world.ontologist.id,
                advocate_version=7,
                advocate_digest="x",
                run_id="run-1",
                stance="support",
                rationale="Reads well.",
                operation_state="as-proposed",
            )
        )


def test_opinions_are_not_decisions(world):
    proposal = world.propose()
    world.give(proposal, seq=1, stance="oppose")
    stored = world.proposals.get(proposal.id)
    assert [o.notes for o in stored.operations] == [None, None]
    assert [o.status.value for o in stored.operations] == ["pending", "pending"]
    with world.session_factory() as session:
        assert session.query(ProposalDecisionRecord).count() == 0


def test_two_edits_of_one_version_refuse_the_later_and_keep_the_history_true(world):
    first = world.advocate_repo.get(world.ontologist.id)
    second = world.advocate_repo.get(world.ontologist.id)
    first.edit(perspective="Cares about definitions.")
    second.edit(perspective="Cares about naming.")
    world.advocate_repo.save(first)
    with pytest.raises(AdvocateEditConflictError):
        world.advocate_repo.save(second)
    assert world.advocate_repo.get(world.ontologist.id).perspective == "Cares about definitions."
    kept = world.advocate_repo.get_version(world.ontologist.id, 2)
    assert kept.perspective == "Cares about definitions."
