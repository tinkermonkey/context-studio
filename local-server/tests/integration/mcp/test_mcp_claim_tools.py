"""Integration tests for the claim tools over MCP (#1518), on real SQLite."""

import json

import pytest

from adapters.chat.claim_tools import build_claim_tools
from adapters.chat.proposal_tools import build_proposal_tools
from domain.versioning.proposals import ProposalSource
from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from domain.versioning.claims import ClaimService
from tests.integration.chat.conftest import OPERATION_ID, TAXONOMY_ID
from adapters.mcp.server import CLAIM_INSTRUCTIONS
from tests.integration.mcp.test_mcp_server import INITIALIZE, mcp_client, result_of

SPLIT = "\n\nPages in Context Studio:\n"


@pytest.fixture
def claim_tools(dr_workspace):
    service = ClaimService(
        SQLiteClaimRepository(dr_workspace.session_factory), dr_workspace.repository
    )
    return build_claim_tools(service)


async def call(client, name, arguments):
    result = await result_of(client, "tools/call", {"name": name, "arguments": arguments})
    return result, result["content"][0]["text"]


async def test_a_client_submits_claims_and_lists_them(dr_workspace, claim_tools):
    async with mcp_client(dr_workspace, write_tools=claim_tools) as client:
        listed = await result_of(client, "tools/list")
        assert {"submit_claims", "list_claims"} <= {t["name"] for t in listed["tools"]}

        result, text = await call(
            client,
            "submit_claims",
            {
                "taxonomy_id": TAXONOMY_ID,
                "claims": [
                    {
                        "key": "api.operation#1",
                        "text": "operation overlaps endpoint",
                        "note_ref": "api.operation",
                        "note_source": "maintainer",
                        "subject_id": OPERATION_ID,
                        "affected_ids": [OPERATION_ID, "api.endpoint"],
                    }
                ],
            },
        )
        assert result["isError"] is False
        stored = json.loads(text)["claims"][0]
        assert stored["affected_ids"] == [OPERATION_ID]
        assert stored["unresolved_refs"] == ["api.endpoint"]

        result, text = await call(
            client, "list_claims", {"taxonomy_id": TAXONOMY_ID, "triaged": False}
        )
        payload = json.loads(text.split("\n\nPages in Context Studio:\n")[0])
        assert payload["total"] == 1
        assert payload["claims"][0]["key"] == "api.operation#1"
        assert payload["claims"][0]["note_source"] == "maintainer"


async def test_an_agent_submits_its_own_observation_apart_from_peoples(dr_workspace, claim_tools):
    async with mcp_client(dr_workspace, write_tools=claim_tools) as client:
        init = await result_of(client, "initialize", INITIALIZE)
        assert "note_source agent and note_agent your client's name" in init["instructions"]

        def claim(key, **fields):
            return {"key": key, "text": "operation overlaps endpoint", "note_ref": "n", **fields}

        for claims, message in (
            ([claim("n#1", note_source="agent")], "names the agent"),
            ([claim("n#1", note_source="reviewer", note_agent="Claude Code")], "only an agent's"),
        ):
            result, text = await call(
                client, "submit_claims", {"taxonomy_id": TAXONOMY_ID, "claims": claims}
            )
            assert result["isError"] is True and message in text, text

        result, _ = await call(
            client,
            "submit_claims",
            {
                "taxonomy_id": TAXONOMY_ID,
                "claims": [
                    claim("a#1", note_ref="a", note_source="agent", note_agent="Claude Code"),
                    claim("n#1", note_source="reviewer"),
                ],
            },
        )
        assert result["isError"] is False

        _, text = await call(
            client, "list_claims", {"taxonomy_id": TAXONOMY_ID, "note_source": "agent"}
        )
        payload = json.loads(text.split(SPLIT)[0])
        assert [(c["key"], c["note_agent"]) for c in payload["claims"]] == [("a#1", "Claude Code")]
        _, text = await call(client, "list_claims", {"taxonomy_id": TAXONOMY_ID})
        assert json.loads(text.split(SPLIT)[0])["total"] == 2


async def test_bad_claims_are_reported_as_errors(dr_workspace, claim_tools):
    async with mcp_client(dr_workspace, write_tools=claim_tools) as client:
        for arguments, message in (
            ({"taxonomy_id": TAXONOMY_ID, "claims": []}, "non-empty"),
            ({"taxonomy_id": TAXONOMY_ID, "claims": [{"key": "k"}]}, "text"),
            (
                {
                    "taxonomy_id": TAXONOMY_ID,
                    "claims": [{"key": "k", "text": "t", "note_ref": "n", "note_source": "bot"}],
                },
                "'bot' is not one of",
            ),
            (
                {
                    "taxonomy_id": "missing",
                    "claims": [
                        {"key": "k", "text": "t", "note_ref": "n", "note_source": "reviewer"}
                    ],
                },
                "missing",
            ),
        ):
            result, text = await call(client, "submit_claims", arguments)
            assert result["isError"] is True, text
            assert message in text

        result, text = await call(client, "list_claims", {"taxonomy_id": "missing"})
        assert result["isError"] is True


async def test_a_proposal_names_the_claims_it_resolves_and_applying_it_resolves_them(
    dr_workspace, claim_tools, proposals
):
    claims = {
        key: {
            "key": key,
            "text": f"Claim {key}",
            "note_ref": "api.operation",
            "note_source": "maintainer",
            "subject_id": OPERATION_ID,
        }
        for key in ("api.operation#1", "api.operation#2")
    }
    tools = [*claim_tools, *build_proposal_tools(proposals.service, ProposalSource.MCP)]
    async with mcp_client(dr_workspace, write_tools=tools) as client:
        _, text = await call(
            client,
            "submit_claims",
            {"taxonomy_id": TAXONOMY_ID, "claims": list(claims.values())},
        )
        ids = {c["key"]: c["id"] for c in json.loads(text)["claims"]}

        result, text = await call(
            client,
            "propose_changes",
            {
                "taxonomy_id": TAXONOMY_ID,
                "title": "Define Operation",
                "operations": [
                    {
                        "seq": 1,
                        "op": "update",
                        "kind": "class",
                        "target_id": OPERATION_ID,
                        "fields": {"description": "One endpoint and method"},
                        "resolves_claim_ids": [ids["api.operation#1"]],
                    }
                ],
            },
        )
        assert result["isError"] is False, text
        proposal = proposals.service.get(json.loads(text.split("\n\n")[0])["id"])
        operation = proposal.operations[0]
        assert operation.resolves_claim_ids == [ids["api.operation#1"]]

        async def listed(**filters):
            _, text = await call(client, "list_claims", {"taxonomy_id": TAXONOMY_ID, **filters})
            return json.loads(text.split("\n\nPages in Context Studio:\n")[0])["claims"]

        assert [c["state"] for c in await listed()] == ["open", "open"]
        assert await listed(state="resolved") == []

        proposals.service.apply(proposal.id, [operation.id])

        resolved = await listed(state="resolved")
        assert [c["key"] for c in resolved] == ["api.operation#1"]
        assert resolved[0]["resolved_by_operation_id"] == operation.id
        assert resolved[0]["resolved_by_proposal_id"] == proposal.id
        assert [c["key"] for c in await listed(state="open")] == ["api.operation#2"]

        # A bad claim id is refused with the code that says what to fix
        result, text = await call(
            client,
            "propose_changes",
            {
                "taxonomy_id": TAXONOMY_ID,
                "title": "Again",
                "operations": [
                    {
                        "seq": 1,
                        "op": "update",
                        "kind": "class",
                        "target_id": OPERATION_ID,
                        "fields": {"description": "Another"},
                        "resolves_claim_ids": ["no-such-claim"],
                    }
                ],
            },
        )
        assert "claim_not_found" in text


async def test_an_smes_stated_problem_becomes_a_claim_and_their_judgment_a_verdict(
    dr_workspace, claim_tools
):
    """The conversation flow: submit_claims, list_claims on the entity, judge_claim."""
    async with mcp_client(dr_workspace, write_tools=claim_tools) as client:
        init = await result_of(client, "initialize", INITIALIZE)
        assert init["instructions"].endswith(CLAIM_INSTRUCTIONS)
        assert "judge_claim" in init["instructions"]

        await call(
            client,
            "submit_claims",
            {
                "taxonomy_id": TAXONOMY_ID,
                "claims": [
                    {
                        "key": "conversation:claude-code:2026-12-07#1",
                        "text": "operation overlaps endpoint",
                        "note_ref": "conversation:claude-code:2026-12-07",
                        "note_source": "reviewer",
                        "note_text": "Operation and endpoint look the same to me.",
                        "subject_id": OPERATION_ID,
                    }
                ],
            },
        )
        _, text = await call(
            client, "list_claims", {"taxonomy_id": TAXONOMY_ID, "subject_id": OPERATION_ID}
        )
        claim = json.loads(text.split(SPLIT)[0])["claims"][0]

        result, text = await call(
            client,
            "judge_claim",
            {
                "claim_id": claim["id"],
                "adjudicated_by": "Dana Reyes",
                "validity": "works_as_designed",
                "rationale": "They are meant to overlap.",
            },
        )
        assert result["isError"] is False, text
        verdict = json.loads(text.split(SPLIT)[0])["verdict"]
        assert verdict["adjudicated_by"] == "Dana Reyes"
        assert verdict["validity"] == "works_as_designed"

        _, text = await call(
            client,
            "list_claims",
            {"taxonomy_id": TAXONOMY_ID, "has_verdict": True, "state": "all"},
        )
        assert json.loads(text.split(SPLIT)[0])["total"] == 1

        result, text = await call(
            client,
            "judge_claim",
            {"claim_id": claim["id"], "adjudicated_by": "Dana Reyes", "clear": True},
        )
        assert result["isError"] is False
        cleared = json.loads(text.split(SPLIT)[0])
        assert "verdict" not in cleared
        # The cleared verdict stays, and so does who cleared it
        assert [(e.get("validity"), e["adjudicated_by"]) for e in cleared["verdict_history"]] == [
            ("works_as_designed", "Dana Reyes"),
            (None, "Dana Reyes"),
        ]


async def test_judge_claim_refuses_a_verdict_without_a_person(dr_workspace, claim_tools):
    async with mcp_client(dr_workspace, write_tools=claim_tools) as client:
        _, text = await call(
            client,
            "submit_claims",
            {
                "taxonomy_id": TAXONOMY_ID,
                "claims": [{"key": "k", "text": "t", "note_ref": "n", "note_source": "reviewer"}],
            },
        )
        claim_id = json.loads(text.split(SPLIT)[0])["claims"][0]["id"]
        for arguments, message in (
            ({"claim_id": claim_id, "validity": "real_defect"}, "adjudicated_by"),
            (
                {"claim_id": claim_id, "adjudicated_by": "  ", "validity": "real_defect"},
                "adjudicated_by",
            ),
            ({"claim_id": claim_id, "adjudicated_by": "Dana"}, "validity"),
            ({"claim_id": "nope", "adjudicated_by": "Dana", "validity": "real_defect"}, "nope"),
        ):
            result, text = await call(client, "judge_claim", arguments)
            assert result["isError"] is True, text
            assert message in text
        _, text = await call(client, "list_claims", {"taxonomy_id": TAXONOMY_ID})
        assert "verdict" not in json.loads(text.split(SPLIT)[0])["claims"][0]


async def test_list_claims_defaults_to_those_needing_attention_and_filters_by_state(
    dr_workspace, claim_tools
):
    def claim(n, text=None):
        return {
            "key": f"n#{n}",
            "text": text or f"claim {n}",
            "note_ref": "n",
            "note_source": "reviewer",
        }

    async with mcp_client(dr_workspace, write_tools=claim_tools) as client:
        _, text = await call(
            client,
            "submit_claims",
            {"taxonomy_id": TAXONOMY_ID, "claims": [claim(1), claim(2), claim(3)]},
        )
        ids = {c["key"]: c["id"] for c in json.loads(text.split(SPLIT)[0])["claims"]}
        for key, validity in (("n#2", "real_defect"), ("n#3", "out_of_scope")):
            await call(
                client,
                "judge_claim",
                {"claim_id": ids[key], "adjudicated_by": "Dana", "validity": validity},
            )
        # Reworded: the judged claim is kept as superseded, the new text is a new claim
        await call(
            client,
            "submit_claims",
            {"taxonomy_id": TAXONOMY_ID, "claims": [claim(2, "claim two, reworded")]},
        )

        async def listed(**arguments):
            _, text = await call(client, "list_claims", {"taxonomy_id": TAXONOMY_ID, **arguments})
            return [(c["key"], c["state"]) for c in json.loads(text.split(SPLIT)[0])["claims"]]

        assert await listed() == [("n#1", "open"), ("n#2", "open")]
        assert await listed(state="superseded") == [("n#2", "superseded")]
        assert await listed(state="not_a_defect") == [("n#3", "not_a_defect")]
        assert len(await listed(state="all")) == 4
