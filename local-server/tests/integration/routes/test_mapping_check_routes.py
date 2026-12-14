"""
Route and tool tests (#1753): GET /api/mappings/{id}/check and the check_mapping
tool report what is wrong with a mapping, and a delete that would orphan a rule
shows mapping_in_use (the rules and the order to fix them in) on the proposal
over REST and from propose_changes.
"""

import asyncio
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat.mapping_tools import build_mapping_tools
from adapters.chat.proposal_tools import GetProposalTool, ProposeChangesTool
from adapters.web.mapping_routes import router as mapping_router
from adapters.web.proposals_routes import router as proposal_router
from domain.versioning.proposals import OperationDraft, ProposalSource
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from tests.integration.versioning.test_mapping_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


@pytest.fixture()
def world(session_factory):  # noqa: F811
    return World(session_factory)


@pytest.fixture()
def client(world):
    app = FastAPI()
    app.include_router(mapping_router)
    app.include_router(proposal_router)
    app.state.mapping_service = world.mappings
    app.state.proposal_service = world.service
    return TestClient(app)


def call(world, **args):
    tool = {t.spec.name: t for t in build_mapping_tools(world.mappings)}["check_mapping"]
    outcome = asyncio.run(tool.execute(args))
    return outcome, json.loads(outcome.content)


def break_the_mapping(world):
    """Direct writes that proposals would have flagged: a class gone, a guard value gone."""
    world.repo.delete_class(world.persona.id)
    world.ontology.update_attribute_definition(world.actor_type.id, allowed_values=["system"])


def test_check_over_rest_reports_each_kind_of_problem(world, client):
    mapping, rules = world.a_mapping()
    world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="element",
        params=world.element(world.actor.id, world.external.id),
    )
    world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="element",
        params=world.element(world.actor.id, world.person.id),
    )
    break_the_mapping(world)

    response = client.get(f"/api/mappings/{mapping.id}/check")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["ok"] is False and body["rules_checked"] == 4
    assert [(p["kind"], p["rule_id"]) for p in body["problems"]] == [
        ("broken_reference", rules[0].id),
        ("guard_value_not_allowed", rules[1].id),
        ("unreachable_rule", body["problems"][2]["rule_id"]),
    ]
    unreachable = body["problems"][2]
    assert unreachable["shadowed_by_rule_id"] is not None
    assert unreachable["rule_kind"] == "element" and unreachable["role"] == "source_class"


def test_check_over_rest_for_a_sound_mapping_and_a_missing_one(world, client):
    mapping, _ = world.a_mapping()
    sound = client.get(f"/api/mappings/{mapping.id}/check").json()
    assert sound == {"mapping_id": mapping.id, "rules_checked": 2, "ok": True, "problems": []}
    assert client.get("/api/mappings/nope/check").status_code == 404


def test_the_check_mapping_tool_returns_the_same_report(world, client):
    mapping, _ = world.a_mapping()
    break_the_mapping(world)
    outcome, report = call(world, mapping_id=mapping.id)
    assert report == client.get(f"/api/mappings/{mapping.id}/check").json()
    assert "2 problem(s)" in outcome.summary

    missing, _ = call(world, mapping_id="nope")
    assert "No mapping found with id 'nope'" in missing.content


def test_the_tool_for_a_sound_mapping(world):
    mapping, _ = world.a_mapping()
    outcome, report = call(world, mapping_id=mapping.id)
    assert report["ok"] is True and "no problems" in outcome.summary


def test_a_delete_a_rule_names_shows_mapping_in_use_over_rest(world, client):
    mapping, rules = world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        },
    )
    assert created.status_code == 201, created.text
    proposal = created.json()
    in_use = proposal["operations"][0]["mapping_in_use"]
    assert {u["rule_id"] for u in in_use["uses"]} == {r.id for r in rules}
    assert {u["owner_taxonomy_title"] for u in in_use["uses"]} == {"DR spec"}
    assert in_use["order"][0].startswith("Propose the fix on taxonomy DR spec")
    assert in_use["order"][-1].startswith("Then apply this operation again")

    applied = client.post(
        f"/api/proposals/{proposal['id']}/apply",
        json={"operation_ids": [proposal["operations"][0]["id"]]},
    )
    assert applied.status_code == 200, applied.text
    operation = applied.json()["operations"][0]
    assert operation["status"] == "failed"
    assert operation["reason"].startswith("mapping_in_use: ")
    assert operation["mapping_in_use"]["uses"]


def test_propose_changes_dry_run_says_what_it_would_refuse(world):
    world.a_mapping()
    outcome = ProposeChangesTool(world.service, ProposalSource.MCP).run(
        {
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "dry_run": True,
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        }
    )
    payload = json.loads(outcome.content)
    operation = payload["operations"][0]
    assert operation["auto_apply"] is False
    assert operation["mapping_in_use"]["order"][0].startswith("Propose the fix on taxonomy")
    assert "mapping_in_use" in payload["next"]


def _fixes(client, proposal_id):
    """The suggested fixes of each use of the proposal's first blocked operation (#1871)."""
    proposal = client.get(f"/api/proposals/{proposal_id}").json()
    blocked = next(o for o in proposal["operations"] if o.get("mapping_in_use"))
    return [u["suggested_fixes"] for u in blocked["mapping_in_use"]["uses"]]


def _without_empty(value):
    """A REST value as the tools give it: no None, {} or [] values."""
    if isinstance(value, dict):
        return {
            k: _without_empty(v) for k, v in value.items() if v is not None and v != {} and v != []
        }
    if isinstance(value, list):
        return [_without_empty(v) for v in value]
    return value


def _apply_all(client, proposal_id):
    proposal = client.get(f"/api/proposals/{proposal_id}").json()
    ids = [o["id"] for o in proposal["operations"] if o["status"] in ("pending", "failed")]
    applied = client.post(f"/api/proposals/{proposal_id}/apply", json={"operation_ids": ids})
    assert applied.status_code == 200, applied.text
    return {o["seq"]: o for o in applied.json()["operations"]}


def test_a_suggested_retarget_added_as_is_lets_the_delete_through(world, client):
    _, rules = world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Persona becomes Role",
            "operations": [
                {
                    "seq": 1,
                    "op": "create",
                    "kind": "class",
                    "ref": "role",
                    "fields": {
                        "concept_scheme_id": world.persona.concept_scheme_id,
                        "title": "Role",
                    },
                },
                {
                    "seq": 3,
                    "op": "delete",
                    "kind": "class",
                    "target_id": world.persona.id,
                    "replacement": "$role",
                },
            ],
        },
    )
    assert created.status_code == 201, created.text
    proposal_id = created.json()["id"]
    (fixes,) = _fixes(client, proposal_id)
    assert [f["kind"] for f in fixes] == ["retarget_rule", "delete_rule"]
    retarget = fixes[0]
    assert retarget["in_this_proposal"] is True
    assert retarget["operation"]["seq"] == 2
    assert retarget["operation"]["fields"]["params"]["source_class"] == "$role"

    amended = client.post(
        f"/api/proposals/{proposal_id}/amend", json={"add": [retarget["operation"]]}
    )
    assert amended.status_code == 200, amended.text
    applied = _apply_all(client, proposal_id)
    assert {o["status"] for o in applied.values()} == {"applied"}, applied
    role_id = applied[1]["result_entity_id"]
    assert world.mapping_repo.get_rule(rules[0].id).params["source_class"] == role_id
    assert world.repo.get_class(world.persona.id) is None


def test_a_suggested_fix_lets_an_allowed_value_removal_through(world, client):
    _, rules = world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Actors are systems",
            "operations": [
                {
                    "seq": 1,
                    "op": "update",
                    "kind": "attribute",
                    "target_id": world.actor_type.id,
                    "fields": {"allowed_values": ["system"]},
                }
            ],
        },
    )
    proposal_id = created.json()["id"]
    (fixes,) = _fixes(client, proposal_id)
    # Its `in` guard tests only "human": nothing is left to narrow, so the rule goes.
    assert [f["kind"] for f in fixes] == ["delete_rule"]
    assert fixes[0]["operation"] == {
        "seq": 0,
        "op": "delete",
        "kind": "mapping_rule",
        "target_id": rules[1].id,
        "fields": {},
        "rationale": fixes[0]["summary"],
    }
    client.post(f"/api/proposals/{proposal_id}/amend", json={"add": [fixes[0]["operation"]]})
    applied = _apply_all(client, proposal_id)
    assert {o["status"] for o in applied.values()} == {"applied"}


def test_fixes_for_another_taxonomys_rules_are_proposed_there_first(world, client):
    world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        },
    )
    proposal_id = created.json()["id"]
    per_use = _fixes(client, proposal_id)
    assert per_use and all(per_use)
    chosen = [fixes[0] for fixes in per_use]
    assert all(f["in_this_proposal"] is False and "seq" not in f["operation"] for f in chosen)
    assert {f["taxonomy_id"] for f in chosen} == {world.dr.id}

    on_owner = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Unmap Person",
            "operations": [{"seq": n, **f["operation"]} for n, f in enumerate(chosen, 1)],
        },
    )
    assert on_owner.status_code == 201, on_owner.text
    assert {o["status"] for o in _apply_all(client, on_owner.json()["id"]).values()} == {"applied"}
    assert _apply_all(client, proposal_id)[1]["status"] == "applied"


def test_rule_fixes_start_a_proposal_on_the_owner_and_the_blocked_delete_names_it(world, client):
    # #1866: a fix chosen for another taxonomy's rule goes to a proposal there (a new one,
    # then the same one), and the blocked delete reads it as the one that must land first
    world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        },
    )
    proposal_id = created.json()["id"]
    first, second = [fixes[-1] for fixes in _fixes(client, proposal_id)]

    started = client.post(
        "/api/proposals/rule-fixes",
        json={
            "taxonomy_id": world.dr.id,
            "operations": [first["operation"]],
            "blocked_proposal_id": proposal_id,
        },
    )
    assert started.status_code == 200, started.text
    assert started.json()["created"] is True
    owner = started.json()["proposal"]
    assert owner["taxonomy_id"] == world.dr.id and "Drop Person" in owner["rationale"]

    added = client.post(
        "/api/proposals/rule-fixes",
        json={
            "taxonomy_id": world.dr.id,
            "operations": [second["operation"]],
            "blocked_proposal_id": proposal_id,
        },
    )
    assert added.json()["created"] is False and added.json()["proposal"]["id"] == owner["id"]

    blocked = client.get(f"/api/proposals/{proposal_id}").json()["operations"][0]
    linked = [u["fixed_elsewhere"] for u in blocked["mapping_in_use"]["uses"]]
    assert {(f["proposal_id"], f["proposal_status"]) for f in linked} == {(owner["id"], "open")}
    assert all(u["suggested_fixes"] == [] for u in blocked["mapping_in_use"]["uses"])

    assert {o["status"] for o in _apply_all(client, owner["id"]).values()} == {"applied"}
    cleared = client.get(f"/api/proposals/{proposal_id}").json()["operations"][0]
    assert cleared.get("mapping_in_use") is None
    assert _apply_all(client, proposal_id)[1]["status"] == "applied"


def test_rule_fixes_refuse_what_is_not_a_rule_fix(world, client):
    refused = client.post(
        "/api/proposals/rule-fixes",
        json={
            "taxonomy_id": world.dr.id,
            "operations": [{"op": "delete", "kind": "class", "target_id": world.persona.id}],
        },
    )
    assert refused.status_code == 422
    assert refused.json()["detail"]["errors"][0]["code"] == "rule_fix_invalid"


def test_rule_fixes_with_several_open_ask_which_one_they_join(world, client):
    # #1866: with two open proposals on the owner, a fix names the one it joins
    world.a_mapping()
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.c4.id,
            "title": "Drop Person",
            "operations": [
                {"seq": 1, "op": "delete", "kind": "class", "target_id": world.person.id}
            ],
        },
    )
    proposal_id = created.json()["id"]
    first, second = [fixes[-1] for fixes in _fixes(client, proposal_id)]

    def post(operation, **choice):
        return client.post(
            "/api/proposals/rule-fixes",
            json={"taxonomy_id": world.dr.id, "operations": [operation], **choice},
        )

    a = post(first["operation"], new_proposal=True).json()["proposal"]
    b = post(second["operation"], new_proposal=True).json()["proposal"]
    assert a["id"] != b["id"]

    asked = post(second["operation"])
    assert asked.status_code == 422
    assert asked.json()["detail"]["errors"][0]["code"] == "rule_fix_choose_proposal"

    joined = post(second["operation"], into_proposal_id=a["id"])
    assert joined.status_code == 200, joined.text
    assert joined.json()["created"] is False and joined.json()["proposal"]["id"] == a["id"]

    assert post(second["operation"], into_proposal_id="no-such-proposal").status_code == 404


def test_get_proposal_gives_an_agent_the_same_fixes(world, client):
    world.a_mapping()
    proposal = world.propose(OperationDraft(1, T.DELETE, K.CLASS, target_id=world.persona.id))
    outcome = GetProposalTool(world.service, ProposalSource.MCP).run({"proposal_id": proposal.id})
    operation = json.loads(outcome.content)["operations"][0]
    (use,) = operation["mapping_in_use"]["uses"]
    rest = _fixes(client, proposal.id)[0]
    # the tools leave out empty values, such as a delete's fields or effect
    assert use["suggested_fixes"] == _without_empty(rest)


def test_a_merge_offers_each_candidate_with_its_effect_over_rest_and_mcp(world, client):
    """#1867: merging Persona into Actor offers Actor (successor) and its parent, each with
    what the rule would then match, over REST and from get_proposal alike."""
    world.a_mapping()
    party = world.ontology.create_class(
        world.persona.concept_scheme_id, "Party", identifier="party"
    )
    world.ontology.move_class(world.persona.id, party.id)
    for title in ("Ana", "Bob"):
        world.ontology.create_individual(world.actor.id, title)
    created = client.post(
        "/api/proposals",
        json={
            "taxonomy_id": world.dr.id,
            "title": "Persona merges into Actor",
            "operations": [
                {
                    "seq": 1,
                    "op": "delete",
                    "kind": "class",
                    "target_id": world.persona.id,
                    "replacement": world.actor.id,
                }
            ],
        },
    )
    assert created.status_code == 201, created.text
    proposal_id = created.json()["id"]
    (fixes,) = _fixes(client, proposal_id)
    retargets = [f for f in fixes if f["kind"] == "retarget_rule"]
    assert [(f["basis"], f["replacement_id"]) for f in retargets] == [
        ("successor", world.actor.id),
        ("parent", party.id),
    ]
    merged = retargets[0]
    assert merged["operation"]["fields"]["params"]["source_class"] == world.actor.id
    assert merged["effect"]["matches"] == "individuals"
    assert merged["effect"]["count"] == 2
    assert {m["title"] for m in merged["effect"]["sample"]} == {"Ana", "Bob"}
    assert fixes[-1]["kind"] == "delete_rule" and fixes[-1]["effect"] is None

    outcome = GetProposalTool(world.service, ProposalSource.MCP).run({"proposal_id": proposal_id})
    (use,) = json.loads(outcome.content)["operations"][0]["mapping_in_use"]["uses"]
    assert use["suggested_fixes"] == _without_empty(fixes)


# ---------------------------------------------- fixes and choices for the mapping page (#1874)


def test_check_problems_carry_the_fixes_to_propose(world, client):
    mapping, rules = world.a_mapping()
    fold = world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="fold",
        params={
            "predicate": world.serves.id,
            "folded": "source",
            "classes": [world.persona.id, world.actor.id],
        },
    )
    break_the_mapping(world)

    problems = client.get(f"/api/mappings/{mapping.id}/check").json()["problems"]
    by_rule = {p["rule_id"]: p for p in problems if p["kind"] != "unreachable_rule"}
    # The persona rule can't do without its source class: only its delete.
    assert [f["kind"] for f in by_rule[rules[0].id]["suggested_fixes"]] == ["delete_rule"]
    # The guard tests only "human", which is gone: nothing narrower is left.
    assert [f["kind"] for f in by_rule[rules[1].id]["suggested_fixes"]] == ["delete_rule"]
    # The fold keeps its other class.
    drop, delete = by_rule[fold.id]["suggested_fixes"]
    assert (drop["kind"], delete["kind"]) == ("drop_parts", "delete_rule")
    assert drop["operation"] == {
        "op": "update",
        "kind": "mapping_rule",
        "target_id": fold.id,
        "fields": {
            "params": {
                "predicate": world.serves.id,
                "folded": "source",
                "classes": [world.actor.id],
            }
        },
        "rationale": drop["summary"],
    }
    assert drop["taxonomy_id"] == world.dr.id and drop["in_this_proposal"] is True

    # Proposed as they come (a seq added), the fixes leave nothing for the check to find.
    operations = [
        {**by_rule[rid]["suggested_fixes"][0]["operation"], "seq": n}
        for n, rid in enumerate([rules[0].id, rules[1].id, fold.id], start=1)
    ]
    created = client.post(
        "/api/proposals",
        json={"taxonomy_id": world.dr.id, "title": "Fix the mapping", "operations": operations},
    )
    assert created.status_code == 201, created.text
    applied = _apply_all(client, created.json()["id"])
    assert {o["status"] for o in applied.values()} == {"applied"}, applied
    assert client.get(f"/api/mappings/{mapping.id}/check").json()["ok"] is True


def test_a_settings_problem_suggests_editing_the_settings(world, client):
    mapping, _ = world.a_mapping()
    world.mappings.update_mapping(
        mapping.id, settings={"merge_by_name": [world.person.id, world.external.id]}
    )
    world.repo.delete_class(world.external.id)

    (problem,) = client.get(f"/api/mappings/{mapping.id}/check").json()["problems"]
    assert problem["rule_id"] is None
    (fix,) = problem["suggested_fixes"]
    assert fix["kind"] == "edit_settings"
    assert fix["operation"]["kind"] == "mapping" and fix["operation"]["target_id"] == mapping.id
    assert fix["operation"]["fields"] == {"settings": {"merge_by_name": [world.person.id]}}


def test_choices_list_what_each_side_offers_a_rule(world, client):
    mapping, _ = world.a_mapping()
    response = client.get(f"/api/mappings/{mapping.id}/choices")
    assert response.status_code == 200, response.text
    body = response.json()
    source, target = body["source"], body["target"]
    assert source["taxonomy_id"] == world.dr.id and target["taxonomy_id"] == world.c4.id
    assert [c["title"] for c in source["classes"]] == ["Actor", "Persona"]
    assert [c["title"] for c in target["classes"]] == ["External system", "Person"]
    assert [p["identifier"] for p in source["predicates"]] == ["serves"]
    assert [p["identifier"] for p in target["predicates"]] == ["uses"]
    (attribute,) = source["attributes"]
    assert attribute["id"] == world.actor_type.id
    assert attribute["owner_id"] == world.actor.id and attribute["owner_title"] == "Actor"
    assert attribute["allowed_values"] == ["human", "system"]
    assert target["attributes"] == []
    assert client.get("/api/mappings/nope/choices").status_code == 404


def test_a_guard_value_no_longer_allowed_suggests_narrowing_the_guard(world, client):
    mapping, _ = world.a_mapping()
    guarded = world.mappings.create_rule(
        mapping_id=mapping.id,
        kind="element",
        params=world.element(
            world.actor.id,
            world.external.id,
            when={"attribute": world.actor_type.id, "in": ["human", "system"]},
        ),
    )
    world.ontology.update_attribute_definition(world.actor_type.id, allowed_values=["system"])

    problems = client.get(f"/api/mappings/{mapping.id}/check").json()["problems"]
    problem = next(p for p in problems if p["rule_id"] == guarded.id)
    assert problem["kind"] == "guard_value_not_allowed"
    narrow, delete = problem["suggested_fixes"]
    assert (narrow["kind"], delete["kind"]) == ("narrow_guard", "delete_rule")
    assert narrow["operation"]["fields"]["params"]["when"] == {
        "attribute": world.actor_type.id,
        "in": ["system"],
    }
