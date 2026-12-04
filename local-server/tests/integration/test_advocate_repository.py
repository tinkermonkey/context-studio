"""
Integration tests (#1777): SQLiteAdvocateRepository and AdvocateService over
real SQLite. Advocates round-trip with their version and digest, names are
unique, panels are per taxonomy and go with their taxonomy, and retiring an
advocate takes it off every panel.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.advocate_repo import SQLiteAdvocateRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.advocacy.entities import Advocate
from domain.advocacy.exceptions import DuplicateAdvocateError
from domain.advocacy.services import AdvocateService
from domain.ontology.entities import Taxonomy
from domain.ontology.exceptions import EntityNotFoundError


@pytest.fixture
def session_factory(tmp_path):
    # tests/conftest.py turns foreign keys on for every engine
    engine = create_engine(f"sqlite:///{tmp_path / 'local.db'}")
    Base.metadata.create_all(engine)
    return SharedSessionFactory(sessionmaker(bind=engine))


@pytest.fixture
def ontology(session_factory):
    ontology = SQLiteOntologyRepository(session_factory)
    ontology.save_taxonomy(Taxonomy(id="dr", identifier="dr_spec", title="DR spec"))
    ontology.save_taxonomy(Taxonomy(id="c4", identifier="c4", title="C4"))
    return ontology


@pytest.fixture
def repo(session_factory, ontology):
    return SQLiteAdvocateRepository(session_factory)


@pytest.fixture
def service(repo, ontology, session_factory):
    return AdvocateService(repo, ontology, SqliteTransactionScope(session_factory))


def _advocate(id="a1", name="Senior Ontologist", **fields):
    return Advocate(
        id=id,
        name=name,
        constituent=fields.pop("constituent", "the maintainers"),
        perspective=fields.pop("perspective", "Cares about **class boundaries**."),
        **fields,
    )


def test_an_advocate_round_trips(repo):
    advocate = _advocate(configuration_ref="strict")
    saved = repo.save(advocate)
    assert saved == advocate
    assert repo.get("a1") == advocate
    assert repo.get("a1").digest == advocate.digest
    assert repo.get("nobody") is None


def test_an_edit_round_trips_with_its_version_and_digest(repo):
    advocate = repo.save(_advocate())
    first_digest = advocate.digest
    advocate.edit(perspective="Cares about definitions.")
    saved = repo.save(advocate)
    assert saved.version == 2
    assert saved.digest != first_digest
    assert saved.updated_at == advocate.updated_at
    assert saved.created_at == advocate.created_at


def test_a_stated_bar_round_trips_and_is_kept_with_its_version(repo):
    advocate = repo.save(_advocate())
    assert advocate.stated_bar is None
    advocate.edit(stated_bar="Oppose an overlap between **siblings**.")
    saved = repo.save(advocate)
    assert saved.stated_bar == "Oppose an overlap between **siblings**."
    assert repo.get("a1").digest == advocate.digest
    advocate.edit(clear_stated_bar=True)
    repo.save(advocate)
    versions = repo.list_versions("a1")
    assert [v.stated_bar for v in versions] == [
        None,
        "Oppose an overlap between **siblings**.",
        None,
    ]
    assert [v.digest for v in versions][0] == versions[2].digest
    assert repo.get_version("a1", 2).digest == saved.digest


def test_names_are_unique_retired_advocates_included(repo):
    repo.save(_advocate())
    with pytest.raises(DuplicateAdvocateError):
        repo.save(_advocate(id="a2"))
    retired = _advocate(id="a3", name="Old")
    retired.retire()
    repo.save(retired)
    with pytest.raises(DuplicateAdvocateError):
        repo.save(_advocate(id="a4", name="Old"))


def test_list_leaves_out_retired_advocates_unless_asked(repo):
    repo.save(_advocate(id="a1", name="B"))
    repo.save(_advocate(id="a2", name="A"))
    retired = _advocate(id="a3", name="C")
    retired.retire()
    repo.save(retired)
    assert [a.id for a in repo.list_advocates()] == ["a2", "a1"]
    assert [a.id for a in repo.list_advocates(include_retired=True)] == ["a2", "a1", "a3"]


def test_panels_are_per_taxonomy_and_replaced_whole(repo):
    repo.save(_advocate(id="a1", name="B"))
    repo.save(_advocate(id="a2", name="A"))
    repo.set_panel("dr", ["a1", "a2", "a1"])
    repo.set_panel("c4", ["a1"])
    assert [a.id for a in repo.get_panel("dr")] == ["a2", "a1"]
    repo.set_panel("dr", ["a2"])
    assert [a.id for a in repo.get_panel("dr")] == ["a2"]
    assert [a.id for a in repo.get_panel("c4")] == ["a1"]
    repo.set_panel("dr", [])
    assert repo.get_panel("dr") == []


def test_remove_from_panels_clears_every_seat(repo):
    repo.save(_advocate())
    repo.set_panel("dr", ["a1"])
    repo.set_panel("c4", ["a1"])
    repo.remove_from_panels("a1")
    assert repo.get_panel("dr") == [] and repo.get_panel("c4") == []
    assert repo.get("a1") is not None


def test_a_panel_goes_with_its_taxonomy(repo, ontology):
    repo.save(_advocate())
    repo.set_panel("c4", ["a1"])
    ontology.delete_taxonomy("c4")
    assert repo.get_panel("c4") == []
    assert repo.get("a1") is not None


def test_the_service_retires_an_advocate_off_every_panel(service):
    ontologist = service.create("Senior Ontologist", "the maintainers", "Boundaries.")
    newcomer = service.create("Newcomer", "a newcomer", "Plain words.")
    service.set_panel("dr", [ontologist.id, newcomer.id])
    service.set_panel("c4", [ontologist.id])

    retired = service.retire(ontologist.id)

    assert retired.retired_at is not None
    assert retired.version == 1
    assert [a.id for a in service.get_panel("dr")] == [newcomer.id]
    assert service.get_panel("c4") == []
    assert service.get(ontologist.id).retired


def test_the_service_refuses_a_panel_on_a_node_that_is_not_a_taxonomy(service, ontology):
    advocate = service.create("Senior Ontologist", "the maintainers", "Boundaries.")
    with pytest.raises(EntityNotFoundError):
        service.set_panel("missing", [advocate.id])


def test_a_retire_that_fails_leaves_the_advocate_in_service_and_seated(service, repo, monkeypatch):
    advocate = service.create("Senior Ontologist", "the maintainers", "Boundaries.")
    service.set_panel("dr", [advocate.id])

    def fail(_):
        raise RuntimeError("disk full")

    monkeypatch.setattr(repo, "remove_from_panels", fail)
    with pytest.raises(RuntimeError):
        service.retire(advocate.id)

    assert not service.get(advocate.id).retired
    assert [a.id for a in service.get_panel("dr")] == [advocate.id]
