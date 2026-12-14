"""
Integration tests (#1781): the advocate tools over real SQLite. list_advocates
gives the advocates or a taxonomy's panel; ask_advocates checks what it asks
and starts an advocate review run (on a mirrored taxonomy too); get_opinions
groups a proposal's opinions by operation with stale ones marked; get_proposal
gives a one-line panel summary per operation; get_run reports how an advocate
review went. Also over MCP: a client asks the advocates and reads their
opinions.
"""

import json
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import pytest
from sqlalchemy.orm import sessionmaker
from starlette.applications import Starlette
from starlette.routing import Route

from adapters.chat.advocate_tools import (
    AskAdvocatesTool,
    PanelSummary,
    build_advocate_read_tools,
    panel_line,
)
from adapters.chat.proposal_tools import build_proposal_tools
from adapters.chat.run_tools import GetRunTool, run_payload
from adapters.events.in_process import InProcessEventPublisher
from adapters.mcp.links import EntityLinks
from adapters.mcp.server import (
    INSTRUCTIONS,
    McpEndpoint,
    build_mcp_server,
    build_session_manager,
    loopback_security,
)
from adapters.persistence.sqlite.advocate_repo import (
    SQLiteAdvocateOpinionRepository,
    SQLiteAdvocateRepository,
)
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.advocacy.opinions import AdvocateOpinion, AssessedOpinion, OpinionService
from domain.advocacy.opinions import StaleReason, Stance
from domain.advocacy.services import AdvocateService
from domain.chat.services import SYSTEM_PROMPT
from domain.interchange.bundle import BundleExporter
from domain.ontology.services import OntologyService
from domain.pipelines.entities import AdvocateReviewRun, PipelineRunStatus, PipelineType
from domain.pipelines.requested_via import RequestedVia
from domain.versioning.claims import Claim, ClaimVerdict, NoteSource, Validity
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder

TOKEN = "test-mcp-token"
HEADERS = {
    "accept": "application/json, text/event-stream",
    "content-type": "application/json",
    "authorization": f"Bearer {TOKEN}",
}


class FakeExecutor:
    """Stores what it was asked to run and answers with a pending run."""

    def __init__(self):
        self.submitted = []
        self.runs = {}

    def submit(
        self, pipeline_type, implementation_id, configuration_ref, input_data, specific_data
    ):
        self.submitted.append((pipeline_type, implementation_id, configuration_ref, input_data))
        run = AdvocateReviewRun(
            batch_run_id="batch-1",
            implementation_id="default",
            input_summary=specific_data["input_summary"],
        )
        self.runs[run.id] = run
        return run

    def get(self, run_id):
        return self.runs.get(run_id)


class World:
    """A taxonomy with two classes, a proposal on them, two advocates on its panel."""

    def __init__(self, session_factory):
        shared = SharedSessionFactory(session_factory)
        repo = SQLiteOntologyRepository(session_factory=shared)
        changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, changes)
        self.repo = repo
        self.ontology = OntologyService(repo, FakeEmbeddingService(), publisher)
        scope = SqliteTransactionScope(shared)
        proposal_repo = SQLiteChangeProposalRepository(shared)
        self.proposals = ProposalService(
            proposal_repo,
            self.ontology,
            repo,
            RevertService(change_repo=changes, ontology_repo=repo, transaction_scope=scope),
            transaction_scope=scope,
        )
        self.claims = SQLiteClaimRepository(shared)
        advocate_repo = SQLiteAdvocateRepository(shared)
        self.advocates = AdvocateService(advocate_repo, repo, scope)
        self.opinions = OpinionService(
            SQLiteAdvocateOpinionRepository(shared), advocate_repo, proposal_repo
        )
        self.taxonomy = self.ontology.create_taxonomy(title="DR spec", identifier="dr_spec")
        scheme = self.ontology.create_scheme(
            taxonomy_id=self.taxonomy.id, title="Security", identifier="security"
        )
        self.actor = self.ontology.create_class(scheme.id, "Actor", identifier="actor")
        self.role = self.ontology.create_class(scheme.id, "Role", identifier="role")
        self.ontologist = self.advocates.create(
            "Senior Ontologist", "the maintainers", "Cares about class boundaries."
        )
        self.architect = self.advocates.create(
            "Senior Architect", "the architects", "Cares about what models can say."
        )
        self.newcomer = self.advocates.create(
            "Newcomer", "people new to the taxonomy", "Cares about plain words."
        )
        self.advocates.set_panel(self.taxonomy.id, [self.ontologist.id, self.architect.id])
        self.proposal = self.proposals.propose(
            self.taxonomy.id,
            "Describe the security classes",
            [
                self.describe(1, self.actor, "Someone who acts."),
                self.describe(2, self.role, "A part."),
            ],
            ProposalSource.MCP,
        )
        self.executor = FakeExecutor()

    def describe(self, seq, entity, text):
        return OperationDraft(
            seq, T.UPDATE, K.CLASS, target_id=entity.id, fields={"description": text}
        )

    def give(self, advocate, stance, seq=None):
        return self.opinions.record(
            self.proposal.id, advocate.id, "run-1", stance, "Because.", seq=seq
        )

    def judge(self, opinion, validity):
        """A claim split from the advocate's opinion, which a person judges."""
        advocate = self.advocates.get(opinion.advocate_id)
        claim = Claim(
            taxonomy_id=self.taxonomy.id,
            key=f"opinion:{opinion.id}#1",
            text="A concern.",
            note_ref=f"opinion:{opinion.id}",
            note_source=NoteSource.AGENT,
            note_agent=f"{advocate.name} v{opinion.advocate_version}",
        )
        self.claims.upsert([claim])
        self.claims.set_verdict(claim.id, ClaimVerdict(validity=validity, adjudicated_by="user"))

    def tools(self, requested_via=RequestedVia.MCP):
        tools = [
            *build_advocate_read_tools(self.advocates, self.opinions, self.proposals),
            *build_proposal_tools(self.proposals, ProposalSource.MCP, PanelSummary(self.opinions)),
            AskAdvocatesTool(self.executor, self.proposals, self.advocates, requested_via),
            GetRunTool(self.executor),
        ]
        return {t.spec.name: t for t in tools}


@pytest.fixture()
def world():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield World(sessionmaker(bind=engine))
        engine.dispose()


async def call(world, name, ok=True, **args):
    outcome = await world.tools()[name].execute(args)
    assert outcome.is_error is not ok, outcome.content
    return json.loads(outcome.content), outcome


# ------------------------------------------------------------ list_advocates


async def test_list_advocates_gives_every_advocate_in_service(world):
    world.advocates.retire(world.newcomer.id)
    payload, outcome = await call(world, "list_advocates")
    assert [a["name"] for a in payload["advocates"]] == ["Senior Architect", "Senior Ontologist"]
    assert payload["advocates"][0]["version"] == 1
    assert payload["advocates"][0]["perspective"] == "Cares about what models can say."
    assert outcome.summary == "2 advocates"

    payload, _ = await call(world, "list_advocates", include_retired=True)
    assert payload["total"] == 3
    retired = next(a for a in payload["advocates"] if a["name"] == "Newcomer")
    assert "retired_at" in retired


async def test_list_advocates_shows_a_stated_bar_only_when_set(world):
    world.advocates.update(world.newcomer.id, stated_bar="Oppose an undefined term.")
    payload, _ = await call(world, "list_advocates")
    by_name = {a["name"]: a for a in payload["advocates"]}
    assert by_name["Newcomer"]["stated_bar"] == "Oppose an undefined term."
    assert "stated_bar" not in by_name["Senior Ontologist"]


async def test_list_advocates_gives_each_advocates_hit_rate_per_persona_version(world):
    payload, _ = await call(world, "list_advocates")
    nothing = {a["name"]: a for a in payload["advocates"]}["Senior Ontologist"]
    assert nothing["hit_rate"] == {
        "judged": 0,
        "real_defect": 0,
        "works_as_designed": 0,
        "judgment_call": 0,
        "out_of_scope": 0,
        "rate": None,
    }
    assert "version_hit_rates" not in nothing

    world.judge(world.give(world.ontologist, Stance.OPPOSE, seq=1), Validity.REAL_DEFECT)
    world.judge(world.give(world.ontologist, Stance.CONCERN, seq=2), Validity.WORKS_AS_DESIGNED)
    world.advocates.update(world.ontologist.id, perspective="Cares about definitions.")
    world.judge(world.give(world.ontologist, Stance.OPPOSE, seq=1), Validity.REAL_DEFECT)

    payload, _ = await call(world, "list_advocates")
    ontologist = {a["name"]: a for a in payload["advocates"]}["Senior Ontologist"]
    assert ontologist["hit_rate"]["judged"] == 3
    assert ontologist["hit_rate"]["real_defect"] == 2
    assert ontologist["hit_rate"]["rate"] == pytest.approx(2 / 3)
    first, second = ontologist["version_hit_rates"]
    assert (first["version"], first["judged"], first["rate"]) == (1, 2, 0.5)
    assert (second["version"], second["judged"], second["rate"]) == (2, 1, 1.0)
    assert second["works_as_designed"] == 0


async def test_list_advocates_gives_a_taxonomys_panel(world):
    payload, _ = await call(world, "list_advocates", taxonomy_id=world.taxonomy.id)
    assert payload["taxonomy_id"] == world.taxonomy.id
    assert {a["id"] for a in payload["advocates"]} == {world.ontologist.id, world.architect.id}


async def test_list_advocates_of_an_unknown_taxonomy_is_an_error(world):
    payload, _ = await call(world, "list_advocates", ok=False, taxonomy_id="nope")
    assert "No taxonomy" in payload["error"]


# ------------------------------------------------------------- ask_advocates


async def test_ask_advocates_starts_a_run_on_the_panel_about_the_pending_operations(world):
    payload, outcome = await call(world, "ask_advocates", proposal_id=world.proposal.id)
    [(ptype, implementation, configuration, input_data)] = world.executor.submitted
    assert ptype is PipelineType.ADVOCATE_REVIEW
    assert (implementation, configuration) == (None, None)
    assert input_data == {
        "proposal_id": world.proposal.id,
        "taxonomy_id": world.taxonomy.id,
        "requested_via": "mcp",
    }
    assert payload["status"] == "pending"
    assert payload["proposal_id"] == world.proposal.id
    assert payload["seqs"] == [1, 2]
    assert {a["name"] for a in payload["advocates"]} == {"Senior Ontologist", "Senior Architect"}
    assert outcome.summary == "Asked 2 advocates about Describe the security classes"


async def test_ask_advocates_passes_the_advocates_and_seqs_named(world):
    payload, _ = await call(
        world,
        "ask_advocates",
        proposal_id=world.proposal.id,
        advocate_ids=[world.newcomer.id],
        seqs=[2],
    )
    input_data = world.executor.submitted[0][3]
    assert input_data["advocate_ids"] == [world.newcomer.id]
    assert input_data["seqs"] == [2]
    assert payload["advocates"] == [{"id": world.newcomer.id, "name": "Newcomer"}]


async def test_ask_advocates_can_end_the_run_with_claims(world):
    await call(world, "ask_advocates", proposal_id=world.proposal.id, claims="split")
    assert world.executor.submitted[0][3]["claims"] == "split"
    payload, _ = await call(
        world, "ask_advocates", ok=False, proposal_id=world.proposal.id, claims="all"
    )
    assert "'claims' must be split or triage" in payload["error"]


async def test_ask_advocates_is_allowed_on_a_mirrored_taxonomy_from_the_chat(world):
    world.ontology.set_taxonomy_mirrored(world.taxonomy.id, True)
    tool = world.tools(RequestedVia.CHAT)["ask_advocates"]
    outcome = await tool.execute({"proposal_id": world.proposal.id})
    assert not outcome.is_error, outcome.content
    assert world.executor.submitted[0][3]["requested_via"] == "chat"


@pytest.mark.parametrize(
    "args, error",
    [
        ({"seqs": [9]}, "has no operation 9"),
        ({"advocate_ids": ["nope"]}, "Advocate nope not found"),
    ],
)
async def test_ask_advocates_tells_a_mistake_before_starting_a_run(world, args, error):
    payload, _ = await call(world, "ask_advocates", ok=False, proposal_id=world.proposal.id, **args)
    assert error in payload["error"]
    assert world.executor.submitted == []


async def test_ask_advocates_with_an_empty_panel_says_to_seat_some(world):
    world.advocates.set_panel(world.taxonomy.id, [])
    payload, _ = await call(world, "ask_advocates", ok=False, proposal_id=world.proposal.id)
    assert "panel has no advocates" in payload["error"]


async def test_ask_advocates_refuses_a_retired_advocate(world):
    world.advocates.retire(world.newcomer.id)
    payload, _ = await call(
        world,
        "ask_advocates",
        ok=False,
        proposal_id=world.proposal.id,
        advocate_ids=[world.newcomer.id],
    )
    assert "retired" in payload["error"]


async def test_ask_advocates_about_an_unknown_proposal_is_an_error(world):
    payload, _ = await call(world, "ask_advocates", ok=False, proposal_id="nope")
    assert "No proposal" in payload["error"]


async def test_ask_advocates_checks_its_arguments(world):
    payload, _ = await call(
        world, "ask_advocates", ok=False, proposal_id=world.proposal.id, seqs=[]
    )
    assert "Invalid arguments" in payload["error"]


# -------------------------------------------------------------- get_opinions


async def test_get_opinions_groups_them_by_operation_with_stale_ones_marked(world):
    world.give(world.ontologist, "support", seq=1)
    world.give(world.architect, "concern", seq=1)
    world.give(world.ontologist, "support", seq=2)
    world.give(world.architect, "support")  # on the whole proposal
    world.proposals.amend(
        world.proposal.id, replace=[world.describe(2, world.role, "A part someone plays.")]
    )

    payload, outcome = await call(world, "get_opinions", proposal_id=world.proposal.id)
    assert [o["seq"] for o in payload["operations"]] == [None, 1, 2]
    whole, first, second = payload["operations"]
    assert first["panel"] == "1 support, 1 concern"
    assert [o["advocate"] for o in first["opinions"]] == ["Senior Ontologist", "Senior Architect"]
    assert first["opinions"][0]["stale"] is False
    assert "stale_reasons" not in first["opinions"][0]
    assert second["opinions"][0]["stale_reasons"] == [StaleReason.OPERATION_AMENDED.value]
    assert second["panel"] == "1 support (1 stale)"
    # Amending an operation changes the whole proposal too
    assert whole["opinions"][0]["stale_reasons"] == [StaleReason.PROPOSAL_CHANGED.value]
    assert (payload["total"], payload["stale"]) == (4, 2)
    assert outcome.summary == "4 opinions on Describe the security classes (2 stale)"


async def test_get_opinions_of_one_operation(world):
    world.give(world.ontologist, "oppose", seq=1)
    world.give(world.ontologist, "support", seq=2)
    payload, _ = await call(world, "get_opinions", proposal_id=world.proposal.id, seq=2)
    assert [o["seq"] for o in payload["operations"]] == [2]
    assert payload["operations"][0]["opinions"][0]["stance"] == "support"


async def test_get_opinions_names_the_unknown(world):
    payload, _ = await call(world, "get_opinions", ok=False, proposal_id="nope")
    assert "No proposal" in payload["error"]
    payload, _ = await call(world, "get_opinions", ok=False, proposal_id=world.proposal.id, seq=7)
    assert "has no operation 7" in payload["error"]


# ------------------------------------------------- get_proposal and panel_line


async def test_get_proposal_gives_a_panel_line_per_operation(world):
    world.give(world.ontologist, "support", seq=1)
    world.give(world.architect, "oppose", seq=1)
    world.give(world.architect, "concern")
    payload, _ = await call(world, "get_proposal", proposal_id=world.proposal.id)
    by_seq = {o["seq"]: o for o in payload["operations"]}
    assert by_seq[1]["panel"] == "1 support, 1 oppose"
    assert "panel" not in by_seq[2]
    assert payload["panel"] == "1 concern"


async def test_get_proposal_without_opinions_has_no_panel(world):
    payload, _ = await call(world, "get_proposal", proposal_id=world.proposal.id)
    assert "panel" not in payload
    assert all("panel" not in o for o in payload["operations"])


def test_panel_line_counts_each_advocates_latest_opinion():
    def opinion(advocate, stance):
        return AssessedOpinion(
            AdvocateOpinion(
                proposal_id="p",
                advocate_id=advocate,
                advocate_version=1,
                advocate_digest="d",
                run_id="r",
                stance=stance,
                rationale="Because.",
                operation_state="as-proposed",
            )
        )

    assert panel_line([]) is None
    # a asked twice: its later opinion counts
    assert panel_line(
        [opinion("a", "oppose"), opinion("b", "no_view"), opinion("a", "support")]
    ) == ("1 support, 1 no view")


# ------------------------------------------------------------------- get_run


def test_get_run_of_an_advocate_review_says_how_each_advocate_fared():
    run = AdvocateReviewRun(
        batch_run_id="b",
        status=PipelineRunStatus.COMPLETED,
        input_summary={"proposal_id": "p1"},
        output_summary={
            "opinions": 3,
            "advocates": [
                {
                    "advocate_id": "a1",
                    "name": "Senior Ontologist",
                    "status": "answered",
                    "opinions": 3,
                    "stances": {"support": 3},
                    "failure_reason": None,
                    "tokens_in": 10,
                },
            ],
        },
    )
    payload = run_payload(run)
    assert payload["proposal_id"] == "p1"
    assert payload["opinions"] == 3
    assert payload["advocates"] == [
        {
            "advocate_id": "a1",
            "name": "Senior Ontologist",
            "status": "answered",
            "opinions": 3,
            "stances": {"support": 3},
            "failure_reason": None,
        }
    ]


# ------------------------------------------------------------- prompts and MCP


def test_the_chat_and_mcp_say_opinions_are_advice():
    for text in (" ".join(SYSTEM_PROMPT.split()), INSTRUCTIONS):
        assert "advice to weigh when amending a proposal, not decisions" in text


@asynccontextmanager
async def mcp_client(world):
    tools = world.tools()
    read = [tools["list_advocates"], tools["get_opinions"]]
    write = [tools["get_proposal"], tools["ask_advocates"], tools["get_run"]]
    server = build_mcp_server(
        read,
        world.ontology,
        EntityLinks("http://localhost:3100"),
        BundleExporter(world.repo),
        write,
    )
    manager = build_session_manager(server, loopback_security())
    endpoint = McpEndpoint()
    app = Starlette(routes=[Route("/mcp", endpoint)])
    async with manager.run():
        endpoint.session_manager = manager
        endpoint.auth_token = TOKEN
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as c:
            yield c


async def mcp_call(client, name, **arguments):
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": name, "arguments": arguments},
    }
    response = await client.post("/mcp", json=body, headers=HEADERS)
    assert response.status_code == 200, response.text
    result = response.json()["result"]
    assert not result["isError"], result
    text = result["content"][0]["text"]
    return json.loads(text[: text.index("\n")] if "\n" in text else text)


async def test_an_mcp_client_asks_the_advocates_and_reads_their_opinions(world):
    async with mcp_client(world) as client:
        asked = await mcp_call(client, "ask_advocates", proposal_id=world.proposal.id)
        run = await mcp_call(client, "get_run", run_id=asked["run_id"])
        assert run["status"] == "pending"
        # The run would record these
        world.give(world.ontologist, "support", seq=1)
        world.give(world.architect, "concern", seq=1)
        opinions = await mcp_call(client, "get_opinions", proposal_id=world.proposal.id)
        proposal = await mcp_call(client, "get_proposal", proposal_id=world.proposal.id)
    assert opinions["total"] == 2
    assert proposal["operations"][0]["panel"] == "1 support, 1 concern"
