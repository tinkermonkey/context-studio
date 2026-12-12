"""
Integration tests (#1451): a client does the whole round trip over MCP.

submit_proposal_document proposes a `context-studio-proposal` document as the
import script does (an invalid one stores nothing); once a reviewer applies it,
get_proposal_document returns what GET /api/proposals/{id}/document serves,
paging when too large for one result.

Built on the house bundle of `tests/integration/interchange/test_bundle.py` and
the documents of `test_proposal_document.py`, on real SQLite.
"""

import copy
import json
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat import interchange_tools
from adapters.chat.interchange_tools import build_interchange_tools
from adapters.graph.networkx_engine import NetworkXGraphEngine
from adapters.graph.rdflib_engine import RDFLibQueryEngine
from adapters.web.proposals_routes import router as proposals_router
from domain.graph.services import GraphAnalysisService
from domain.versioning.proposal_document import import_document
from domain.versioning.proposals import ProposalSource
from tests.integration.interchange.test_bundle import (  # noqa: F401 - fixtures
    importer,
    repo,
    service,
    session_factory,
)
from tests.integration.interchange.test_proposal_document import (  # noqa: F401 - fixtures
    DOCUMENT,
    house,
    mappings,
)
from tests.integration.mcp.test_mcp_run_tools import LINKS, call
from tests.integration.mcp.test_mcp_server import mcp_client


def workspace(importer, repo):  # noqa: F811
    graph = GraphAnalysisService(
        repository=repo, graph_engine=NetworkXGraphEngine(), query_engine=RDFLibQueryEngine()
    )
    return SimpleNamespace(ontology=importer._ontology, repository=repo, graph=graph)


def tools(house, repo, mappings, source=ProposalSource.MCP):  # noqa: F811
    return build_interchange_tools(house, repo, source, mappings)


def body(text):
    return json.loads(text.split(LINKS)[0])


def propose(house, repo):  # noqa: F811
    return import_document(copy.deepcopy(DOCUMENT), house, repo, ProposalSource.MCP)


async def pages(client, proposal_id):
    """Every page of get_proposal_document, following each truncated note's offset."""
    found, offset = [], 0
    while True:
        result, text = await call(
            client, "get_proposal_document", {"proposal_id": proposal_id, "offset": offset}
        )
        assert result["isError"] is False, text
        assert len(text.split(LINKS)[0]) <= interchange_tools.MAX_PROPOSAL_CHARS
        page = body(text)
        found.append(page)
        if "truncated" not in page:
            return found
        offset = int(page["truncated"].rsplit("pass offset ", 1)[1].split()[0])


# ------------------------------------------------------- submit_proposal_document


async def test_a_submitted_document_becomes_the_proposal_the_import_makes(
    importer, house, repo, mappings  # noqa: F811
):
    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        result, text = await call(
            client, "submit_proposal_document", {"document": copy.deepcopy(DOCUMENT)}
        )

    assert result["isError"] is False, text
    stored = body(text)
    assert stored["stored"] is True and stored["counts"]["pending"] == len(DOCUMENT["operations"])
    assert stored["id"] in text.split(LINKS)[1]  # the review page link
    submitted = house.get(stored["id"])
    imported = propose(house, repo)

    assert submitted.source is ProposalSource.MCP
    for name in ("taxonomy_id", "title", "rationale", "source_revision"):
        assert getattr(submitted, name) == getattr(imported, name), name
    assert [(o.seq, o.op, o.kind) for o in submitted.operations] == [
        (o.seq, o.op, o.kind) for o in imported.operations
    ]


async def test_an_invalid_document_stores_nothing_and_lists_every_problem(
    importer, house, repo, mappings  # noqa: F811
):
    loaded = house.count_proposals()
    unresolved = copy.deepcopy(DOCUMENT)
    unresolved["operations"][4]["target"] = "house_nothing"
    unresolved["operations"][3]["fields"]["range"] = "house_cellar"
    too_long = copy.deepcopy(DOCUMENT)
    too_long["title"] = "x" * 501
    wrong_format = {**copy.deepcopy(DOCUMENT), "format": "dr-reflection-plan/1"}

    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        found = {}
        for label, document in (
            ("unresolved", unresolved),
            ("too_long", too_long),
            ("wrong_format", wrong_format),
        ):
            result, text = await call(client, "submit_proposal_document", {"document": document})
            assert result["isError"] is False  # an answer to act on, as propose_changes gives
            found[label] = body(text)

    assert house.count_proposals() == loaded
    assert all(f["stored"] is False and f["id"] is None for f in found.values())
    assert len(found["unresolved"]["problems"]) == 2
    assert found["too_long"]["problems"] == [
        {"code": "too_long", "message": "title is 501 characters; at most 500"}
    ]
    assert "dr-reflection-plan/1" in found["wrong_format"]["problems"][0]
    assert "submit_proposal_document again" in found["unresolved"]["next"]


async def test_a_dry_run_stores_nothing(importer, house, repo, mappings):  # noqa: F811
    loaded = house.count_proposals()
    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        result, text = await call(
            client,
            "submit_proposal_document",
            {"document": copy.deepcopy(DOCUMENT), "dry_run": True},
        )

    assert result["isError"] is False, text
    checked = body(text)
    assert checked["stored"] is False and checked["dry_run"] is True
    assert [o["seq"] for o in checked["operations"]] == [o["seq"] for o in DOCUMENT["operations"]]
    assert "submit_proposal_document again without dry_run" in checked["next"]
    assert house.count_proposals() == loaded


async def test_a_document_names_a_taxonomy_that_exists(
    importer, house, repo, mappings
):  # noqa: F811
    loaded = house.count_proposals()
    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        for arguments, message in (
            ({"document": {**copy.deepcopy(DOCUMENT), "taxonomy": "missing"}}, "No taxonomy found"),
            ({"document": [copy.deepcopy(DOCUMENT)]}, "not of type"),
        ):
            result, text = await call(client, "submit_proposal_document", arguments)
            assert result["isError"] is True
            assert message in text
    assert house.count_proposals() == loaded


def test_only_a_mirrored_taxonomys_client_submits_documents_to_it(
    importer, house, repo, mappings  # noqa: F811
):
    loaded = house.count_proposals()
    importer._ontology.set_taxonomy_mirrored(repo.get_by_identifier("house").id, True)
    chat = next(
        t
        for t in tools(house, repo, mappings, ProposalSource.CHAT)
        if t.name == "submit_proposal_document"
    )

    outcome = chat.run({"document": copy.deepcopy(DOCUMENT)})

    assert outcome.is_error is True
    assert "mirrors an external source" in outcome.content
    assert house.count_proposals() == loaded


# ------------------------------------------------------- get_proposal_document


async def test_an_applied_document_comes_back_as_the_rests_output(
    importer, house, repo, mappings  # noqa: F811
):
    proposal = propose(house, repo)
    house.apply(proposal.id, [o.id for o in proposal.operations])
    app = FastAPI()
    app.include_router(proposals_router)
    app.state.proposal_service = house
    app.state.ontology_repo = repo
    app.state.mapping_repo = mappings
    rest = TestClient(app).get(f"/api/proposals/{proposal.id}/document")
    assert rest.status_code == 200, rest.text
    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        _, document_text = await call(client, "get_proposal_document", {"proposal_id": proposal.id})

    assert body(document_text) == rest.json()
    assert proposal.id in document_text.split(LINKS)[1]


async def test_a_document_pages_too(importer, house, repo, mappings, monkeypatch):  # noqa: F811
    proposal = propose(house, repo)
    monkeypatch.setattr(interchange_tools, "MAX_PROPOSAL_CHARS", 1200)

    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        found = await pages(client, proposal.id)

    assert len(found) > 1
    joined = [entry for page in found for entry in page["operations"]]
    assert [o["seq"] for o in joined] == [o["seq"] for o in DOCUMENT["operations"]]
    assert {o["decision"]["status"] for o in joined} == {"pending"}


async def test_an_unknown_proposal_is_an_error(importer, house, repo, mappings):  # noqa: F811
    async with mcp_client(
        workspace(importer, repo), write_tools=tools(house, repo, mappings)
    ) as client:
        result, text = await call(client, "get_proposal_document", {"proposal_id": "nope"})
    assert result["isError"] is True and "No proposal found" in text
