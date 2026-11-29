"""
Integration tests (#1751): SQLiteMappingRepository over real SQLite. Mappings
and rules round-trip, rules list in kind then position order, the references a
rule or a mapping's settings make are stored and found, and identifiers are
unique where they should be.
"""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.mapping_repo import SQLiteMappingRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.exceptions import DuplicateMappingError, MappingNotFoundError
from domain.mapping.value_objects import Curation
from domain.ontology.entities import Taxonomy
from domain.ontology.exceptions import EntityInUseError
from tests.unit.domain.mapping import c4_rules


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'local.db'}")

    @event.listens_for(engine, "connect")
    def _foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


@pytest.fixture
def repo(session_factory):
    ontology = SQLiteOntologyRepository(session_factory)
    ontology.save_taxonomy(Taxonomy(id="dr", identifier="dr_spec", title="DR spec"))
    ontology.save_taxonomy(Taxonomy(id="c4", identifier="c4", title="C4"))
    return SQLiteMappingRepository(session_factory)


@pytest.fixture
def mapping(repo):
    return repo.save_mapping(
        Mapping(
            id="m1",
            identifier="c4",
            title="DR spec as C4",
            source_taxonomy_id="dr",
            target_taxonomy_id="c4",
            settings=c4_rules.SETTINGS,
        )
    )


def _save_all(repo, mapping_id="m1"):
    positions: dict[str, int] = {}
    for n, (kind, identifier, params) in enumerate(c4_rules.all_rules()):
        position = positions.get(kind, 0)
        positions[kind] = position + 1
        repo.save_rule(
            MappingRule(
                id=f"r{n}",
                mapping_id=mapping_id,
                kind=kind,
                position=position,
                params=params,
                identifier=identifier,
            )
        )


def test_mapping_round_trips(repo, mapping):
    assert repo.get_mapping("m1") == mapping
    assert mapping.settings == c4_rules.SETTINGS
    assert [m.id for m in repo.list_mappings()] == ["m1"]
    assert [m.id for m in repo.list_mappings("c4")] == ["m1"]
    assert repo.list_mappings("elsewhere") == []


def test_identifier_is_unique_on_the_source_taxonomy(repo, mapping):
    with pytest.raises(DuplicateMappingError):
        repo.save_mapping(
            Mapping(
                id="m2",
                identifier="c4",
                title="Again",
                source_taxonomy_id="dr",
                target_taxonomy_id="c4",
            )
        )


def test_all_c4_rules_round_trip_in_order(repo, mapping):
    _save_all(repo)
    rules = repo.list_rules("m1")
    assert len(rules) == 45
    assert [(r.kind.value, r.params) for r in rules] == [
        (kind, params) for kind, _, params in c4_rules.all_rules()
    ]
    assert rules[-1].identifier == "depends-on-the-external-system-behind-a-requirement"


def test_rules_list_by_position_within_kind(repo, mapping):
    repo.save_rule(MappingRule("b", "m1", "element", 1, c4_rules.ELEMENT[1]))
    repo.save_rule(MappingRule("a", "m1", "element", 0, c4_rules.ELEMENT[0]))
    repo.save_rule(MappingRule("i", "m1", "identity", 0, c4_rules.IDENTITY[0]))
    assert [r.id for r in repo.list_rules("m1")] == ["a", "b", "i"]


def test_curation_round_trips(repo, mapping):
    curation = Curation(justification="semapv:ManualMappingCuration", confidence=0.8)
    repo.save_rule(MappingRule("r", "m1", "identity", 0, c4_rules.IDENTITY[0], curation=curation))
    assert repo.get_rule("r").curation == curation


def test_rule_needs_its_mapping(repo, mapping):
    with pytest.raises(MappingNotFoundError):
        repo.save_rule(MappingRule("r", "nope", "identity", 0, c4_rules.IDENTITY[0]))


def test_rule_identifier_is_unique_in_its_mapping(repo, mapping):
    params = c4_rules.DERIVED[0][1]
    repo.save_rule(MappingRule("r1", "m1", "derived", 0, params, identifier="same"))
    with pytest.raises(DuplicateMappingError):
        repo.save_rule(MappingRule("r2", "m1", "derived", 1, params, identifier="same"))


def test_rules_referencing_finds_every_side_and_role(repo, mapping):
    _save_all(repo)
    actor_rules = repo.rules_referencing("security.actor")
    assert [r.params["target_class"] for r in actor_rules] == ["c4.person", "c4.external-system"]
    # the guard's attribute, and a target class named by many rules
    assert len(repo.rules_referencing("security.actor#type")) == 2
    assert len(repo.rules_referencing("c4.container")) == 5
    assert len(repo.rules_referencing(c4_rules.USES)) == 12
    assert repo.rules_referencing("nothing") == []


def test_saving_a_rule_rewrites_its_references(repo, mapping):
    repo.save_rule(MappingRule("r", "m1", "element", 0, c4_rules.ELEMENT[0]))
    repo.save_rule(MappingRule("r", "m1", "element", 0, c4_rules.ELEMENT[1]))
    assert repo.rules_referencing("product.persona") == []
    assert [r.id for r in repo.rules_referencing("business.businessrole")] == ["r"]


def test_mappings_referencing_reads_settings(repo, mapping):
    assert [m.id for m in repo.mappings_referencing("c4.person")] == ["m1"]
    repo.save_mapping(
        Mapping(
            id="m1",
            identifier="c4",
            title="DR spec as C4",
            source_taxonomy_id="dr",
            target_taxonomy_id="c4",
        )
    )
    assert repo.mappings_referencing("c4.person") == []


def test_deleting_a_rule_drops_its_references(repo, mapping):
    repo.save_rule(MappingRule("r", "m1", "identity", 0, c4_rules.IDENTITY[0]))
    assert repo.delete_rule("r") is True
    assert repo.delete_rule("r") is False
    assert repo.rules_referencing("p:references") == []


def test_deleting_a_mapping_deletes_its_rules(repo, mapping):
    _save_all(repo)
    assert repo.delete_mapping("m1") is True
    assert repo.list_rules("m1") == []
    assert repo.rules_referencing("security.actor") == []
    assert repo.mappings_referencing("c4.person") == []


def test_a_mapped_taxonomy_cannot_be_deleted(repo, mapping, session_factory):
    _save_all(repo)
    with pytest.raises(EntityInUseError, match="mapping"):
        SQLiteOntologyRepository(session_factory).delete_taxonomy("c4")
    assert repo.get_mapping("m1") is not None
