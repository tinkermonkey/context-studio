"""
Integration tests (#1782): advocates look the taxonomy up before they answer.

The lookups are search_entities, get_entity, list_relationships and
get_neighbors limited to the proposal's taxonomy: a call about an entity
outside it is refused and what a result lists from outside it is left out.
Each advocate gets a budget of tool rounds, and every lookup it made is
recorded on its opinions. The last test replays a recorded chat cassette in
which the advocate makes a lookup.
"""

import asyncio
import json

import pytest

from adapters.chat.taxonomy_tools import build_taxonomy_lookup_tools
from adapters.factories.orchestrator_factory import (
    build_orchestrator_services,
    create_orchestrator,
)
from adapters.graph.networkx_engine import NetworkXGraphEngine
from adapters.graph.rdflib_engine import RDFLibQueryEngine
from adapters.llm.provider_router import LLMProviderRouter
from config import get_settings
from domain.chat.value_objects import (
    ModelTurnEnded,
    StopReason,
    TextBlock,
    ToolUseBlock,
)
from domain.graph.services import GraphAnalysisService
from domain.pipelines.advocate_review import AdvocateReviewOrchestrator
from domain.pipelines.entities import PipelineType
from domain.pipelines.orchestration.base import PipelineState
from tests.integration.pipelines._harness.chat_cassettes import (
    CassetteChatModel,
    RecordingChatModel,
)
from tests.integration.pipelines.test_advocate_review import (
    ONTOLOGIST,
    ONTOLOGIST_ANSWER,
    World,
    PersonaLLM,
)


class LookupWorld(World):
    """The advocate review world, with a second taxonomy and its lookup tools."""

    def __init__(self, tmp_path):
        super().__init__(tmp_path)
        # A class like the proposed Group, in another scheme: not in the briefing
        organization = self.ontology.create_scheme(
            taxonomy_id=self.taxonomy.id,
            title="Organization",
            identifier="organization",
            description="How the people of an organization are grouped.",
        )
        self.team = self.ontology.create_class(
            organization.id,
            "Team",
            identifier="team",
            description="A set of people who work together and are granted roles as one.",
        )
        other = self.ontology.create_taxonomy(
            title="Shipping", identifier="shipping", description="Parcels and their routes."
        )
        other_scheme = self.ontology.create_scheme(
            taxonomy_id=other.id, title="Logistics", identifier="logistics", description="x"
        )
        self.parcel_group = self.ontology.create_class(
            other_scheme.id, "Parcel group", identifier="parcel_group", description="Parcels."
        )
        graph = GraphAnalysisService(
            repository=self.repo,
            graph_engine=NetworkXGraphEngine(),
            query_engine=RDFLibQueryEngine(),
        )
        self.lookup_tools = build_taxonomy_lookup_tools(self.ontology, graph)

    def tools(self):
        return {t.spec.name: t for t in self.lookup_tools(self.taxonomy.id)}


@pytest.fixture()
def world(tmp_path):
    w = LookupWorld(tmp_path)
    yield w
    w.engine.dispose()


def call(tool, **args):
    outcome = asyncio.run(tool.execute(args))
    return outcome, json.loads(outcome.content)


# ---------------------------------------------------------------- the tools


def test_the_lookups_are_the_four_read_tools(world):
    assert set(world.tools()) == {
        "search_entities",
        "get_entity",
        "list_relationships",
        "get_neighbors",
    }


def test_search_finds_only_the_taxonomys_entities(world):
    outcome, payload = call(world.tools()["search_entities"], query="group")

    titles = {r["title"] for r in payload["results"]}
    assert "Parcel group" not in titles
    assert payload["outside_taxonomy_left_out"] == 1
    assert all(e.id != world.parcel_group.id for e in outcome.entities)

    _, payload = call(world.tools()["search_entities"], query="team")
    assert [r["id"] for r in payload["results"]] == [world.team.id]


def test_an_entity_outside_the_taxonomy_is_refused(world):
    outcome, payload = call(world.tools()["get_entity"], id=world.parcel_group.id)
    assert outcome.is_error
    assert "not an entity of the taxonomy under review" in payload["error"]

    outcome, payload = call(world.tools()["get_entity"], id=world.actor.id)
    assert not outcome.is_error
    assert payload["title"] == "Actor"
    # Read before the proposal is applied: the proposed description isn't there
    assert payload["description"] == "Someone or something that acts."


def test_relationships_and_neighbours_of_a_class(world):
    _, payload = call(world.tools()["list_relationships"], entity_id=world.actor.id)
    assert payload["entity"]["id"] == world.actor.id

    outcome, payload = call(world.tools()["get_neighbors"], id=world.actor.id)
    assert not outcome.is_error
    assert all(n["id"] != world.parcel_group.id for n in payload["neighbors"])


# ------------------------------------------------------------ the pipeline


class LookingModel:
    """A chat model that searches once, then answers with the given JSON."""

    def __init__(self, answer, supported=True):
        self.answer = answer
        self.supported = supported
        self.requests = []

    def supports_model(self, model):
        return self.supported

    def list_models(self):
        return []

    async def stream_chat(self, *, system, messages, tools, model, max_tokens=16000):
        self.requests.append({"system": system, "tools": [t.name for t in tools]})
        if len(self.requests) % 2:
            blocks = (ToolUseBlock(id="c1", name="search_entities", input={"query": "team"}),)
            stop = StopReason.TOOL_USE
        else:
            blocks = (TextBlock(json.dumps(self.answer)),)
            stop = StopReason.END_TURN
        yield ModelTurnEnded(stop_reason=stop, tokens_in=100, tokens_out=20, blocks=blocks)


def run(world, chat_model, input_data, config=None, llm=None):
    state = PipelineState(
        run_id="run-1",
        pipeline_type=PipelineType.ADVOCATE_REVIEW,
        input_data={"model": "claude-sonnet-5-5", "proposal_id": world.proposal.id, **input_data},
    )
    orchestrator = world.orchestrator(
        llm or PersonaLLM({ONTOLOGIST[0]: ONTOLOGIST_ANSWER}),
        chat_model=chat_model,
        lookup_tools=world.lookup_tools,
        config=config,
        sleep=lambda s: None,
    )
    return asyncio.run(orchestrator.execute(state))


def test_each_lookup_is_recorded_on_the_advocates_opinions(world):
    model = LookingModel(ONTOLOGIST_ANSWER)

    state = run(world, model, {"advocate_ids": [world.ontologist.id]})

    report = state.result["advocates"][0]
    assert (report["status"], report["tool_calls"], state.result["tool_calls"]) == (
        "answered",
        1,
        1,
    )
    assert state.llm_metadata["advocates"][0]["tool_calls"] == 1
    assert model.requests[0]["tools"] == [
        "search_entities",
        "get_entity",
        "list_relationships",
        "get_neighbors",
    ]
    opinions = [a.opinion for a in world.opinions.opinions(world.proposal.id)]
    assert opinions
    for opinion in opinions:
        [lookup] = opinion.tool_calls
        assert (lookup.name, dict(lookup.input), lookup.is_error) == (
            "search_entities",
            {"query": "team"},
            False,
        )
        assert lookup.summary.startswith("Found 1")


def test_no_lookups_without_rounds_or_a_chat_provider_for_the_model(world):
    model = LookingModel(ONTOLOGIST_ANSWER)
    state = run(world, model, {"advocate_ids": [world.ontologist.id]}, {"lookup_rounds": 0})
    assert model.requests == []
    assert state.result["tool_calls"] == 0

    unserved = LookingModel(ONTOLOGIST_ANSWER, supported=False)
    state = run(world, unserved, {"advocate_ids": [world.ontologist.id]})
    assert unserved.requests == []
    report = state.result["advocates"][0]
    assert report["status"] == "answered"
    assert report["warnings"][0] == (
        "Asked without lookups: no chat provider serves claude-sonnet-5-5"
    )


# --------------------------------------------------------------- cassette


@pytest.fixture()
def chat_model(request):
    path = request.path.parent / "_cassettes" / "advocate_lookup.json"
    if request.config.getoption("--refresh-cassettes"):
        llm = get_settings().llm
        if not llm.anthropic_api_key and not llm.openrouter_api_key:
            pytest.skip("Recording needs an Anthropic or OpenRouter API key")
        model = RecordingChatModel(
            LLMProviderRouter(
                openai_api_key=llm.openai_api_key,
                anthropic_api_key=llm.anthropic_api_key,
                openrouter_api_key=llm.openrouter_api_key,
            ),
            path,
        )
        yield model
        model.flush()
        return
    if not path.exists():
        pytest.skip(f"No chat cassette at {path}; record it with --refresh-cassettes")
    model = CassetteChatModel(path)
    yield model
    assert model.unused == 0, "the run asked the model less than recorded; record again"


def test_an_advocate_looks_up_a_class_the_briefing_leaves_out(world, chat_model):
    """
    The ontologist, asked about adding Group, looks the taxonomy up for a class
    like it (Team, in another scheme), as the default configuration's model
    did when the cassette was recorded (--refresh-cassettes).
    """
    state = run(world, chat_model, {"advocate_ids": [world.ontologist.id], "seqs": [2]})

    report = state.result["advocates"][0]
    assert report["status"] == "answered", report["failure_reason"]
    assert 1 <= report["tool_calls"] <= 4
    [opinion] = [
        a.opinion for a in world.opinions.opinions(world.proposal.id) if a.opinion.seq == 2
    ]
    assert opinion.tool_calls and len(opinion.tool_calls) == report["tool_calls"]
    assert any(c.name in world.tools() and not c.is_error for c in opinion.tool_calls)
    assert opinion.rationale


def test_an_entity_may_be_named_by_its_identifier(world):
    outcome, payload = call(world.tools()["get_entity"], id="actor")
    assert not outcome.is_error and payload["id"] == world.actor.id

    _, payload = call(world.tools()["list_relationships"], entity_id="actor_holds_role")
    assert "error" not in payload

    outcome, payload = call(world.tools()["get_entity"], id="parcel_group")
    assert outcome.is_error
    assert "has the id or identifier 'parcel_group'" in payload["error"]


def test_the_app_wires_the_chat_model_and_the_lookups_into_a_run(world):
    app_state = world.app_state()
    app_state.chat_model = LookingModel(ONTOLOGIST_ANSWER)
    app_state.advocate_lookup_tools = world.lookup_tools
    services = build_orchestrator_services(app_state, {}, "run-1", None)

    orchestrator = create_orchestrator(AdvocateReviewOrchestrator, PersonaLLM({}), services)

    assert orchestrator._chat_model is app_state.chat_model
    assert orchestrator._lookups(world.taxonomy.id)


def test_a_search_cut_to_its_limit_says_so(world):
    outcome, payload = call(world.tools()["search_entities"], query="a", limit=1)
    assert len(payload["results"]) == 1
    assert outcome.summary.endswith("first 1 shown")


def test_concurrent_lookups_all_see_the_whole_taxonomy(world):
    async def lookups():
        tools = world.tools()
        return await asyncio.gather(
            *(tools["get_entity"].execute({"id": world.team.id}) for _ in range(8))
        )

    assert not any(o.is_error for o in asyncio.run(lookups()))
