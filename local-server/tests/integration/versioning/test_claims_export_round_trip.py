"""
A taxonomy's claims exported (superseded ones included) and submitted to a fresh
workspace come back in the same states with the same verdict history (#2028).
"""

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
from domain.ontology.entities import Taxonomy
from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimService,
    ClaimStateFilter,
    ClaimVerdict,
    NoteSource,
    Validity,
)


def workspace(tmpdir: str, name: str, taxonomy_id: str):
    engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / name}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    ontology = SQLiteOntologyRepository(session_factory=factory)
    ontology.save_taxonomy(Taxonomy(id=taxonomy_id, identifier="dr", title="DR"))
    return ClaimService(SQLiteClaimRepository(factory), ontology), ontology, engine


def claim(taxonomy_id: str, key: str, text: str, note_ref: str = "n1") -> Claim:
    return Claim(
        taxonomy_id=taxonomy_id,
        key=key,
        text=text,
        note_ref=note_ref,
        note_source=NoteSource.MAINTAINER,
        note_text="The note, stored once",
    )


@pytest.fixture()
def source():
    with tempfile.TemporaryDirectory() as tmpdir:
        service, _, engine = workspace(tmpdir, "source.db", "tax-source")
        yield service
        engine.dispose()


@pytest.fixture()
def target():
    with tempfile.TemporaryDirectory() as tmpdir:
        service, ontology, engine = workspace(tmpdir, "target.db", "tax-target")
        yield service, ontology
        engine.dispose()


def seeded(service: ClaimService) -> None:
    """One claim of each state the file carries, with a verdict changed and one cleared."""
    t = "tax-source"
    service.submit(
        t,
        [
            claim(t, "n1#1", "Open"),
            claim(t, "n1#2", "Judged, then changed"),
            claim(t, "n1#3", "Not a defect"),
            claim(t, "n1#4", "Judged, then cleared"),
            claim(t, "n1#5", "Judged, then reworded"),
        ],
    )
    by_key = {c.key: c for c in service.list_claims(ClaimFilter(taxonomy_id=t))}
    service.set_verdict(
        by_key["n1#2"].id, ClaimVerdict(validity=Validity.WORKS_AS_DESIGNED, adjudicated_by="user")
    )
    service.set_verdict(
        by_key["n1#2"].id,
        ClaimVerdict(
            validity=Validity.REAL_DEFECT, adjudicated_by="user", rationale="On reflection"
        ),
    )
    service.set_verdict(
        by_key["n1#3"].id, ClaimVerdict(validity=Validity.JUDGMENT_CALL, adjudicated_by="user")
    )
    service.set_verdict(
        by_key["n1#4"].id, ClaimVerdict(validity=Validity.REAL_DEFECT, adjudicated_by="user")
    )
    service.clear_verdict(by_key["n1#4"].id, "user")
    service.set_verdict(
        by_key["n1#5"].id, ClaimVerdict(validity=Validity.REAL_DEFECT, adjudicated_by="user")
    )
    # The judged claim's wording changes: the old one stays, superseded
    service.submit(t, [claim(t, "n1#5", "Reworded")])


def shape(service: ClaimService, taxonomy_id: str) -> list[tuple]:
    claims = service.list_claims(
        ClaimFilter(taxonomy_id=taxonomy_id, states=ClaimStateFilter.ALL.states())
    )
    return sorted(
        (
            c.key,
            c.text,
            c.state.value,
            c.superseded_at,
            [
                (e.validity, e.adjudicated_by, e.rationale, e.adjudicated_at)
                for e in c.verdict_history
            ],
        )
        for c in claims
    )


def api(service: ClaimService) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.state.claim_service = service
    return TestClient(app)


def export_lines(service: ClaimService) -> list[dict]:
    response = api(service).get("/api/taxonomies/tax-source/claims/export")
    assert response.status_code == 200, response.text
    return [json.loads(line) for line in response.text.splitlines()]


def submit(service: ClaimService, lines: list[dict]):
    return api(service).post("/api/taxonomies/tax-target/claims", json={"claims": lines})


def test_an_export_submitted_to_a_fresh_workspace_keeps_states_and_verdict_history(source, target):
    seeded(source)
    target_service, _ = target
    exported = shape(source, "tax-source")
    assert {row[2] for row in exported} == {
        "open",
        "judged",
        "not_a_defect",
        "superseded",
    }

    response = submit(target_service, export_lines(source))

    assert response.status_code == 200, response.text
    assert len(response.json()) == len(exported)
    imported = shape(target_service, "tax-target")
    assert imported == exported
    # The cleared verdict's history ends with who cleared it
    cleared = next(row for row in imported if row[0] == "n1#4")
    assert [entry[0] for entry in cleared[4]] == [Validity.REAL_DEFECT, None]
    # The superseded line sits beside the current one under the same key
    assert {row[2] for row in imported if row[0] == "n1#5"} == {"superseded", "open"}


def test_submitting_the_export_again_changes_nothing(source, target):
    seeded(source)
    target_service, _ = target
    lines = export_lines(source)
    assert submit(target_service, lines).status_code == 200
    first = shape(target_service, "tax-target")

    assert submit(target_service, lines).status_code == 200

    assert shape(target_service, "tax-target") == first
