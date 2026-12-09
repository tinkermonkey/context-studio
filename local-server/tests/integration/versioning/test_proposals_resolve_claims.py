"""
Integration tests (#2022): a proposal operation names the claims it resolves,
and a claim reads resolved once that operation applies. Real SQLite, wired as
in app.py.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.ontology.services import OntologyService
from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimService,
    ClaimState,
    ClaimVerdict,
    NoteSource,
    Validity,
)
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder
from tests.utils.reverted_proposals import revert


@pytest.fixture()
def world():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        shared = SharedSessionFactory(sessionmaker(bind=engine))
        repo = SQLiteOntologyRepository(session_factory=shared)
        change_repo = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, change_repo)
        ontology = OntologyService(repo, FakeEmbeddingService(), publisher)
        claim_repo = SQLiteClaimRepository(shared)
        proposals = ProposalService(
            SQLiteChangeProposalRepository(shared),
            ontology,
            repo,
            RevertService(
                change_repo=change_repo,
                ontology_repo=repo,
                transaction_scope=SqliteTransactionScope(shared),
            ),
            claims=claim_repo,
        )
        claims = ClaimService(claim_repo, repo)
        taxonomy = ontology.create_taxonomy(title="House")
        scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Vocabulary")
        room = ontology.create_class(scheme.id, "Room", description="A room")
        other = ontology.create_taxonomy(title="Garage")
        stored = claims.submit(
            taxonomy.id,
            [
                Claim(
                    taxonomy_id=taxonomy.id,
                    key=f"n#{i}",
                    text=f"Claim {i}",
                    note_ref="n",
                    note_source=NoteSource.REVIEWER,
                )
                for i in (1, 2, 3)
            ],
        )
        yield proposals, claims, taxonomy, scheme, room, other, stored
        engine.dispose()


def retitle(seq, room, title, claim_ids):
    return OperationDraft(
        seq, T.UPDATE, K.CLASS, room.id, fields={"title": title}, resolves_claim_ids=claim_ids
    )


def state_of(claims, claim):
    return claims.get(claim.id)


def test_applying_an_operation_resolves_the_claims_it_names(world):
    proposals, claims, taxonomy, _, room, _, (one, two, three) = world
    proposal = proposals.propose(
        taxonomy.id,
        "Rename",
        [retitle(1, room, "Chamber", [one.id, two.id, one.id])],
        ProposalSource.MCP,
    )
    operation = proposal.operations[0]
    assert operation.resolves_claim_ids == [one.id, two.id]
    assert proposals._proposals.get(proposal.id).operations[0].resolves_claim_ids == [
        one.id,
        two.id,
    ]
    # Pending: nothing is resolved yet
    assert claims.get(one.id).state is ClaimState.OPEN

    proposals.apply(proposal.id, [operation.id])

    for claim in (one, two):
        resolved = claims.get(claim.id)
        assert resolved.state is ClaimState.RESOLVED
        assert resolved.resolved_by_operation_id == operation.id
        assert resolved.resolved_by_proposal_id == proposal.id
    assert claims.get(three.id).state is ClaimState.OPEN

    def keys(state):
        filters = ClaimFilter(taxonomy_id=taxonomy.id, states=(state,))
        found = claims.list_claims(filters)
        assert claims.count_claims(filters) == len(found)
        return [c.key for c in found]

    assert keys(ClaimState.RESOLVED) == ["n#1", "n#2"]
    assert keys(ClaimState.OPEN) == ["n#3"]
    assert keys(ClaimState.NOT_A_DEFECT) == []


def test_a_rejected_or_withdrawn_operation_leaves_its_claims_open(world):
    proposals, claims, taxonomy, _, room, _, (one, two, _) = world
    rejected = proposals.propose(
        taxonomy.id, "Rename", [retitle(1, room, "Chamber", [one.id])], ProposalSource.MCP
    )
    proposals.reject(rejected.id, [rejected.operations[0].id])
    assert claims.get(one.id).state is ClaimState.OPEN

    withdrawn = proposals.propose(
        taxonomy.id, "Rename", [retitle(1, room, "Hall", [two.id])], ProposalSource.MCP
    )
    proposals.withdraw(withdrawn.id)
    assert claims.get(two.id).state is ClaimState.OPEN


def test_reverting_or_withdrawing_what_applied_reopens_its_claims(world):
    proposals, claims, taxonomy, _, room, _, (one, two, three) = world
    reverted = proposals.propose(
        taxonomy.id, "Rename", [retitle(1, room, "Chamber", [one.id])], ProposalSource.MCP
    )
    proposals.apply(reverted.id, [reverted.operations[0].id])
    assert claims.get(one.id).state is ClaimState.RESOLVED
    revert(proposals, reverted.id)
    assert claims.get(one.id).state is ClaimState.OPEN
    assert claims.get(one.id).resolved_by_operation_id is None

    # An open proposal with one operation applied and one waiting: withdrawing it rolls back
    withdrawn = proposals.propose(
        taxonomy.id,
        "Two steps",
        [
            retitle(1, room, "Hall", [two.id]),
            OperationDraft(
                2,
                T.CREATE,
                K.CLASS,
                ref="x",
                fields={"concept_scheme_id": room.concept_scheme_id, "title": "Kit"},
                resolves_claim_ids=[three.id],
            ),
        ],
        ProposalSource.MCP,
    )
    proposals.apply(withdrawn.id, [withdrawn.operations[0].id])
    assert claims.get(two.id).state is ClaimState.RESOLVED
    proposals.withdraw(withdrawn.id)
    assert claims.get(two.id).state is ClaimState.OPEN
    assert claims.get(three.id).state is ClaimState.OPEN


def test_a_claim_judged_not_a_defect_reads_so_until_a_proposal_resolves_it(world):
    proposals, claims, taxonomy, _, room, _, (one, two, _) = world
    claims.set_verdict(one.id, ClaimVerdict(Validity.WORKS_AS_DESIGNED, "user"))
    claims.set_verdict(two.id, ClaimVerdict(Validity.REAL_DEFECT, "user"))
    assert claims.get(one.id).state is ClaimState.NOT_A_DEFECT
    assert claims.get(two.id).state is ClaimState.JUDGED

    def keys(state):
        filters = ClaimFilter(taxonomy_id=taxonomy.id, states=(state,))
        return [c.key for c in claims.list_claims(filters)]

    assert keys(ClaimState.NOT_A_DEFECT) == ["n#1"]
    assert keys(ClaimState.JUDGED) == ["n#2"]
    assert keys(ClaimState.OPEN) == ["n#3"]

    proposal = proposals.propose(
        taxonomy.id, "Rename", [retitle(1, room, "Chamber", [one.id])], ProposalSource.MCP
    )
    proposals.apply(proposal.id, [proposal.operations[0].id])
    assert claims.get(one.id).state is ClaimState.RESOLVED
    assert keys(ClaimState.NOT_A_DEFECT) == []


def test_an_operation_may_only_name_claims_of_its_taxonomy(world):
    proposals, claims, taxonomy, _, room, other, (one, _, _) = world
    foreign = claims.submit(
        other.id,
        [
            Claim(
                taxonomy_id=other.id,
                key="g#1",
                text="Garage claim",
                note_ref="g",
                note_source=NoteSource.REVIEWER,
            )
        ],
    )[0]
    for named in ("no-such-claim", foreign.id):
        with pytest.raises(ProposalValidationError) as caught:
            proposals.propose(
                taxonomy.id, "Rename", [retitle(1, room, "Chamber", [named])], ProposalSource.MCP
            )
        assert [e.code for e in caught.value.errors] == ["claim_not_found"]
    with pytest.raises(ProposalValidationError) as caught:
        proposals.propose(
            taxonomy.id, "Rename", [retitle(1, room, "Chamber", "not-a-list")], ProposalSource.MCP
        )
    assert [e.code for e in caught.value.errors] == ["invalid"]


def test_amending_an_operation_changes_the_claims_it_names(world):
    proposals, claims, taxonomy, _, room, _, (one, two, _) = world
    proposal = proposals.propose(
        taxonomy.id, "Rename", [retitle(1, room, "Chamber", [one.id])], ProposalSource.MCP
    )
    amended = proposals.amend(proposal.id, replace=[retitle(1, room, "Chamber", [two.id])])
    operation = amended.operations[0]
    assert operation.resolves_claim_ids == [two.id]
    assert operation.amendments[0]["resolves_claim_ids"] == [one.id]

    proposals.apply(proposal.id, [operation.id])

    assert claims.get(one.id).state is ClaimState.OPEN
    assert claims.get(two.id).state is ClaimState.RESOLVED
