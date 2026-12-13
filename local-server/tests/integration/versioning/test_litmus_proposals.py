"""
Integration tests (#1993): litmus tests, their attachments and their examples
are created and changed only through proposals, over real SQLite wired as in
app.py. A proposal is checked against its taxonomy when proposed, applied
through LitmusService under the proposal's run, and undone by reverting it.
"""

import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.litmus_repo import SQLiteLitmusRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.litmus.services import LitmusService
from domain.litmus.value_objects import LitmusState
from domain.ontology.services import OntologyService
from domain.versioning.approval_policy import ApprovalPolicy, AutoApplyRule
from domain.versioning.exceptions import (
    ProposalValidationError,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    ChangeScope,
    OperationDraft,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
)
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.utils.reverted_proposals import revert
from tests.fakes.fake_approval_policy_repository import FakeApprovalPolicyRepository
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
    """Two taxonomies, a litmus service and a proposal service, as app.py wires them."""

    def __init__(self, session_factory):
        shared = SharedSessionFactory(session_factory)
        self.repo = SQLiteOntologyRepository(session_factory=shared)
        self.changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, self.changes)
        self.ontology = OntologyService(self.repo, FakeEmbeddingService(), publisher)
        self.litmus_repo = SQLiteLitmusRepository(shared)
        self.litmus = LitmusService(self.litmus_repo, self.repo, publisher)
        self.policies = FakeApprovalPolicyRepository()
        self.service = ProposalService(
            SQLiteChangeProposalRepository(shared),
            self.ontology,
            self.repo,
            RevertService(
                change_repo=self.changes,
                ontology_repo=self.repo,
                transaction_scope=SqliteTransactionScope(shared),
                litmus_repo=self.litmus_repo,
            ),
            transaction_scope=SqliteTransactionScope(shared),
            approval_policies=self.policies,
            litmus_service=self.litmus,
        )
        o = self.ontology
        self.dr = o.create_taxonomy(title="DR spec", identifier="dr_spec")
        self.scheme = o.create_scheme(
            taxonomy_id=self.dr.id, title="Motivation", identifier="motivation"
        )
        self.risk = o.create_class(self.scheme.id, "Risk", identifier="risk")
        self.assessment = o.create_class(self.scheme.id, "Assessment", identifier="assessment")
        self.serves = o.create_predicate(self.dr.id, "serves")
        self.outage = o.create_individual(self.risk.id, "Data center outage")
        self.c4 = o.create_taxonomy(title="C4", identifier="c4")
        c4_scheme = o.create_scheme(taxonomy_id=self.c4.id, title="C4", identifier="c4_scheme")
        self.person = o.create_class(c4_scheme.id, "Person", identifier="person")

    def propose(self, *drafts, taxonomy_id=None):
        return self.service.propose(
            taxonomy_id or self.dr.id, "Risk or assessment", list(drafts), ProposalSource.MCP
        )

    def apply_all(self, proposal):
        applied = self.service.apply(proposal.id, [o.id for o in proposal.operations])
        assert all(o.status is OperationStatus.APPLIED for o in applied.operations), [
            o.reason for o in applied.operations
        ]
        return applied

    def test_draft(self, seq=1, ref="test", **fields):
        return OperationDraft(
            seq,
            T.CREATE,
            K.LITMUS_TEST,
            ref=ref,
            fields={
                "identifier": "names_a_possible_harm",
                "question": "Does the text name something that could go wrong?",
                **fields,
            },
        )

    def attachment_draft(self, seq, entity_id, kind="class", test="$test", polarity="toward"):
        return OperationDraft(
            seq,
            T.CREATE,
            K.LITMUS_ATTACHMENT,
            fields={
                "test_id": test,
                "entity_kind": kind,
                "entity_id": entity_id,
                "polarity": polarity,
            },
        )

    def example_draft(self, seq, answer=True, test="$test", **fields):
        return OperationDraft(
            seq,
            T.CREATE,
            K.LITMUS_EXAMPLE,
            fields={
                "test_id": test,
                "snippet": "A regional outage could take the service down for hours.",
                "expected_answer": answer,
                "reason": "It names a harm that might happen.",
                **fields,
            },
        )

    def a_test(self):
        """A stored test on Risk (toward) and Assessment (away), with one example."""
        applied = self.apply_all(
            self.propose(
                self.test_draft(),
                self.attachment_draft(2, self.risk.id),
                self.attachment_draft(3, self.assessment.id, polarity="away"),
                self.example_draft(4),
            )
        )
        return self.litmus_repo.get_test(applied.operations[0].result_entity_id)


@pytest.fixture()
def world(session_factory):
    return World(session_factory)


def errors_of(excinfo):
    return {(e.seq, e.code) for e in excinfo.value.errors}


def test_a_test_its_attachments_and_examples_land_together_and_revert_away(world):
    proposal = world.propose(
        world.test_draft(),
        world.attachment_draft(2, world.risk.id),
        world.attachment_draft(3, world.assessment.id, polarity="away"),
        world.attachment_draft(4, world.outage.id, kind="individual"),
        world.example_draft(5, origin="reviewer"),
        world.example_draft(6, answer=False, snippet="We assessed the outage last week."),
    )
    assert {o.scope for o in proposal.operations} == {ChangeScope.ADDITIVE}

    applied = world.apply_all(proposal)
    test = world.litmus_repo.get_test(applied.operations[0].result_entity_id)
    assert (test.taxonomy_id, test.identifier, test.state) == (
        world.dr.id,
        "names_a_possible_harm",
        LitmusState.DRAFT,
    )
    attachments = world.litmus_repo.list_attachments(test.id)
    assert {(a.entity_id, a.entity_kind.value, a.polarity.value) for a in attachments} == {
        (world.risk.id, "class", "toward"),
        (world.assessment.id, "class", "away"),
        (world.outage.id, "individual", "toward"),
    }
    examples = world.litmus_repo.list_examples(test.id)
    assert sorted((e.expected_answer, e.origin.value) for e in examples) == [
        (False, "draft"),
        (True, "reviewer"),
    ]
    assert [t.id for t in world.litmus.list_tests(entity_id=world.risk.id)] == [test.id]
    events = world.changes.get_changes(batch_run_id=proposal.id, limit=None).events
    assert {e.entity_type for e in events} == {
        "litmus_test",
        "litmus_attachment",
        "litmus_example",
    }

    revert(world.service, proposal.id)
    assert world.litmus_repo.get_test(test.id) is None
    assert world.litmus_repo.list_tests(entity_id=world.risk.id) == []
    assert world.service.get(proposal.id).status is ProposalStatus.REVERSED


def test_updates_and_deletes_apply_and_revert(world):
    test = world.a_test()
    away = next(
        a for a in world.litmus_repo.list_attachments(test.id) if a.polarity.value == "away"
    )
    example = world.litmus_repo.list_examples(test.id)[0]
    proposal = world.propose(
        OperationDraft(
            1, T.UPDATE, K.LITMUS_TEST, test.id, fields={"question": "Could it go wrong?"}
        ),
        OperationDraft(2, T.UPDATE, K.LITMUS_ATTACHMENT, away.id, fields={"polarity": "toward"}),
        OperationDraft(3, T.UPDATE, K.LITMUS_EXAMPLE, example.id, fields={"reason": "A harm."}),
        OperationDraft(4, T.UPDATE, K.LITMUS_TEST, test.id, fields={"state": "retired"}),
    )
    assert proposal.operations[2].scope is ChangeScope.EDITORIAL
    world.apply_all(proposal)
    changed = world.litmus_repo.get_test(test.id)
    assert (changed.question, changed.state) == ("Could it go wrong?", LitmusState.RETIRED)
    assert world.litmus_repo.get_attachment(away.id).polarity.value == "toward"
    assert world.litmus_repo.get_example(example.id).reason == "A harm."

    revert(world.service, proposal.id)
    restored = world.litmus_repo.get_test(test.id)
    assert (restored.question, restored.state) == (test.question, LitmusState.DRAFT)
    assert world.litmus_repo.get_attachment(away.id).polarity.value == "away"
    assert world.litmus_repo.get_example(example.id).reason == example.reason

    deleting = world.propose(OperationDraft(1, T.DELETE, K.LITMUS_TEST, test.id))
    world.apply_all(deleting)
    assert world.litmus_repo.get_test(test.id) is None
    revert(world.service, deleting.id)
    assert world.litmus_repo.get_test(test.id) is not None
    assert len(world.litmus_repo.list_attachments(test.id)) == 2
    assert len(world.litmus_repo.list_examples(test.id)) == 1


def test_a_new_class_and_a_test_on_it_land_together(world):
    proposal = world.propose(
        OperationDraft(
            1,
            T.CREATE,
            K.CLASS,
            ref="threat",
            fields={"concept_scheme_id": world.scheme.id, "title": "Threat"},
        ),
        world.test_draft(2),
        world.attachment_draft(3, "$threat"),
    )
    applied = world.apply_all(proposal)
    threat_id = applied.operations[0].result_entity_id
    test_id = applied.operations[1].result_entity_id
    assert [a.entity_id for a in world.litmus_repo.list_attachments(test_id)] == [threat_id]


def test_reverting_a_class_a_later_test_sits_on_proposes_deleting_it(world):
    """The reversal deletes the class like any delete; its reviewer decides it."""
    created = world.apply_all(
        world.propose(
            OperationDraft(
                1,
                T.CREATE,
                K.CLASS,
                ref="threat",
                fields={"concept_scheme_id": world.scheme.id, "title": "Threat"},
            )
        )
    )
    threat_id = created.operations[0].result_entity_id
    world.apply_all(world.propose(world.test_draft(), world.attachment_draft(2, threat_id)))
    reversal = world.service.propose_reversal(created.id)
    assert [(o.op, o.kind, o.target_id) for o in reversal.operations] == [
        (T.DELETE, K.CLASS, threat_id)
    ]


def test_a_test_cannot_be_proposed_as_kept(world):
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(world.test_draft(state="kept"))
    assert {seq for seq, _ in errors_of(excinfo)} == {1}

    test = world.a_test()
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(OperationDraft(1, T.UPDATE, K.LITMUS_TEST, test.id, fields={"state": "kept"}))
    assert {seq for seq, _ in errors_of(excinfo)} == {1}


def test_identifiers_are_unique_in_the_taxonomy_and_the_proposal(world):
    world.a_test()
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(world.test_draft())
    assert {seq for seq, _ in errors_of(excinfo)} == {1}

    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(
            world.test_draft(1, ref="a", identifier="same"),
            world.test_draft(2, ref="b", identifier="same"),
        )
    assert {seq for seq, _ in errors_of(excinfo)} == {2}

    # Another taxonomy may reuse it.
    world.apply_all(world.propose(world.test_draft(), taxonomy_id=world.c4.id))


def test_attachments_stay_inside_the_taxonomy(world):
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(
            world.test_draft(),
            world.attachment_draft(2, world.person.id),
            world.attachment_draft(3, world.serves.id, kind="class"),
            world.attachment_draft(4, "no-such-class"),
        )
    assert {seq for seq, _ in errors_of(excinfo)} == {2, 3, 4}

    test = world.a_test()
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(
            world.attachment_draft(1, world.person.id, test=test.id),
            taxonomy_id=world.c4.id,
        )
    assert {seq for seq, _ in errors_of(excinfo)} == {1}


def test_a_test_sits_on_an_entity_once(world):
    test = world.a_test()
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(world.attachment_draft(1, world.risk.id, test=test.id))
    assert {seq for seq, _ in errors_of(excinfo)} == {1}

    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(
            world.test_draft(identifier="another_test"),
            world.attachment_draft(2, world.risk.id),
            world.attachment_draft(3, world.risk.id, polarity="away"),
        )
    assert {seq for seq, _ in errors_of(excinfo)} == {3}


def test_a_ref_must_name_a_create_of_the_kind_attached(world):
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(
            OperationDraft(
                1,
                T.CREATE,
                K.CLASS,
                ref="threat",
                fields={"concept_scheme_id": world.scheme.id, "title": "Threat"},
            ),
            world.test_draft(2),
            world.attachment_draft(3, "$threat", kind="predicate"),
        )
    assert {seq for seq, _ in errors_of(excinfo)} == {3}


def test_examples_need_their_fields(world):
    with pytest.raises(ProposalValidationError) as excinfo:
        world.propose(
            world.test_draft(),
            OperationDraft(
                2, T.CREATE, K.LITMUS_EXAMPLE, fields={"test_id": "$test", "snippet": "Text."}
            ),
        )
    assert {seq for seq, _ in errors_of(excinfo)} == {2}


def test_reverting_a_delete_whose_identifier_was_taken_again_fails_the_restore(world):
    test = world.a_test()
    deleting = world.propose(OperationDraft(1, T.DELETE, K.LITMUS_TEST, test.id))
    world.apply_all(deleting)
    world.apply_all(world.propose(world.test_draft()))
    reversal = revert(world.service, deleting.id)
    assert {o.status for o in reversal.operations} == {OperationStatus.FAILED}
    assert "names_a_possible_harm" in reversal.operations[0].reason
    assert "is taken by" in reversal.operations[0].reason


def test_reverting_an_attachment_delete_after_attaching_again_fails_the_restore(world):
    test = world.a_test()
    risk = next(
        a for a in world.litmus_repo.list_attachments(test.id) if a.entity_id == world.risk.id
    )
    deleting = world.propose(OperationDraft(1, T.DELETE, K.LITMUS_ATTACHMENT, risk.id))
    world.apply_all(deleting)
    world.apply_all(world.propose(world.attachment_draft(1, world.risk.id, test=test.id)))
    reversal = revert(world.service, deleting.id)
    assert reversal.operations[0].status is OperationStatus.FAILED
    assert "is taken by" in reversal.operations[0].reason


def test_an_attachment_waits_for_the_class_it_names_by_ref(world):
    world.policies.save(
        ApprovalPolicy(
            world.dr.id,
            (AutoApplyRule(kind=K.LITMUS_TEST), AutoApplyRule(kind=K.LITMUS_ATTACHMENT)),
        )
    )
    drafts = [
        OperationDraft(
            1,
            T.CREATE,
            K.CLASS,
            ref="threat",
            fields={"concept_scheme_id": world.scheme.id, "title": "Threat"},
            probability=1.0,
        ),
        world.test_draft(2),
        world.attachment_draft(3, "$threat"),
    ]
    drafts[1].probability = drafts[2].probability = 1.0
    proposal = world.propose(*drafts)
    statuses = [o.status for o in world.service.get(proposal.id).operations]
    assert statuses == [OperationStatus.PENDING, OperationStatus.APPLIED, OperationStatus.PENDING]
