"""
Route tests (#1780): advocates, taxonomy panels and advocates' opinions over
REST, on real SQLite. Advocates are created, edited (each edit a new version),
retired (off every panel); a taxonomy's panel is set and read; asking the
advocates starts an advocate_review run in the background; a proposal's
opinions come back by operation, stale ones marked.
"""

from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory
from adapters.web.advocate_routes import router
from domain.versioning.claims import Claim, ClaimVerdict, NoteSource, Validity
from domain.advocacy.opinions import StaleReason
from domain.pipelines.entities import AdvocateReviewRun, PipelineType
from tests.integration.test_advocate_opinions import (  # noqa: F401 - fixtures
    World,
    session_factory,
)


class FakeRunExecutor:
    """Stores what it was asked to run, as BackgroundRunExecutor.submit would."""

    def __init__(self) -> None:
        self.submitted: list[tuple[Any, ...]] = []

    def submit(self, pipeline_type, implementation_id, configuration_ref, input_data):
        self.submitted.append((pipeline_type, implementation_id, configuration_ref, input_data))
        return AdvocateReviewRun(
            batch_run_id="batch-1",
            implementation_id="default",
            configuration_ref="default",
            configuration_slug="default",
            input_summary={"proposal_id": input_data["proposal_id"]},
        )


@pytest.fixture()
def world(session_factory):  # noqa: F811
    return World(session_factory)


@pytest.fixture()
def executor():
    return FakeRunExecutor()


@pytest.fixture()
def client(world, executor):
    app = FastAPI()
    app.include_router(router)
    app.state.advocate_service = world.advocates
    app.state.opinion_service = world.opinions
    app.state.proposal_service = world.proposals
    app.state.run_executor = executor
    return TestClient(app)


NEWCOMER = {
    "name": "Newcomer",
    "constituent": "someone reading the taxonomy for the first time",
    "perspective": "Wants plain definitions.",
}


# ------------------------------------------------------------------ advocates


def test_create_get_and_list_an_advocate(client, world):
    response = client.post("/api/advocates", json=NEWCOMER)
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["version"] == 1
    assert created["retired"] is False
    assert created["configuration_ref"] is None
    assert created["stated_bar"] is None
    assert len(created["digest"]) == 12

    assert client.get(f"/api/advocates/{created['id']}").json() == created
    listed = client.get("/api/advocates").json()
    assert listed["total"] == 2
    assert [a["name"] for a in listed["items"]] == ["Newcomer", "Senior Ontologist"]


def test_a_taken_name_or_an_empty_field_is_refused(client):
    assert client.post("/api/advocates", json=NEWCOMER).status_code == 201
    assert client.post("/api/advocates", json=NEWCOMER).status_code == 409
    blank = client.post("/api/advocates", json={**NEWCOMER, "name": "Other", "perspective": " "})
    assert blank.status_code == 422
    assert client.post("/api/advocates", json={"name": "No persona"}).status_code == 422


def test_an_edit_bumps_the_version_and_only_changes_what_is_sent(client, world):
    advocate_id = world.ontologist.id
    response = client.patch(
        f"/api/advocates/{advocate_id}",
        json={"perspective": "Cares about class boundaries and names.", "configuration_ref": "x"},
    )
    assert response.status_code == 200, response.text
    edited = response.json()
    assert edited["version"] == 2
    assert edited["name"] == "Senior Ontologist"
    assert edited["configuration_ref"] == "x"
    assert edited["digest"] != world.ontologist.digest

    # Nothing changes: no new version
    same = client.patch(f"/api/advocates/{advocate_id}", json={"configuration_ref": "x"})
    assert same.json()["version"] == 2
    # configuration_ref sent as null goes back to the default
    cleared = client.patch(f"/api/advocates/{advocate_id}", json={"configuration_ref": None})
    assert cleared.json()["configuration_ref"] is None
    assert cleared.json()["version"] == 3
    assert [v.version for v in world.advocate_repo.list_versions(advocate_id)] == [1, 2, 3]


def test_an_advocate_shows_its_hit_rate_per_persona_version(client, world):
    claims = SQLiteClaimRepository(SharedSessionFactory(world.session_factory))
    proposal = world.propose()
    url = f"/api/advocates/{world.ontologist.id}"

    nothing = client.get(url).json()
    assert nothing["hit_rate"]["judged"] == 0 and nothing["hit_rate"]["rate"] is None
    assert nothing["version_hit_rates"] == []

    for seq, validity in ((1, Validity.REAL_DEFECT), (2, Validity.JUDGMENT_CALL)):
        opinion = world.give(proposal, seq=seq, stance="oppose")
        claim = Claim(
            taxonomy_id=world.taxonomy.id,
            key=f"opinion:{opinion.id}#1",
            text="A concern.",
            note_ref=f"opinion:{opinion.id}",
            note_source=NoteSource.AGENT,
            note_agent="Senior Ontologist v1",
        )
        claims.upsert([claim])
        claims.set_verdict(claim.id, ClaimVerdict(validity=validity, adjudicated_by="user"))

    judged = client.get(url).json()
    assert judged["hit_rate"] == {
        "judged": 2,
        "real_defect": 1,
        "works_as_designed": 0,
        "judgment_call": 1,
        "out_of_scope": 0,
        "rate": 0.5,
    }
    assert [(v["version"], v["judged"], v["rate"]) for v in judged["version_hit_rates"]] == [
        (1, 2, 0.5)
    ]
    # The list, the panel and an edit carry it too; the edit's new version has none yet
    listed = {a["id"]: a for a in client.get("/api/advocates").json()["items"]}
    assert listed[world.ontologist.id]["hit_rate"] == judged["hit_rate"]
    edited = client.patch(url, json={"perspective": "Cares about names."}).json()
    assert edited["version"] == 2 and edited["hit_rate"] == judged["hit_rate"]
    assert [v["version"] for v in edited["version_hit_rates"]] == [1]


def test_a_stated_bar_is_given_edited_and_cleared(client, world):
    bar = "Oppose a definition that is circular; a vague one is a concern."
    created = client.post("/api/advocates", json={**NEWCOMER, "stated_bar": bar}).json()
    assert created["stated_bar"] == bar
    assert client.get(f"/api/advocates/{created['id']}").json()["stated_bar"] == bar
    url = f"/api/advocates/{created['id']}"

    # Leaving it out of an edit keeps it
    renamed = client.patch(url, json={"constituent": "a first-time reader"}).json()
    assert (renamed["stated_bar"], renamed["version"]) == (bar, 2)
    edited = client.patch(url, json={"stated_bar": "Oppose jargon."}).json()
    assert (edited["stated_bar"], edited["version"]) == ("Oppose jargon.", 3)
    assert edited["digest"] != renamed["digest"]

    # Sent as null, or empty, it is cleared
    cleared = client.patch(url, json={"stated_bar": None}).json()
    assert (cleared["stated_bar"], cleared["version"]) == (None, 4)
    client.patch(url, json={"stated_bar": "Oppose jargon."})
    emptied = client.patch(url, json={"stated_bar": ""}).json()
    assert (emptied["stated_bar"], emptied["version"]) == (None, 6)
    assert [v.stated_bar for v in world.advocate_repo.list_versions(created["id"])] == [
        bar,
        bar,
        "Oppose jargon.",
        None,
        "Oppose jargon.",
        None,
    ]


def test_retire_takes_an_advocate_off_every_panel_and_keeps_it(client, world):
    advocate_id = world.ontologist.id
    client.put(
        f"/api/taxonomies/{world.taxonomy.id}/advocates", json={"advocate_ids": [advocate_id]}
    )

    response = client.delete(f"/api/advocates/{advocate_id}")
    assert response.status_code == 200, response.text
    assert response.json()["retired"] is True
    assert response.json()["retired_at"] is not None
    assert client.get(f"/api/taxonomies/{world.taxonomy.id}/advocates").json()["advocates"] == []
    assert client.get("/api/advocates").json()["total"] == 0
    assert client.get("/api/advocates?include_retired=true").json()["total"] == 1
    # Retiring again changes nothing; a retired advocate can't be edited
    assert client.delete(f"/api/advocates/{advocate_id}").status_code == 200
    assert client.patch(f"/api/advocates/{advocate_id}", json={"name": "Back"}).status_code == 409


def test_a_missing_advocate_is_404(client):
    assert client.get("/api/advocates/nope").status_code == 404
    assert client.patch("/api/advocates/nope", json={"name": "X"}).status_code == 404
    assert client.delete("/api/advocates/nope").status_code == 404


# --------------------------------------------------------------------- panels


def test_set_and_read_a_panel(client, world):
    newcomer = client.post("/api/advocates", json=NEWCOMER).json()
    path = f"/api/taxonomies/{world.taxonomy.id}/advocates"
    assert client.get(path).json() == {"taxonomy_id": world.taxonomy.id, "advocates": []}

    response = client.put(
        path, json={"advocate_ids": [world.ontologist.id, newcomer["id"], newcomer["id"]]}
    )
    assert response.status_code == 200, response.text
    assert [a["name"] for a in response.json()["advocates"]] == ["Newcomer", "Senior Ontologist"]
    assert client.get(path).json() == response.json()

    cleared = client.put(path, json={"advocate_ids": []})
    assert cleared.json()["advocates"] == []


def test_a_panel_refuses_unknown_and_retired_advocates_and_unknown_taxonomies(client, world):
    path = f"/api/taxonomies/{world.taxonomy.id}/advocates"
    assert client.put(path, json={"advocate_ids": ["nope"]}).status_code == 422
    assert client.put(path, json={}).status_code == 422  # the whole panel, not a patch
    client.delete(f"/api/advocates/{world.ontologist.id}")
    assert client.put(path, json={"advocate_ids": [world.ontologist.id]}).status_code == 409
    assert client.get("/api/taxonomies/nope/advocates").status_code == 404
    assert (
        client.put("/api/taxonomies/nope/advocates", json={"advocate_ids": []}).status_code == 404
    )


# ------------------------------------------------------------------- opinions


def test_asking_the_panel_starts_a_run(client, world, executor):
    proposal = world.propose()
    world.advocates.set_panel(world.taxonomy.id, [world.ontologist.id])

    response = client.post(f"/api/proposals/{proposal.id}/opinions/runs")
    assert response.status_code == 202, response.text
    assert response.json()["pipeline_type"] == "advocate_review"
    assert response.json()["status"] == "pending"
    assert executor.submitted == [
        (PipelineType.ADVOCATE_REVIEW, None, None, {"proposal_id": proposal.id})
    ]


def test_asking_named_advocates_about_named_operations(client, world, executor):
    proposal = world.propose()
    response = client.post(
        f"/api/proposals/{proposal.id}/opinions/runs",
        json={"advocate_ids": [world.ontologist.id, world.ontologist.id], "seqs": [2, 2]},
    )
    assert response.status_code == 202, response.text
    _, _, _, input_data = executor.submitted[0]
    assert input_data == {
        "proposal_id": proposal.id,
        "advocate_ids": [world.ontologist.id],
        "seqs": [2],
    }


def test_asking_can_end_the_run_with_claims(client, world, executor):
    proposal = world.propose()
    world.advocates.set_panel(world.taxonomy.id, [world.ontologist.id])
    response = client.post(f"/api/proposals/{proposal.id}/opinions/runs", json={"claims": "triage"})
    assert response.status_code == 202, response.text
    assert executor.submitted[0][3] == {"proposal_id": proposal.id, "claims": "triage"}
    refused = client.post(f"/api/proposals/{proposal.id}/opinions/runs", json={"claims": "all"})
    assert refused.status_code == 422


def test_asking_nobody_is_refused_before_a_run_starts(client, world, executor):
    proposal = world.propose()
    path = f"/api/proposals/{proposal.id}/opinions/runs"
    empty_panel = client.post(path)
    assert empty_panel.status_code == 422
    assert "panel has no advocates" in empty_panel.json()["detail"]
    assert client.post(path, json={"advocate_ids": ["nope"]}).status_code == 422
    assert client.post(path, json={"advocate_ids": []}).status_code == 422
    world.advocates.retire(world.ontologist.id)
    assert client.post(path, json={"advocate_ids": [world.ontologist.id]}).status_code == 422
    assert client.post("/api/proposals/nope/opinions/runs").status_code == 404
    assert executor.submitted == []


def test_asking_without_background_runs_is_503(client, world):
    proposal = world.propose()
    world.advocates.set_panel(world.taxonomy.id, [world.ontologist.id])
    client.app.state.run_executor = None
    assert client.post(f"/api/proposals/{proposal.id}/opinions/runs").status_code == 503


def test_opinions_come_back_by_operation_with_stale_ones_marked(client, world):
    proposal = world.propose()
    world.give(proposal, seq=2)
    world.give(proposal, seq=1, stance="concern")
    world.give(proposal)  # on the whole proposal

    world.proposals.amend(proposal.id, replace=[world.describe(1, world.actor, "One who acts.")])

    response = client.get(f"/api/proposals/{proposal.id}/opinions")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["proposal_id"] == proposal.id
    assert body["total"] == 3
    assert body["stale"] == 2
    assert [g["seq"] for g in body["operations"]] == [1, 2]

    (first,) = body["operations"][0]["opinions"]
    assert first["stance"] == "concern"
    assert first["advocate_name"] == "Senior Ontologist"
    assert first["advocate_version"] == 1
    assert first["cited_ids"] == [world.actor.id]
    assert first["stale"] is True
    assert first["stale_reasons"] == [StaleReason.OPERATION_AMENDED.value]
    (second,) = body["operations"][1]["opinions"]
    assert second["stale"] is False
    assert second["stale_reasons"] == []
    (whole,) = body["proposal"]
    assert whole["seq"] is None and whole["operation_id"] is None
    assert whole["stale_reasons"] == [StaleReason.PROPOSAL_CHANGED.value]


def test_one_operations_opinions_and_missing_ones(client, world):
    proposal = world.propose()
    world.give(proposal, seq=1)
    world.give(proposal, seq=2)

    only = client.get(f"/api/proposals/{proposal.id}/opinions?seq=2").json()
    assert only["total"] == 1
    assert [g["seq"] for g in only["operations"]] == [2]
    assert client.get(f"/api/proposals/{proposal.id}/opinions?seq=9").status_code == 404
    assert client.get("/api/proposals/nope/opinions").status_code == 404
    empty = client.get(f"/api/proposals/{world.propose().id}/opinions").json()
    assert empty == {
        "proposal_id": empty["proposal_id"],
        "proposal": [],
        "operations": [],
        "total": 0,
        "stale": 0,
    }


def test_editing_an_advocate_marks_its_opinions_stale(client, world):
    proposal = world.propose()
    world.give(proposal, seq=1)
    client.patch(f"/api/advocates/{world.ontologist.id}", json={"name": "Lead Ontologist"})

    (opinion,) = client.get(f"/api/proposals/{proposal.id}/opinions").json()["operations"][0][
        "opinions"
    ]
    assert opinion["advocate_name"] == "Lead Ontologist"
    assert opinion["stale_reasons"] == [StaleReason.ADVOCATE_EDITED.value]
