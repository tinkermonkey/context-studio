"""
Tool tests (#2068): propose_changes takes a merge of individuals through the
real ProposalService, validates it, and describes it; get_proposal reads it back.
"""

import json

import pytest

from adapters.chat.proposal_tools import build_proposal_tools
from domain.ontology.services import OntologyService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import ProposalSource
from domain.versioning.revert_service import RevertResult
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_ontology_repository import FakeOntologyRepository
from tests.fakes.fake_proposal_repository import FakeChangeProposalRepository


class StubRevertService:
    def revert_with_summary(self, run_id, on_reverted=None):
        return RevertResult(run_id=run_id, events_reverted=0)


@pytest.fixture()
def ontology():
    return OntologyService(FakeOntologyRepository(), FakeEmbeddingService(), FakeEventPublisher())


@pytest.fixture()
def service(ontology):
    return ProposalService(
        FakeChangeProposalRepository(), ontology, ontology._repository, StubRevertService()
    )


@pytest.fixture()
def tools(service):
    return {t.spec.name: t for t in build_proposal_tools(service, ProposalSource.MCP)}


@pytest.fixture()
def fediverse(ontology):
    taxonomy = ontology.create_taxonomy(title="Fediverse")
    scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Things")
    thing = ontology.create_class(scheme.id, "Thing")
    survivor = ontology.create_individual(thing.id, "Mastodon")
    twin = ontology.create_individual(thing.id, "Mastodon server")
    return {"taxonomy": taxonomy.id, "survivor": survivor.id, "twin": twin.id}


def merge_operation(fediverse, **changes):
    return {
        "seq": 1,
        "op": "merge",
        "kind": "individual",
        "target_id": fediverse["survivor"],
        "fields": {"merged_ids": [fediverse["twin"]]},
        "rationale": "The same server under two names",
        **changes,
    }


async def propose(tools, fediverse, *operations, **arguments):
    outcome = await tools["propose_changes"].execute(
        {
            "taxonomy_id": fediverse["taxonomy"],
            "title": "Merge",
            "operations": list(operations),
            **arguments,
        }
    )
    return json.loads(outcome.content)


def test_the_tool_says_how_to_propose_a_merge_and_offers_the_op(tools):
    spec = tools["propose_changes"].spec

    assert "op merge" in spec.description
    assert "merged_ids" in spec.description
    operation = spec.input_schema["properties"]["operations"]["items"]
    assert "merge" in operation["properties"]["op"]["enum"]


async def test_a_merge_is_stored_pending_and_breaking(tools, fediverse, service):
    result = await propose(tools, fediverse, merge_operation(fediverse))

    assert result["stored"] is True
    assert result["operations"] == [{"seq": 1, "status": "pending", "scope": "breaking"}]
    stored = service.get(result["id"])
    assert (stored.operations[0].op.value, stored.operations[0].kind.value) == (
        "merge",
        "individual",
    )
    assert stored.operations[0].fields == {"merged_ids": [fediverse["twin"]]}


async def test_a_dry_run_checks_a_merge_and_stores_nothing(tools, fediverse, service):
    result = await propose(tools, fediverse, merge_operation(fediverse), dry_run=True)

    assert result["stored"] is False
    [operation] = result["operations"]
    assert (operation["op"], operation["kind"], operation["scope"]) == (
        "merge",
        "individual",
        "breaking",
    )
    assert operation["auto_apply"] is False
    assert service.list_proposals() == []


async def test_a_merge_into_itself_is_refused_naming_the_seq(tools, fediverse):
    result = await propose(
        tools, fediverse, merge_operation(fediverse, fields={"merged_ids": [fediverse["survivor"]]})
    )

    assert result["stored"] is False
    [problem] = result["operations"]
    assert (problem["seq"], problem["status"]) == (1, "invalid")
    assert "not the target" in problem["message"]


async def test_get_proposal_reads_a_merge_back(tools, fediverse):
    proposed = await propose(tools, fediverse, merge_operation(fediverse))

    outcome = await tools["get_proposal"].execute({"proposal_id": proposed["id"]})

    [operation] = json.loads(outcome.content)["operations"]
    assert (operation["op"], operation["target_id"]) == ("merge", fediverse["survivor"])


async def test_get_proposal_resolves_the_start_of_an_id(tools, fediverse):
    """#2003: the 8-character short id the UI shows finds the proposal."""
    proposed = await propose(tools, fediverse, merge_operation(fediverse))

    outcome = await tools["get_proposal"].execute({"proposal_id": proposed["id"][:8]})

    assert json.loads(outcome.content)["id"] == proposed["id"]


async def test_get_proposal_with_an_unknown_start_says_to_pass_the_full_id(tools):
    outcome = await tools["get_proposal"].execute({"proposal_id": "ffffffff"})

    assert outcome.is_error is True
    assert "pass the full id" in outcome.content
