"""
Integration tests (#1757): a taxonomy's bundle (v2) carries the mappings it
owns, with entities named by identifier, and a mapping's term-level rules export
as SSSOM TSV over REST and MCP.
"""

import csv
import io
from datetime import date
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.interchange.sssom import COLUMNS, SssomExporter
from adapters.web.interchange_routes import router
from domain.interchange.bundle import BundleError, BundleExporter, plan_bundle
from domain.interchange.mapping_export import MappingBundleExporter
from domain.mapping.value_objects import Curation
from tests.integration.mcp.test_mcp_server import mcp_client, result_of, rpc
from tests.integration.versioning.test_mapping_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


@pytest.fixture()
def world(session_factory):  # noqa: F811
    return World(session_factory)


@pytest.fixture()
def exporter(world):
    return BundleExporter(world.repo, MappingBundleExporter(world.repo, world.mapping_repo))


@pytest.fixture()
def sssom(world):
    return SssomExporter(world.repo, world.mapping_repo)


def a_full_mapping(world):
    """C4's rules in miniature: plain and guarded element rules, identity, relationship."""
    mapping, _ = world.a_mapping()
    mappings = world.mappings
    mappings.update_mapping(
        mapping.id, description="DR as C4", settings={"merge_by_name": [world.person.id]}
    )
    rules = mappings.list_rules(mapping.id)
    mappings.update_rule(
        rules[0].id,
        identifier="persona-is-person",
        description="A persona is a person",
        curation=Curation(
            justification="semapv:ManualMappingCuration",
            confidence=0.9,
            mapping_date=date(2026, 12, 1),
            author_id="https://orcid.org/0000-0001",
            reviewer_id="Austin",
            comment="Reviewed with the C4 team",
        ),
    )
    mappings.create_rule(
        mapping_id=mapping.id,
        kind="element",
        params={
            "source_class": world.actor.id,
            "target_class": world.external.id,
            "match": "skos:closeMatch",
        },
    )
    mappings.create_rule(
        mapping_id=mapping.id,
        kind="identity",
        params={"predicate": world.serves.id, "target_class": world.person.id},
    )
    mappings.create_rule(
        mapping_id=mapping.id,
        kind="relationship",
        params={
            "predicate": world.serves.id,
            "target_relation": world.uses.id,
            "direction": "flip",
        },
    )
    return mapping


def test_the_owning_taxonomys_bundle_carries_the_mapping(world, exporter):
    a_full_mapping(world)

    bundle = exporter.export(world.dr.id)

    assert bundle["version"] == 2
    (mapping,) = bundle["mappings"]
    assert {k: mapping[k] for k in ("identifier", "title", "description", "target")} == {
        "identifier": "c4",
        "title": "DR spec as C4",
        "description": "DR as C4",
        "target": "c4",
    }
    assert mapping["settings"] == {"merge_by_name": ["c4:person"]}
    assert [r["kind"] for r in mapping["rules"]] == [
        "element",
        "element",
        "element",
        "identity",
        "relationship",
    ]
    persona, guarded, close, identity, relationship = mapping["rules"]
    assert persona == {
        "kind": "element",
        "identifier": "persona-is-person",
        "description": "A persona is a person",
        "params": {"source_class": "persona", "target_class": "c4:person"},
        "curation": {
            "justification": "semapv:ManualMappingCuration",
            "confidence": 0.9,
            "mapping_date": "2026-12-01",
            "author_id": "https://orcid.org/0000-0001",
            "reviewer_id": "Austin",
            "comment": "Reviewed with the C4 team",
        },
    }
    assert guarded == {
        "kind": "element",
        "params": {
            "source_class": "actor",
            "target_class": "c4:person",
            "when": {"attribute": "actor.type", "in": ["human"]},
        },
    }
    assert close["params"]["match"] == "skos:closeMatch"
    assert identity["params"] == {"predicate": "serves", "target_class": "c4:person"}
    assert relationship["params"] == {
        "predicate": "serves",
        "target_relation": "c4:uses",
        "direction": "flip",
    }


def test_the_target_taxonomy_and_a_workspace_without_mappings_export_an_empty_section(
    world, exporter
):
    a_full_mapping(world)

    assert exporter.export(world.c4.id)["mappings"] == []
    assert BundleExporter(world.repo).export(world.dr.id)["mappings"] == []


def test_a_schema_only_export_carries_the_mappings(world, exporter):
    a_full_mapping(world)

    bundle = exporter.export(world.dr.id, schema_only=True)

    assert "individuals" not in bundle
    assert len(bundle["mappings"][0]["rules"]) == 5


def test_the_section_follows_the_order_rules_apply_in(world, exporter):
    mapping = a_full_mapping(world)
    rules = world.mappings.list_rules(mapping.id)
    world.mappings.move_rule(rules[1].id, 0)

    exported = exporter.export(world.dr.id)["mappings"][0]["rules"]

    assert exported[0]["params"]["source_class"] == "actor"
    assert exported[1]["identifier"] == "persona-is-person"


def test_exporting_is_repeatable_and_planning_it_back_plans_nothing(world, exporter):
    a_full_mapping(world)
    bundle = exporter.export(world.dr.id)

    assert exporter.export(world.dr.id) == bundle
    assert plan_bundle(world.repo, bundle, mappings=world.mapping_repo).operations == []


def test_a_v1_bundle_still_plans(world, exporter):
    bundle = exporter.export(world.dr.id)
    bundle["version"] = 1
    del bundle["mappings"]

    assert plan_bundle(world.repo, bundle).operations == []


# ---------------------------------------------------------------------- SSSOM


def parse(text):
    """The metadata block (lines without their #) and the rows of an SSSOM file."""
    lines = text.splitlines()
    metadata = [line[1:] for line in lines if line.startswith("#")]
    table = "\n".join(line for line in lines if not line.startswith("#"))
    rows = list(csv.DictReader(io.StringIO(table), delimiter="\t"))
    return metadata, rows


def test_sssom_holds_the_term_rules_in_order(world, sssom):
    mapping = a_full_mapping(world)

    metadata, rows = parse(sssom.export(mapping.id))

    assert list(rows[0]) == list(COLUMNS)
    assert [(r["subject_id"], r["predicate_id"], r["object_id"]) for r in rows] == [
        ("dr_spec:persona", "skos:exactMatch", "c4:person"),
        ("dr_spec:actor", "skos:closeMatch", "c4:external_system"),
        ("dr_spec:serves", "skos:exactMatch", "c4:person"),
    ], "the guarded element rule and the relationship rule are not term rules"
    assert (rows[0]["subject_label"], rows[0]["object_label"]) == ("Persona", "Person")
    assert 'mapping_set_id: "http://context-studio.local/mappings/dr_spec/c4"' in metadata
    assert 'license: "https://w3id.org/sssom/license/unspecified"' in metadata
    assert any(line.startswith("  dr_spec:") for line in metadata)
    assert any(line.startswith("  c4:") for line in metadata)


def test_sssom_rows_carry_the_rules_curation(world, sssom):
    mapping = a_full_mapping(world)

    _, rows = parse(sssom.export(mapping.id))

    curated, plain = rows[0], rows[1]
    assert curated["mapping_justification"] == "semapv:ManualMappingCuration"
    assert (curated["confidence"], curated["author_id"], curated["comment"]) == (
        "0.9",
        "https://orcid.org/0000-0001",
        "Reviewed with the C4 team",
    )
    assert (curated["reviewer_id"], curated["reviewer_label"]) == ("", "Austin")
    assert plain["mapping_justification"] == "semapv:ManualMappingCuration"
    assert (plain["confidence"], plain["author_id"], plain["reviewer_id"]) == ("", "", "")


def test_sssom_of_a_missing_mapping_is_an_error(sssom):
    with pytest.raises(BundleError):
        sssom.export("nope")


@pytest.fixture()
def client(world):
    app = FastAPI()
    app.include_router(router)
    app.state.ontology_repo = world.repo
    app.state.mapping_repo = world.mapping_repo
    return TestClient(app)


def test_the_bundle_route_carries_the_mappings(world, client):
    a_full_mapping(world)

    response = client.get(f"/api/v1/interchange/bundles/{world.dr.id}")

    assert response.status_code == 200
    assert response.json()["mappings"][0]["identifier"] == "c4"


def test_the_sssom_route_serves_tsv(world, client):
    mapping = a_full_mapping(world)

    response = client.get(f"/api/v1/interchange/mappings/{mapping.id}/sssom")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/tab-separated-values")
    assert response.text.startswith("#curie_map:")
    assert len(parse(response.text)[1]) == 3
    assert client.get("/api/v1/interchange/mappings/nope/sssom").status_code == 404


async def test_the_sssom_file_is_an_mcp_resource(world, sssom):
    mapping = a_full_mapping(world)
    workspace = SimpleNamespace(ontology=world.ontology, graph=None, repository=world.repo)

    async with mcp_client(workspace, sssom=sssom) as client:
        listed = await result_of(client, "resources/list")
        uri = f"contextstudio://mappings/{mapping.id}/sssom"
        by_uri = {r["uri"]: r for r in listed["resources"]}
        assert by_uri[uri]["mimeType"] == "text/tab-separated-values"
        assert by_uri[uri]["description"].endswith(
            f"/api/v1/interchange/mappings/{mapping.id}/sssom"
        )

        read = await result_of(client, "resources/read", {"uri": uri})

        assert read["contents"][0]["text"] == sssom.export(mapping.id)
        missing = await rpc(
            client, "resources/read", {"uri": "contextstudio://mappings/nope/sssom"}
        )
        assert "error" in missing.json()
