"""
Integration tests for a class's operational definition (#1513) over real SQLite:
it persists, a proposal sets, clears and reverts it, and REST reads and writes it.
"""

import tempfile
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from adapters.web.dependencies import get_ontology_service
from adapters.web.ontology_routes import router
from domain.ontology.services import OntologyService
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, OperationKind as K
from domain.versioning.proposals import ChangeScope, OperationStatus, ProposalSource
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
        proposals = ProposalService(
            SQLiteChangeProposalRepository(shared),
            ontology,
            repo,
            RevertService(
                change_repo=change_repo,
                ontology_repo=repo,
                transaction_scope=SqliteTransactionScope(shared),
            ),
        )
        taxonomy = ontology.create_taxonomy(title="DR", identifier="dr")
        scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="API")
        operation = ontology.create_class(scheme.id, "Operation", identifier="api_operation")
        endpoint = ontology.create_class(scheme.id, "Endpoint", identifier="api_endpoint")
        yield {
            "ontology": ontology,
            "repo": repo,
            "proposals": proposals,
            "taxonomy": taxonomy,
            "scheme": scheme,
            "operation": operation,
            "endpoint": endpoint,
        }
        engine.dispose()


DEFINITION = {
    "evidence_signals": ["an HTTP method on a path", "an operationId"],
    "standard_reference": "OpenAPI 3.0 Operation Object",
}


def test_the_definition_persists(world):
    repo, ontology = world["repo"], world["ontology"]
    distinguish = [{"class_id": world["endpoint"].id, "when": "it is the path, not the action"}]

    ontology.update_class(world["operation"].id, distinguish_from=distinguish, **DEFINITION)

    stored = repo.get_class(world["operation"].id)
    assert stored.distinguish_from == distinguish
    assert stored.evidence_signals == DEFINITION["evidence_signals"]
    assert stored.standard_reference == DEFINITION["standard_reference"]
    # A class without a definition reads back empty
    assert repo.get_class(world["endpoint"].id).distinguish_from == []
    assert repo.get_class(world["endpoint"].id).evidence_signals == []


def test_a_proposal_sets_clears_and_reverts_the_definition(world):
    proposals, repo = world["proposals"], world["repo"]
    operation, endpoint = world["operation"], world["endpoint"]
    distinguish = [{"class_id": endpoint.id, "when": "it is the path, not the action"}]

    setting = proposals.propose(
        world["taxonomy"].id,
        "Operational definition",
        [
            OperationDraft(
                1,
                T.UPDATE,
                K.CLASS,
                operation.id,
                fields={"distinguish_from": distinguish, **DEFINITION},
            ),
            OperationDraft(
                2,
                T.CREATE,
                K.CLASS,
                fields={
                    "concept_scheme_id": world["scheme"].id,
                    "title": "Callback",
                    "distinguish_from": [{"class_id": operation.id, "when": "a client calls it"}],
                    "evidence_signals": ["a webhook URL"],
                },
            ),
        ],
        ProposalSource.MCP,
    )
    applied = proposals.apply(setting.id, [o.id for o in setting.operations])
    assert [o.status for o in applied.operations] == [OperationStatus.APPLIED] * 2, [
        o.reason for o in applied.operations
    ]
    assert repo.get_class(operation.id).distinguish_from == distinguish
    callback = repo.get_class(applied.operations[1].result_entity_id)
    assert callback.evidence_signals == ["a webhook URL"]

    clearing = proposals.propose(
        world["taxonomy"].id,
        "Clear it",
        [
            OperationDraft(
                1,
                T.UPDATE,
                K.CLASS,
                operation.id,
                fields={
                    "distinguish_from": None,
                    "evidence_signals": None,
                    "standard_reference": None,
                },
            )
        ],
        ProposalSource.MCP,
    )
    cleared = proposals.apply(clearing.id, [clearing.operations[0].id])
    assert cleared.operations[0].status is OperationStatus.APPLIED, cleared.operations[0].reason
    after = repo.get_class(operation.id)
    assert (after.distinguish_from, after.evidence_signals, after.standard_reference) == (
        [],
        [],
        None,
    )

    revert(proposals, clearing.id)
    restored = repo.get_class(operation.id)
    assert restored.distinguish_from == distinguish
    assert restored.standard_reference == DEFINITION["standard_reference"]


def test_a_proposal_naming_another_taxonomys_class_fails_that_operation(world):
    ontology, proposals = world["ontology"], world["proposals"]
    house = ontology.create_taxonomy(title="House", identifier="house")
    room = ontology.create_class(
        ontology.create_scheme(taxonomy_id=house.id, title="Rooms").id, "Room"
    )
    proposal = proposals.propose(
        world["taxonomy"].id,
        "Bad",
        [
            OperationDraft(
                1,
                T.UPDATE,
                K.CLASS,
                world["operation"].id,
                fields={"distinguish_from": [{"class_id": room.id, "when": "x"}]},
            )
        ],
        ProposalSource.MCP,
    )
    result = proposals.apply(proposal.id, [proposal.operations[0].id])
    assert result.operations[0].status is OperationStatus.FAILED
    assert "not a class of this taxonomy" in result.operations[0].reason


@pytest.mark.parametrize(
    "value, message",
    [
        ("the endpoint", "wrong type"),
        ([{"class_id": "x", "when": "y", "type": "z"}], "{class_id, when}"),
        ([{"class_id": "ENDPOINT", "when": " "}], "needs a when"),
        ([{"class_id": "nope", "when": "the path"}], "not an existing class"),
        ([{"class_id": "$nope", "when": "the path"}], "names no create earlier"),
    ],
)
def test_a_bad_definition_is_refused_when_proposed(world, value, message):
    endpoint_id = world["endpoint"].id
    if isinstance(value, list):
        value = [
            {**v, "class_id": endpoint_id} if v["class_id"] == "ENDPOINT" else v for v in value
        ]
    with pytest.raises(ProposalValidationError) as caught:
        world["proposals"].propose(
            world["taxonomy"].id,
            "Bad",
            [
                OperationDraft(
                    1,
                    T.CREATE,
                    K.CLASS,
                    ref="callback",
                    fields={"concept_scheme_id": world["scheme"].id, "title": "Callback"},
                ),
                OperationDraft(
                    2,
                    T.UPDATE,
                    K.CLASS,
                    world["operation"].id,
                    fields={"distinguish_from": value},
                ),
            ],
            ProposalSource.MCP,
        )
    assert message in str(caught.value.errors[0].message)


def _class_create(scheme_id, title, ref, distinguish_from=None):
    fields = {"concept_scheme_id": scheme_id, "title": title}
    if distinguish_from is not None:
        fields["distinguish_from"] = distinguish_from
    return OperationDraft(0, T.CREATE, K.CLASS, ref=ref, fields=fields)


def test_a_new_class_distinguishes_from_one_created_before_it(world):
    """#1944: distinguish_from names a class an earlier create makes, by "$ref"."""
    proposals, repo, scheme_id = world["proposals"], world["repo"], world["scheme"].id
    document = _class_create(scheme_id, "Document", "document")
    channel = _class_create(
        scheme_id, "Channel", "channel", [{"class_id": "$document", "when": "it is the content"}]
    )
    document.seq, channel.seq = 1, 2
    proposal = proposals.propose(
        world["taxonomy"].id, "Siblings", [document, channel], ProposalSource.MCP
    )
    assert proposal.operations[1].fields["distinguish_from"][0]["class_id"] == "$document"

    applied = proposals.apply(proposal.id, [o.id for o in proposal.operations])
    assert [o.status for o in applied.operations] == [OperationStatus.APPLIED] * 2, [
        o.reason for o in applied.operations
    ]
    document_id, channel_id = (o.result_entity_id for o in applied.operations)
    assert repo.get_class(channel_id).distinguish_from == [
        {"class_id": document_id, "when": "it is the content"}
    ]


def test_a_distinguish_from_ref_to_a_create_not_applied_fails(world):
    proposals, scheme_id = world["proposals"], world["scheme"].id
    document = _class_create(scheme_id, "Document", "document")
    channel = _class_create(
        scheme_id, "Channel", "channel", [{"class_id": "$document", "when": "it is the content"}]
    )
    document.seq, channel.seq = 1, 2
    proposal = proposals.propose(
        world["taxonomy"].id, "Siblings", [document, channel], ProposalSource.MCP
    )

    result = proposals.apply(proposal.id, [proposal.operations[1].id])
    assert result.operations[1].status is OperationStatus.FAILED
    assert result.operations[1].reason.startswith("unresolved_ref")


def test_a_distinguish_from_ref_must_name_a_class_create(world):
    with pytest.raises(ProposalValidationError) as caught:
        world["proposals"].propose(
            world["taxonomy"].id,
            "Bad",
            [
                OperationDraft(
                    1,
                    T.CREATE,
                    K.SCHEME,
                    ref="other",
                    fields={"taxonomy_id": world["taxonomy"].id, "title": "Other"},
                ),
                OperationDraft(
                    2,
                    T.UPDATE,
                    K.CLASS,
                    world["operation"].id,
                    fields={"distinguish_from": [{"class_id": "$other", "when": "x"}]},
                ),
            ],
            ProposalSource.MCP,
        )
    assert "is a scheme, not a class" in caught.value.errors[0].message


def _siblings(world):
    """#1983: two new classes that name each other: create A, create B naming A, update $A."""
    scheme_id = world["scheme"].id
    document = _class_create(scheme_id, "Document", "document")
    channel = _class_create(
        scheme_id, "Channel", "channel", [{"class_id": "$document", "when": "it is the content"}]
    )
    back = OperationDraft(
        3,
        T.UPDATE,
        K.CLASS,
        "$document",
        fields={"distinguish_from": [{"class_id": "$channel", "when": "it carries the content"}]},
    )
    document.seq, channel.seq = 1, 2
    return world["proposals"].propose(
        world["taxonomy"].id, "Siblings", [document, channel, back], ProposalSource.MCP
    )


def test_two_new_classes_distinguish_each_other_in_one_proposal(world):
    proposals, repo = world["proposals"], world["repo"]
    proposal = _siblings(world)
    assert proposal.operations[2].target_id == "$document"
    # Its base is read when it applies, so the review never flags it stale
    assert proposals.stale_operation_ids(proposal) == set()
    assert proposal.operations[2].scope is ChangeScope.EDITORIAL  # as on an existing class

    applied = proposals.apply(proposal.id, [o.id for o in proposal.operations])

    assert [o.status for o in applied.operations] == [OperationStatus.APPLIED] * 3, [
        o.reason for o in applied.operations
    ]
    document_id, channel_id, updated_id = (o.result_entity_id for o in applied.operations)
    assert updated_id == document_id
    assert repo.get_class(document_id).distinguish_from == [
        {"class_id": channel_id, "when": "it carries the content"}
    ]
    assert repo.get_class(channel_id).distinguish_from == [
        {"class_id": document_id, "when": "it is the content"}
    ]
    assert applied.operations[2].target_id == "$document"
    assert applied.operations[2].base == {"distinguish_from": []}


def test_an_update_of_a_new_class_waits_for_its_create(world):
    proposal = _siblings(world)

    proposals = world["proposals"]
    created = proposals.apply(proposal.id, [proposal.operations[0].id])
    assert proposals.stale_operation_ids(created) == set()

    result = proposals.apply(proposal.id, [proposal.operations[2].id])

    assert result.operations[2].status is OperationStatus.FAILED
    assert result.operations[2].reason.startswith("unresolved_ref")


def test_an_update_of_a_new_class_naming_a_rejected_create_fails(world):
    proposals = world["proposals"]
    proposal = _siblings(world)
    document, channel, back = proposal.operations
    proposals.reject(proposal.id, [channel.id])

    result = proposals.apply(proposal.id, [document.id, back.id])

    assert result.operations[0].status is OperationStatus.APPLIED
    assert result.operations[2].status is OperationStatus.FAILED
    assert result.operations[2].reason.startswith("unresolved_ref")


@pytest.mark.parametrize(
    ("draft", "message"),
    [
        (
            OperationDraft(2, T.UPDATE, K.CLASS, "$document", fields={"title": "Doc"}),
            "sets only distinguish_from",
        ),
        (
            OperationDraft(2, T.DELETE, K.CLASS, "$document"),
            "Only a class update can target $document",
        ),
        (
            OperationDraft(
                2,
                T.UPDATE,
                K.CLASS,
                "$later",
                fields={"distinguish_from": [{"class_id": "$document", "when": "x"}]},
            ),
            "names no create earlier in the proposal",
        ),
        (
            OperationDraft(
                2,
                T.UPDATE,
                K.CLASS,
                "$document",
                fields={"distinguish_from": [{"class_id": "$document", "when": "x"}]},
            ),
            "can't distinguish itself",
        ),
    ],
)
def test_an_update_of_a_new_class_is_refused_beyond_distinguish_from(world, draft, message):
    document = _class_create(world["scheme"].id, "Document", "document")
    document.seq = 1
    with pytest.raises(ProposalValidationError) as caught:
        world["proposals"].propose(
            world["taxonomy"].id, "Bad", [document, draft], ProposalSource.MCP
        )
    assert message in caught.value.errors[0].message


def test_standard_reference_takes_anchored_edits(world):
    """#1944: standard_reference is a long text field, edited by anchors like a description."""
    ontology, proposals, repo = world["ontology"], world["proposals"], world["repo"]
    operation = world["operation"]
    ontology.update_class(operation.id, standard_reference="OpenAPI 3.0 Operation Object")

    proposal = proposals.propose(
        world["taxonomy"].id,
        "Newer OpenAPI",
        [
            OperationDraft(
                1,
                T.UPDATE,
                K.CLASS,
                operation.id,
                fields={"standard_reference": {"edits": [{"replace": "3.0", "with": "3.1"}]}},
            )
        ],
        ProposalSource.MCP,
    )
    stored = proposal.operations[0]
    assert stored.fields["standard_reference"] == "OpenAPI 3.1 Operation Object"
    assert stored.text_edits == {"standard_reference": [{"replace": "3.0", "with": "3.1"}]}

    applied = proposals.apply(proposal.id, [stored.id])
    assert applied.operations[0].status is OperationStatus.APPLIED, applied.operations[0].reason
    assert repo.get_class(operation.id).standard_reference == "OpenAPI 3.1 Operation Object"


def test_a_proposal_can_keep_a_class_deleted_since(world):
    ontology, proposals = world["ontology"], world["proposals"]
    operation, endpoint = world["operation"], world["endpoint"]
    gone = ontology.create_class(world["scheme"].id, "Gone")
    ontology.update_class(operation.id, distinguish_from=[{"class_id": gone.id, "when": "old"}])
    ontology.delete_class(gone.id)

    proposal = proposals.propose(
        world["taxonomy"].id,
        "Add the endpoint",
        [
            OperationDraft(
                1,
                T.UPDATE,
                K.CLASS,
                operation.id,
                fields={
                    "distinguish_from": [
                        {"class_id": gone.id, "when": "old"},
                        {"class_id": endpoint.id, "when": "the path"},
                    ]
                },
            )
        ],
        ProposalSource.MCP,
    )
    result = proposals.apply(proposal.id, [proposal.operations[0].id])
    assert result.operations[0].status is OperationStatus.APPLIED, result.operations[0].reason


def test_rest_reads_and_writes_the_definition(world):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_ontology_service] = lambda: world["ontology"]
    client = TestClient(app)
    operation, endpoint = world["operation"], world["endpoint"]

    updated = client.put(
        f"/api/classes/{operation.id}",
        json={"distinguish_from": [{"class_id": endpoint.id, "when": "the path"}], **DEFINITION},
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["distinguish_from"] == [{"class_id": endpoint.id, "when": "the path"}]
    assert body["evidence_signals"] == DEFINITION["evidence_signals"]
    assert body["standard_reference"] == DEFINITION["standard_reference"]

    # A title-only update leaves the definition alone; empty values clear it
    assert (
        client.put(f"/api/classes/{operation.id}", json={"title": "Op"}).json()[
            "standard_reference"
        ]
        == DEFINITION["standard_reference"]
    )
    cleared = client.put(
        f"/api/classes/{operation.id}",
        json={"distinguish_from": [], "evidence_signals": [], "standard_reference": ""},
    ).json()
    assert (cleared["distinguish_from"], cleared["evidence_signals"]) == ([], [])
    assert cleared["standard_reference"] is None

    created = client.post(
        f"/api/schemes/{world['scheme'].id}/classes",
        json={"title": "Callback", "evidence_signals": ["a webhook URL"]},
    )
    assert created.status_code in (200, 201), created.text
    assert created.json()["evidence_signals"] == ["a webhook URL"]

    bad = client.put(
        f"/api/classes/{operation.id}",
        json={"distinguish_from": [{"class_id": "nope", "when": "x"}]},
    )
    assert bad.status_code == 400, bad.text


def _required_attribute(seq, class_id):
    return OperationDraft(
        seq,
        T.CREATE,
        K.ATTRIBUTE,
        fields={
            "class_id": class_id,
            "identifier": "method",
            "title": "Method",
            "datatype": "string",
            "is_required": True,
        },
    )


def test_a_required_attribute_on_a_class_the_proposal_creates_is_additive(world):
    """#1944: no element of a class the proposal creates exists, so nothing breaks."""
    proposals, scheme_id = world["proposals"], world["scheme"].id
    callback = _class_create(scheme_id, "Callback", "callback")
    callback.seq = 1
    proposal = proposals.propose(
        world["taxonomy"].id,
        "New class",
        [callback, _required_attribute(2, "$callback")],
        ProposalSource.MCP,
    )
    assert proposal.operations[1].scope is ChangeScope.ADDITIVE

    existing = proposals.propose(
        world["taxonomy"].id,
        "Existing class",
        [_required_attribute(1, world["operation"].id)],
        ProposalSource.MCP,
    )
    assert existing.operations[0].scope is ChangeScope.BREAKING
