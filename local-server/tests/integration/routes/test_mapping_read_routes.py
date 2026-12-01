"""
Route and tool tests (#1754): GET /api/mappings and GET /api/mappings/{id}
show a mapping with its taxonomies and rules, each named entity by identifier
and title, and the list_mappings and get_mapping tools return the same.
"""

import asyncio
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.chat.mapping_tools import build_mapping_tools
from adapters.web.mapping_routes import router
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
    app.include_router(router)
    app.state.mapping_service = world.mappings
    return TestClient(app)


@pytest.fixture()
def tools(world):
    return {t.spec.name: t for t in build_mapping_tools(world.mappings)}


def call(tools, name, **args):
    outcome = asyncio.run(tools[name].execute(args))
    return outcome, json.loads(outcome.content)


def test_the_list_names_both_taxonomies(world, client):
    mapping, _ = world.a_mapping()
    for query in ("", f"?taxonomy_id={world.c4.id}"):
        response = client.get(f"/api/mappings{query}")
        assert response.status_code == 200, response.text
        (item,) = response.json()["items"]
        assert item["id"] == mapping.id
        assert item["source_taxonomy"]["title"] == "DR spec"
        assert item["target_taxonomy"]["title"] == "C4"
        assert item["rule_count"] == 2


def test_a_mapping_shows_its_rules_in_order_with_what_they_name(world, client):
    mapping, rules = world.a_mapping()
    response = client.get(f"/api/mappings/{mapping.id}")
    assert response.status_code == 200, response.text
    body = response.json()
    assert [r["id"] for r in body["rules"]] == [r.id for r in rules]
    guarded = body["rules"][1]
    named = {(r["role"], r["side"], r["title"], r["found"]) for r in guarded["references"]}
    assert named == {
        ("source_class", "source", "Actor", True),
        ("target_class", "target", "Person", True),
        ("when.attribute", "source", world.actor_type.title, True),
    }
    (attribute,) = [r for r in guarded["references"] if r["kind"] == "attribute"]
    assert attribute["values"] == ["human"]


def test_uses_lists_the_rules_naming_any_of_the_entities(world, client):
    mapping, rules = world.a_mapping()
    response = client.get(
        "/api/mappings/uses",
        params=[("entity_id", world.actor.id), ("entity_id", world.actor_type.id)],
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == len(body["uses"]) > 0
    assert {u["mapping_id"] for u in body["uses"]} == {mapping.id}
    assert {u["entity_id"] for u in body["uses"]} <= {world.actor.id, world.actor_type.id}
    assert {u["entity_kind"] for u in body["uses"]} == {"class", "attribute"}
    assert client.get("/api/mappings/uses", params={"entity_id": "nothing"}).json() == {
        "uses": [],
        "total": 0,
    }
    assert client.get("/api/mappings/uses").status_code == 422


def test_a_kind_filter_and_a_missing_mapping(world, client):
    mapping, _ = world.a_mapping()
    response = client.get(f"/api/mappings/{mapping.id}?kind=fold")
    assert response.status_code == 200
    assert response.json()["rules"] == []
    assert response.json()["rule_count"] == 2
    assert client.get("/api/mappings/nope").status_code == 404
    assert client.get(f"/api/mappings/{mapping.id}?kind=nonsense").status_code == 422


def _untimed(value):
    """A view without its timestamps (REST writes them as Z, the tools as +00:00)."""
    if isinstance(value, list):
        return [_untimed(v) for v in value]
    if isinstance(value, dict):
        return {k: _untimed(v) for k, v in value.items() if k not in _TIMES}
    return value


_TIMES = {"created_at", "last_modified"}


def test_the_tools_return_what_rest_returns(world, client, tools):
    mapping, _ = world.a_mapping()
    _, listed = call(tools, "list_mappings", taxonomy_id=world.dr.id)
    assert _untimed(listed["items"]) == _untimed(client.get("/api/mappings").json()["items"])
    _, shown = call(tools, "get_mapping", mapping_id=mapping.id)
    rest = client.get(f"/api/mappings/{mapping.id}").json()
    assert _untimed(shown["rules"]) == _untimed(rest["rules"])
    assert shown["settings_references"] == rest["settings_references"]
    assert (shown["rules_total"], shown["offset"]) == (2, 0)


def test_the_tool_pages_and_refuses(world, tools):
    mapping, rules = world.a_mapping()
    _, page = call(tools, "get_mapping", mapping_id=mapping.id, offset=1)
    assert [r["id"] for r in page["rules"]] == [rules[1].id]
    missing, body = call(tools, "get_mapping", mapping_id="nope")
    assert missing.is_error and "nope" in body["error"]
    bad, body = call(tools, "get_mapping", mapping_id=mapping.id, kind="nonsense")
    assert bad.is_error and "kind" in body["error"]
