"""Integration tests for the claims routes (#1518) over real SQLite."""

import json
import tempfile
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.web.claims_routes import router
from domain.ontology.entities import Class, ConceptScheme, Taxonomy
from domain.pipelines.claim_triage import register_claim_triage
from domain.pipelines.claim_triage.categories import ClaimTriageCategories
from domain.pipelines.entities import ClaimTriageRun, PipelineType
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.selection import PipelineResolver
from domain.versioning.claims import ClaimService, ClaimTriage

T = "tax-1"
# A client's own triage vocabulary, in its configuration's order
CLIENT_CATEGORIES = {"typing": "A type is wrong", "naming": "A name is wrong"}
RUN = ClaimTriageRun(
    id="run-1",
    batch_run_id="batch-1",
    implementation_id="default",
    configuration_ref="client",
    configuration_slug="client",
    configuration_version=1,
)


class OneRun:
    """The pipeline run repository, holding one triage run."""

    def get(self, run_id):
        return RUN if run_id == RUN.id else None


@pytest.fixture()
def service():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        factory = sessionmaker(bind=engine)
        ontology = SQLiteOntologyRepository(session_factory=factory)
        ontology.save_taxonomy(Taxonomy(id=T, identifier="dr", title="DR"))
        ontology.save_concept_scheme(ConceptScheme(id="s1", taxonomy_id=T, title="API"))
        ontology.save_class(
            Class(id="c1", taxonomy_id=T, concept_scheme_id="s1", title="Operation")
        )
        yield ClaimService(SQLiteClaimRepository(factory), ontology)
        engine.dispose()


@pytest.fixture()
def client(service):
    app = FastAPI()
    app.include_router(router)
    app.state.claim_service = service
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_claim_triage(implementations, configurations)
    configurations.register(
        PipelineType.CLAIM_TRIAGE, "default", "client", {"categories": CLIENT_CATEGORIES}
    )
    app.state.claim_triage_categories = ClaimTriageCategories(
        service, OneRun(), PipelineResolver(implementations, configurations)
    )
    return TestClient(app)


def body(*keys, **extra):
    return {
        "claims": [
            {
                "key": key,
                "text": f"Claim {key}",
                "note_ref": key.split("#")[0],
                "note_source": "reviewer",
                **extra,
            }
            for key in keys
        ]
    }


def test_submit_list_get_and_export(client):
    response = client.post(
        f"/api/taxonomies/{T}/claims", json=body("n1#1", "n1#2", affected_ids=["c1", "x.y"])
    )
    assert response.status_code == 200, response.text
    stored = response.json()
    assert [c["key"] for c in stored] == ["n1#1", "n1#2"]
    assert stored[0]["affected_ids"] == ["c1"]
    assert stored[0]["unresolved_refs"] == ["x.y"]
    assert stored[0]["triage"] is None

    listed = client.get(f"/api/taxonomies/{T}/claims", params={"limit": 1}).json()
    assert listed["total"] == 2
    assert [c["key"] for c in listed["items"]] == ["n1#1"]

    one = client.get(f"/api/claims/{stored[1]['id']}").json()
    assert one["key"] == "n1#2"

    export = client.get(f"/api/taxonomies/{T}/claims/export")
    assert export.headers["content-type"].startswith("application/x-ndjson")
    lines = [json.loads(line) for line in export.text.splitlines()]
    assert [c["key"] for c in lines] == ["n1#1", "n1#2"]


def test_an_agents_claims_name_the_agent_and_are_listed_apart(client):
    agent = body("a#1", note_source="agent", note_agent="Claude Code")
    assert client.post(f"/api/taxonomies/{T}/claims", json=agent).status_code == 200
    assert client.post(f"/api/taxonomies/{T}/claims", json=body("n#1")).status_code == 200

    listed = client.get(f"/api/taxonomies/{T}/claims", params={"note_source": "agent"}).json()
    assert [(c["key"], c["note_agent"]) for c in listed["items"]] == [("a#1", "Claude Code")]
    assert listed["items"][0]["note_advocate_id"] is None
    assert client.get(f"/api/taxonomies/{T}/claims").json()["total"] == 2

    # An agent's note names the agent, and no other does
    nameless = client.post(f"/api/taxonomies/{T}/claims", json=body("b#1", note_source="agent"))
    assert nameless.status_code == 422 and "names the agent" in nameless.text
    named = client.post(f"/api/taxonomies/{T}/claims", json=body("c#1", note_agent="Claude Code"))
    assert named.status_code == 422 and "only an agent's" in named.text


def test_filters(client, service):
    stored = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1", "n2#1")).json()
    service.save_triage(stored[0]["id"], ClaimTriage(validity="real_defect", model="clef"))

    def keys(**params):
        return [
            c["key"]
            for c in client.get(f"/api/taxonomies/{T}/claims", params=params).json()["items"]
        ]

    assert keys(triaged="true") == ["n1#1"]
    assert keys(triaged="false") == ["n2#1"]
    assert keys(validity="real_defect") == ["n1#1"]
    assert keys(note_ref="n2") == ["n2#1"]
    assert client.get(f"/api/taxonomies/{T}/claims", params={"validity": "nope"}).status_code == 422


def test_state_is_shown_and_filters(client):
    stored = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1", "n2#1")).json()
    assert [c["state"] for c in stored] == ["open", "open"]
    assert stored[0]["resolved_by_operation_id"] is None
    client.put(f"/api/claims/{stored[0]['id']}/verdict", json={"validity": "works_as_designed"})
    client.put(f"/api/claims/{stored[1]['id']}/verdict", json={"validity": "real_defect"})

    def keys(**params):
        return [
            c["key"]
            for c in client.get(f"/api/taxonomies/{T}/claims", params=params).json()["items"]
        ]

    assert keys(state="not_a_defect") == ["n1#1"]
    assert keys(state="judged") == ["n2#1"]
    assert keys(state="open") == []
    assert keys(state="resolved") == []
    assert keys(state="superseded") == []
    assert client.get(f"/api/claims/{stored[0]['id']}").json()["state"] == "not_a_defect"
    assert client.get(f"/api/claims/{stored[1]['id']}").json()["state"] == "judged"
    assert client.get(f"/api/taxonomies/{T}/claims", params={"state": "nope"}).status_code == 422


def test_lists_default_to_the_claims_needing_attention(client):
    a, b, c, d = client.post(
        f"/api/taxonomies/{T}/claims", json=body("n#1", "n#2", "n#3", "n#4")
    ).json()
    client.put(f"/api/claims/{b['id']}/verdict", json={"validity": "real_defect"})
    client.put(f"/api/claims/{c['id']}/verdict", json={"validity": "out_of_scope"})
    client.post(  # a new wording supersedes the judged claim
        f"/api/taxonomies/{T}/claims", json=body("n#2", text="A different point")
    )

    def listed(**params):
        response = client.get(f"/api/taxonomies/{T}/claims", params=params).json()
        assert response["total"] == len(response["items"])
        return [(x["key"], x["state"]) for x in response["items"]]

    needing = listed()
    assert needing == [("n#1", "open"), ("n#4", "open"), ("n#2", "open")]
    assert sorted(listed(state="all")) == sorted(
        [
            ("n#1", "open"),
            ("n#2", "superseded"),
            ("n#2", "open"),
            ("n#3", "not_a_defect"),
            ("n#4", "open"),
        ]
    )
    assert listed(state="needs_attention") == needing
    assert listed(state="superseded") == [("n#2", "superseded")]


def test_a_verdict_changed_or_cleared_keeps_the_earlier_one(client):
    claim_id = client.post(f"/api/taxonomies/{T}/claims", json=body("n#1")).json()[0]["id"]
    client.put(f"/api/claims/{claim_id}/verdict", json={"validity": "real_defect"})
    client.put(
        f"/api/claims/{claim_id}/verdict",
        json={"validity": "works_as_designed", "rationale": "Intended"},
    )
    cleared = client.delete(f"/api/claims/{claim_id}/verdict").json()

    assert cleared["verdict"] is None and cleared["state"] == "open"
    history = [(e["validity"], e["adjudicated_by"]) for e in cleared["verdict_history"]]
    assert history == [("real_defect", "user"), ("works_as_designed", "user"), (None, "user")]
    assert cleared["verdict_history"][1]["rationale"] == "Intended"


def test_the_export_carries_states_history_and_supersession(client):
    first, second = client.post(f"/api/taxonomies/{T}/claims", json=body("n#1", "n#2")).json()
    client.put(f"/api/claims/{first['id']}/verdict", json={"validity": "real_defect"})
    client.put(f"/api/claims/{first['id']}/verdict", json={"validity": "judgment_call"})
    client.post(f"/api/taxonomies/{T}/claims", json=body("n#1", text="Reworded"))

    def exported(**params):
        response = client.get(f"/api/taxonomies/{T}/claims/export", params=params)
        return [json.loads(line) for line in response.text.splitlines()]

    lines = exported()
    assert sorted((x["key"], x["state"]) for x in lines) == [
        ("n#1", "open"),
        ("n#1", "superseded"),
        ("n#2", "open"),
    ]
    old = next(x for x in lines if x["state"] == "superseded")
    assert old["id"] == first["id"] and old["superseded_at"]
    assert [e["validity"] for e in old["verdict_history"]] == ["real_defect", "judgment_call"]
    assert [x["key"] for x in exported(state="superseded")] == ["n#1"]


def test_verdict_set_and_clear(client):
    claim_id = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1")).json()[0]["id"]

    judged = client.put(
        f"/api/claims/{claim_id}/verdict",
        json={"validity": "works_as_designed", "severity": 0, "rationale": "Intended"},
    )
    assert judged.status_code == 200, judged.text
    verdict = judged.json()["verdict"]
    assert verdict["validity"] == "works_as_designed"
    assert verdict["adjudicated_by"] == "user"
    assert verdict["adjudicated_at"]
    assert (
        client.get(
            f"/api/taxonomies/{T}/claims", params={"has_verdict": "true", "state": "all"}
        ).json()["total"]
        == 1
    )

    cleared = client.delete(f"/api/claims/{claim_id}/verdict")
    assert cleared.json()["verdict"] is None


def test_errors(client):
    assert client.get("/api/taxonomies/nope/claims").status_code == 404
    assert client.post("/api/taxonomies/nope/claims", json=body("n1#1")).status_code == 404
    assert client.get("/api/claims/nope").status_code == 404
    assert (
        client.put("/api/claims/nope/verdict", json={"validity": "real_defect"}).status_code == 404
    )
    assert client.post(f"/api/taxonomies/{T}/claims", json={"claims": []}).status_code == 422
    repeated = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1", "n1#1"))
    assert repeated.status_code == 422
    assert "n1#1" in repeated.json()["detail"]
    unknown_subject = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1", subject_id="x"))
    assert unknown_subject.status_code == 422
    assert "n1#1" in unknown_subject.json()["detail"]
    bad_score = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1")).json()[0]["id"]
    assert (
        client.put(
            f"/api/claims/{bad_score}/verdict", json={"validity": "real_defect", "severity": 5}
        ).status_code
        == 422
    )


def test_an_export_submitted_again_changes_nothing(client):
    stored = client.post(f"/api/taxonomies/{T}/claims", json=body("n1#1", "n1#2")).json()
    client.put(f"/api/claims/{stored[0]['id']}/verdict", json={"validity": "real_defect"})
    exported = [
        json.loads(line)
        for line in client.get(f"/api/taxonomies/{T}/claims/export").text.splitlines()
    ]

    again = client.post(f"/api/taxonomies/{T}/claims", json={"claims": exported})

    assert again.status_code == 200, again.text
    content = ("id", "key", "text", "note_ref", "note_source", "affected_ids", "created_at")
    assert [{k: c[k] for k in content} for c in again.json()] == [
        {k: c[k] for k in content} for c in exported
    ]
    assert again.json()[0]["verdict"]["validity"] == "real_defect"


def test_categories_are_the_triage_runs_configured_ones(client, service):
    triaged, untriaged = client.post(
        f"/api/taxonomies/{T}/claims", json=body("n1#1", "n1#2")
    ).json()
    service.save_triage(
        triaged["id"],
        ClaimTriage(
            validity="real_defect",
            model="clef",
            category="naming",
            category_probabilities={"naming": 1.0},
            run_id=RUN.id,
        ),
    )

    for claim in (triaged, untriaged):
        response = client.get(f"/api/claims/{claim['id']}/categories")
        assert response.status_code == 200, response.text
        assert response.json()["categories"] == CLIENT_CATEGORIES
        assert list(response.json()["categories"]) == ["typing", "naming"]
    assert client.get("/api/claims/nope/categories").status_code == 404
