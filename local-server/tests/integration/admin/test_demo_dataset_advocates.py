"""
Integration tests (#1786, #1938): demo datasets load the DR spec taxonomy from
its bundles and seat the starter advocates on the panels of the taxonomies they
load, on real SQLite.

- the dr-spec dataset imports c4 then dr_spec through the bundle importer, every
  operation applied, and seats all five starter advocates on dr_spec's panel and
  the Senior Ontologist on c4's
- the software-architecture dataset seats the Senior Ontologist
- a fresh workspace has no advocates; loading twice changes nothing; a reload
  never undoes a person's edits to an advocate or a panel, and seats no retired one
- a load with a broken file is refused as malformed: a missing starter before
  anything is written, a bundle that doesn't validate without its taxonomy
"""

import json
import os
import shutil
import sys
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

from adapters.demo import CanonDemoDatasetLoader
from adapters.persistence.sqlite.advocate_repo import SQLiteAdvocateRepository
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from adapters.web.admin_routes import router
from domain.admin.demo_dataset_service import LoadDemoDataset
from domain.admin.value_objects import DemoDatasetAudience
from domain.admin.exceptions import (
    DemoDatasetAlreadyLoadedError,
    DemoDatasetMalformedError,
    DemoDatasetNotFoundError,
)
from domain.advocacy.services import AdvocateService
from domain.versioning.proposals import OperationStatus, ProposalFilter
from scripts.import_bundle import build_bundle_importer
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.integration.interchange.test_bundle import _workspace

DATAFILES = Path(__file__).resolve().parents[3] / "datafiles"
STARTERS = (
    "Senior Ontologist",
    "Senior Product Manager",
    "Senior Quality Assurance Engineer",
    "Senior Software Architect",
    "Senior Software Engineer",
)


class World:
    """A workspace on one shared session factory, as app.py wires it."""

    def __init__(self, path: Path, datafiles: Path = DATAFILES) -> None:
        self.factory = _workspace(path)
        shared = SharedSessionFactory(self.factory)
        self.repo = SQLiteOntologyRepository(shared)
        self.importer = build_bundle_importer(shared, FakeEmbeddingService())
        scope = SqliteTransactionScope(shared)
        self.advocates = AdvocateService(SQLiteAdvocateRepository(shared), self.repo, scope)
        self.proposals = SQLiteChangeProposalRepository(shared)
        self.service = LoadDemoDataset(
            loader=CanonDemoDatasetLoader(
                canon_root=datafiles / "canon",
                ontology_repo=self.repo,
                bundle_root=datafiles,
                bundle_importer=self.importer,
                advocates=self.advocates,
                advocates_file=datafiles / "starter_advocates.json",
                transaction_scope=scope,
            )
        )

    def taxonomy_id(self, identifier: str) -> str:
        taxonomy = self.repo.get_by_identifier(identifier)
        assert taxonomy is not None, identifier
        return taxonomy.id

    def panel(self, identifier: str) -> list[str]:
        return [a.name for a in self.advocates.get_panel(self.taxonomy_id(identifier))]

    def advocate(self, name: str):
        return next(
            a for a in self.advocates.list_advocates(include_retired=True) if a.name == name
        )


@pytest.fixture()
def world(tmp_path):
    w = World(tmp_path / "local.db")
    yield w
    w.factory.kw["bind"].dispose()


def test_starter_advocates_file_has_the_five_personas():
    data = json.loads((DATAFILES / "starter_advocates.json").read_text())
    assert sorted(a["name"] for a in data["advocates"]) == list(STARTERS)
    for advocate in data["advocates"]:
        assert advocate["constituent"].strip() and advocate["perspective"].strip()
        # Bars are set from experience, not shipped (#1960)
        assert "stated_bar" not in advocate


def test_dr_spec_dataset_is_listed_with_its_bundles(world):
    listed = {d.name: d for d in world.service.list_available()}
    assert {"software-architecture", "dr-spec"} <= listed.keys()
    dr = listed["dr-spec"]
    assert dr.taxonomy_count == 2
    assert dr.class_count == 198 + 5
    assert dr.paper_count == 0
    # Developer-only: the first run doesn't offer it (#1939)
    assert dr.audience is DemoDatasetAudience.DEVELOPERS


def test_a_fresh_workspace_has_no_advocates(world):
    assert world.advocates.list_advocates(include_retired=True) == []


def test_loading_dr_spec_imports_the_taxonomy_whole_and_seats_the_starters(world):
    result = world.service.execute("dr-spec")

    assert result.taxonomies == 2
    assert result.classes == 198 + 5
    assert result.concept_schemes == 14
    assert result.property_definitions == 1092 + 1
    assert result.advocates == 5
    # Every operation of both imports applied, breaking ones (required attributes) too
    proposals = world.proposals.list_proposals(ProposalFilter())
    assert len(proposals) == 2
    for proposal in proposals:
        assert {o.status for o in proposal.operations} == {OperationStatus.APPLIED}
    # The panels the dataset names; the Ontologist joins every taxonomy it loads
    assert world.panel("dr_spec") == list(STARTERS)
    assert world.panel("c4") == ["Senior Ontologist"]
    assert all(a.stated_bar is None for a in world.advocates.list_advocates())
    # Loading it again plans nothing for an import: the same taxonomy an import makes
    for file in ("c4.bundle.json", "dr_spec.bundle.json"):
        bundle = json.loads((DATAFILES / file).read_text())
        assert world.importer.import_bundle(bundle, dry_run=True).plan.operations == []


def test_loading_twice_changes_nothing(world):
    world.service.execute("dr-spec")
    before = (
        len(world.proposals.list_proposals(ProposalFilter())),
        world.advocates.list_advocates(),
    )

    with pytest.raises(DemoDatasetAlreadyLoadedError):
        world.service.execute("dr-spec")

    assert (
        len(world.proposals.list_proposals(ProposalFilter())),
        world.advocates.list_advocates(),
    ) == before


def test_a_load_keeps_a_persons_edits_and_seats_no_retired_advocate(world):
    world.service.execute("dr-spec")
    ontologist = world.advocate("Senior Ontologist")
    world.advocates.update(ontologist.id, perspective="Cares only about names.")
    engineer = world.advocate("Senior Software Engineer")
    world.advocates.set_panel(world.taxonomy_id("dr_spec"), [engineer.id])
    world.advocates.retire(world.advocate("Senior Product Manager").id)

    # Another dataset reuses the Ontologist as the person left it
    result = world.service.execute("software-architecture")
    assert result.advocates == 0
    assert world.panel("software_architecture") == ["Senior Ontologist"]
    assert world.advocate("Senior Ontologist").perspective == "Cares only about names."
    assert world.panel("dr_spec") == ["Senior Software Engineer"]
    assert world.advocate("Senior Product Manager").retired


def test_a_retired_ontologist_is_not_seated_or_remade(world):
    world.service.execute("dr-spec")
    world.advocates.retire(world.advocate("Senior Ontologist").id)

    world.service.execute("software-architecture")

    assert world.panel("software_architecture") == []
    names = [a.name for a in world.advocates.list_advocates(include_retired=True)]
    assert names.count("Senior Ontologist") == 1


def test_existing_taxonomies_are_left_alone_and_the_starters_still_load(world):
    for file in ("c4.bundle.json", "dr_spec.bundle.json"):
        bundle = json.loads((DATAFILES / file).read_text())
        world.importer.import_bundle(bundle, apply=True, file_name=file)
    proposals = len(world.proposals.list_proposals(ProposalFilter()))

    result = world.service.execute("dr-spec")

    assert (result.taxonomies, result.classes, result.advocates) == (0, 0, 5)
    assert len(world.proposals.list_proposals(ProposalFilter())) == proposals
    # Only the panels of taxonomies the load made are seated
    assert world.panel("dr_spec") == []


def _datafiles(tmp_path: Path) -> Path:
    """A copy of the datafiles to break."""
    datafiles = tmp_path / "datafiles"
    shutil.copytree(DATAFILES / "canon", datafiles / "canon")
    for file in ("c4.bundle.json", "dr_spec.bundle.json", "starter_advocates.json"):
        shutil.copy(DATAFILES / file, datafiles / file)
    return datafiles


def _edit(path: Path, change) -> None:
    data = json.loads(path.read_text())
    change(data)
    path.write_text(json.dumps(data))


def test_a_missing_starter_is_found_before_anything_is_written(tmp_path):
    datafiles = _datafiles(tmp_path)
    _edit(
        datafiles / "starter_advocates.json",
        lambda d: d.update(
            advocates=[a for a in d["advocates"] if a["name"] != "Senior Software Engineer"]
        ),
    )
    world = World(tmp_path / "local.db", datafiles)
    try:
        with pytest.raises(DemoDatasetMalformedError, match="Senior Software Engineer"):
            world.service.execute("dr-spec")
        assert world.repo.list_taxonomies() == []
        assert world.advocates.list_advocates(include_retired=True) == []
        assert world.proposals.list_proposals(ProposalFilter()) == []
        # A dataset that doesn't seat the missing one still loads
        world.service.execute("software-architecture")
    finally:
        world.factory.kw["bind"].dispose()


def test_a_starter_advocate_may_carry_a_stated_bar(tmp_path):
    datafiles = _datafiles(tmp_path)

    def give_bar(data):
        data["advocates"][0]["stated_bar"] = "Oppose an is-a that isn't."

    _edit(datafiles / "starter_advocates.json", give_bar)
    name = json.loads((datafiles / "starter_advocates.json").read_text())["advocates"][0]["name"]
    world = World(tmp_path / "local.db", datafiles)
    try:
        world.service.execute("dr-spec")
        assert world.advocate(name).stated_bar == "Oppose an is-a that isn't."
        others = [a for a in world.advocates.list_advocates() if a.name != name]
        assert others and all(a.stated_bar is None for a in others)
    finally:
        world.factory.kw["bind"].dispose()


def test_a_stated_bar_that_is_not_text_is_malformed(tmp_path):
    datafiles = _datafiles(tmp_path)
    _edit(
        datafiles / "starter_advocates.json",
        lambda d: d["advocates"][0].update(stated_bar=["not", "text"]),
    )
    world = World(tmp_path / "local.db", datafiles)
    try:
        with pytest.raises(DemoDatasetMalformedError, match="stated_bar"):
            world.service.execute("dr-spec")
    finally:
        world.factory.kw["bind"].dispose()


def test_a_bundle_that_does_not_validate_is_malformed_and_leaves_no_taxonomy(tmp_path):
    datafiles = _datafiles(tmp_path)
    # A class in a scheme the bundle doesn't have
    _edit(datafiles / "dr_spec.bundle.json", lambda d: d["classes"][0].update(scheme="nowhere"))
    world = World(tmp_path / "local.db", datafiles)
    try:
        with pytest.raises(DemoDatasetMalformedError):
            world.service.execute("dr-spec")
        assert world.repo.get_by_identifier("dr_spec") is None
        assert world.advocates.list_advocates(include_retired=True) == []
    finally:
        world.factory.kw["bind"].dispose()


def test_a_bundle_without_a_taxonomy_identifier_is_not_offered(tmp_path):
    datafiles = _datafiles(tmp_path)
    _edit(datafiles / "c4.bundle.json", lambda d: d["taxonomy"].pop("identifier"))
    world = World(tmp_path / "local.db", datafiles)
    try:
        assert "dr-spec" not in {d.name for d in world.service.list_available()}
        with pytest.raises(DemoDatasetNotFoundError):
            world.service.execute("dr-spec")
        assert world.repo.list_taxonomies() == []
    finally:
        world.factory.kw["bind"].dispose()


def test_the_route_reports_advocates_created(world):
    app = FastAPI()
    app.include_router(router)
    app.state.load_demo_dataset = world.service
    client = TestClient(app)

    response = client.post("/api/v1/admin/demo-datasets/software-architecture/load")

    assert response.status_code == 201, response.text
    assert response.json()["advocates"] == 1
    assert client.post("/api/v1/admin/demo-datasets/software-architecture/load").status_code == 409
