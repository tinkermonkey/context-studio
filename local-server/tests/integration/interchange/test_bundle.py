"""
Integration tests for bundle import (#1338, #1364) and export (#1362) against a
fresh SQLite workspace, through the importer the CLI uses. Covers what lands,
change events, idempotent reloads, updates, carried metadata, the identifier
guards, planned deletes, relationship attributes (#1365), and load -> export ->
load round trips for the real House bundle and for a taxonomy authored in
Context Studio.

Most tests check what an import plans and writes, so `load_bundle` applies every
planned operation but deletes (breaking moves and edits included);
test_bundle_import.py covers what a proposal applies and leaves for review.
"""

import copy
import json
import os
import sys
from pathlib import Path
from types import MappingProxyType

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite import models
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base, ChangeEvent
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from domain.interchange.bundle import BundleError, BundleExporter
from domain.ontology.value_objects import ExternalReference
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposals import OperationType
from scripts.import_bundle import build_bundle_importer, read_bundle
from tests.fakes.fake_embedding_service import FakeEmbeddingService

BUNDLE = {
    "format": "context-studio-bundle",
    "version": 0,
    "source": "house",
    "taxonomy": {
        "identifier": "house",
        "title": "House",
        "description": "Household tasks filed by place and activity.",
        "vision": "# House\n\nThe graph is memory and vocabulary.",
    },
    "schemes": [
        {"identifier": "house_kinds", "title": "Kinds", "description": "Node kinds."},
    ],
    "classes": [
        {
            "identifier": "house_room",
            "scheme": "house_kinds",
            "parent": "house_place",
            "title": "Room",
            "description": "A room inside a floor.",
        },
        {
            "identifier": "house_place",
            "scheme": "house_kinds",
            "title": "Place",
            "description": "A room or area where tasks happen.",
        },
        {
            "identifier": "house_activity",
            "scheme": "house_kinds",
            "title": "Activity",
            "description": "A type of work, general to specific.",
            "attributes": [
                {
                    "identifier": "house_estimate_minutes",
                    "title": "Estimate (minutes)",
                    "datatype": "integer",
                }
            ],
        },
    ],
    "properties": [
        {
            "identifier": "house_activity_is_a_activity",
            "title": "activity is a activity",
            "description": "General to specific.",
            "predicate": "is_a",
            "domain": "house_activity",
            "range": "house_activity",
            "constraints": {"hierarchy": True, "acyclic": True},
        }
    ],
    "individuals": [
        {
            "id": "cleaning",
            "classes": ["house_activity"],
            "title": "Cleaning",
            "description": "Making a space clean.",
            "data": {"aliases": ["clean", "cleanup"]},
        },
        {
            "id": "vacuuming",
            "classes": ["house_activity"],
            "title": "Vacuuming",
            "description": "Cleaning floors with a vacuum.",
            "data": {"aliases": ["hoover"], "estimate_minutes": 20},
        },
    ],
    "relationships": [
        {"source": "vacuuming", "property": "house_activity_is_a_activity", "target": "cleaning"}
    ],
}


def _workspace(path: Path) -> sessionmaker:
    engine = create_local_db_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


@pytest.fixture()
def session_factory(tmp_path):
    factory = _workspace(tmp_path / "local.db")
    yield factory
    factory.kw["bind"].dispose()


@pytest.fixture()
def repo(session_factory):
    return SQLiteOntologyRepository(session_factory)


@pytest.fixture()
def importer(session_factory):
    return build_bundle_importer(session_factory, FakeEmbeddingService())


@pytest.fixture()
def service(importer):
    return importer._ontology


def load_bundle(importer, bundle):
    """
    Import a bundle, then apply every operation but deletes (the policy-free
    import applies none on its own); returns the plan.
    """
    result = importer.import_bundle(bundle)
    if result.proposal is not None:
        chosen = [o.id for o in result.proposal.pending if o.op is not OperationType.DELETE]
        applied = importer._proposals.apply(result.proposal.id, chosen)
        failed = [(o.seq, o.reason) for o in applied.operations if o.status.value == "failed"]
        assert not failed, failed
    return result.plan


def _bundle(**changes):
    bundle = copy.deepcopy(BUNDLE)
    bundle.update(changes)
    return bundle


def test_bundle_lands_as_taxonomy_schemes_classes_properties_and_individuals(
    importer, service, repo
):
    summary = load_bundle(importer, _bundle())

    taxonomy = repo.get_by_identifier("house")
    assert taxonomy.description == "Household tasks filed by place and activity."
    assert taxonomy.vision.startswith("# House")
    room = repo.get_by_identifier("house_room")
    assert room.parent_class_id == repo.get_by_identifier("house_place").id
    prop = repo.get_property_definition_by_identifier("house_activity_is_a_activity")
    assert prop.canonical_predicate == "is_a"
    [house_ref] = [r for r in prop.external_references if r.source == "house"]
    # #1482: hierarchy is a field of its own; the rest stays the reference metadata.
    assert prop.hierarchy is True
    assert dict(house_ref.metadata) == {"acyclic": True}
    activity = repo.get_by_identifier("house_activity")
    individuals = {i.title: i for i in repo.list_individuals(class_id=activity.id, limit=None)}
    [vacuum_ref] = individuals["Vacuuming"].external_references
    assert vacuum_ref.identifier == "vacuuming"
    assert dict(vacuum_ref.metadata) == {"aliases": ["hoover"], "estimate_minutes": 20}
    assert repo.list_relationships(
        source_id=individuals["Vacuuming"].id,
        target_id=individuals["Cleaning"].id,
        property_id=prop.id,
        limit=None,
    )
    assert summary.kind("class").created == 3
    assert summary.kind("attribute").created == 1
    assert summary.kind("relationship").created == 1
    assert summary.deletes == []


def test_load_records_change_events(importer, service, repo, session_factory):
    load_bundle(importer, _bundle())

    with session_factory() as session:
        types = {e.entity_type for e in session.query(ChangeEvent).all()}
    assert {"taxonomy", "concept_scheme", "class", "property_definition", "individual"} <= types
    assert "relationship" in types


def test_reloading_the_same_bundle_changes_nothing(importer, service, repo, session_factory):
    load_bundle(importer, _bundle())
    with session_factory() as session:
        events_before = session.query(ChangeEvent).count()

    summary = load_bundle(importer, _bundle())

    assert summary.changed == 0
    with session_factory() as session:
        assert session.query(ChangeEvent).count() == events_before


def test_reload_applies_changes(importer, service, repo):
    load_bundle(importer, _bundle())
    changed = _bundle()
    changed["taxonomy"]["vision"] = "# House\n\nRevised."
    changed["classes"][0]["parent"] = None
    changed["individuals"][1]["data"] = {"aliases": ["hoover", "vacuum"]}

    summary = load_bundle(importer, changed)

    assert repo.get_by_identifier("house").vision == "# House\n\nRevised."
    assert repo.get_by_identifier("house_room").parent_class_id is None
    activity = repo.get_by_identifier("house_activity")
    vacuum = next(
        i for i in repo.list_individuals(class_id=activity.id, limit=None) if i.title == "Vacuuming"
    )
    assert dict(vacuum.external_references[0].metadata) == {"aliases": ["hoover", "vacuum"]}
    assert summary.kind("taxonomy").updated == 1
    assert summary.kind("class").updated == 1
    assert summary.kind("individual").updated == 1


def test_entities_dropped_from_the_bundle_are_reported_not_deleted(importer, service, repo):
    load_bundle(importer, _bundle())
    smaller = _bundle(relationships=[])
    smaller["individuals"] = smaller["individuals"][:1]

    summary = load_bundle(importer, smaller)

    assert summary.deletes == [
        "Individual 'Vacuuming' (vacuuming)",
        "Relationship 'Vacuuming' house_activity_is_a_activity 'Cleaning'",
    ]
    activity = repo.get_by_identifier("house_activity")
    assert len(repo.list_individuals(class_id=activity.id, limit=None)) == 2


def test_identifier_owned_by_another_taxonomy_is_refused(importer, service, repo):
    other = service.create_taxonomy(title="Other", identifier="other")
    service.create_scheme(taxonomy_id=other.id, title="Kinds", identifier="house_kinds")

    with pytest.raises(BundleError, match="house_kinds"):
        load_bundle(importer, _bundle())


def test_relationship_with_unknown_keys_is_read_without_them(importer, service, repo):
    """The compatibility rule (#2094): a consumer ignores keys it does not know (#2106)."""
    load_bundle(importer, _bundle())
    bundle = _bundle()
    bundle["relationships"][0]["quantity"] = 2

    plan = load_bundle(importer, bundle)

    assert plan.changed == 0  # the same edge, the unknown key left out of it


def test_relationship_attributes_the_property_does_not_list_are_refused(importer, service, repo):
    bundle = _bundle()
    bundle["relationships"][0]["attributes"] = {"quantity": 2}

    with pytest.raises(BundleError, match=r"carries attributes \['quantity'\].*allowed: none"):
        load_bundle(importer, bundle)
    assert repo.get_by_identifier("house") is None  # refused before anything was written


def test_relationship_attributes_must_be_scalars(importer, service, repo):
    bundle = _kit_bundle()
    bundle["relationships"][-1]["attributes"] = {"quantity": {"value": 2}}

    with pytest.raises(BundleError, match="string, number, boolean or null"):
        load_bundle(importer, bundle)


def _kit_bundle():
    """The test bundle plus resources and a kit: hanging a picture requires hooks and a level."""
    bundle = _bundle()
    bundle["classes"].append(
        {
            "identifier": "house_resource",
            "scheme": "house_kinds",
            "title": "Resource",
            "description": "A kind of thing you use.",
        }
    )
    bundle["properties"].append(
        {
            "identifier": "house_activity_requires_resource",
            "title": "activity requires resource",
            "description": "What an activity needs.",
            "predicate": "requires",
            "domain": "house_activity",
            "range": "house_resource",
            "constraints": {"edge_properties": ["quantity", "unit", "optional"]},
        }
    )
    bundle["individuals"] += [
        {"id": "hang", "classes": ["house_activity"], "title": "Hang a picture"},
        {
            "id": "hooks",
            "classes": ["house_resource"],
            "title": "Picture hooks",
            "description": "Small hooks.",
            "data": {},
        },
        {
            "id": "level",
            "classes": ["house_resource"],
            "title": "Level",
            "description": "A spirit level.",
            "data": {},
        },
    ]
    requires = "house_activity_requires_resource"
    bundle["relationships"] += [
        {
            "source": "hang",
            "property": requires,
            "target": "hooks",
            "attributes": {"quantity": 2, "unit": "each"},
        },
        {
            "source": "hang",
            "property": requires,
            "target": "level",
            "attributes": {"optional": True},
        },
    ]
    return bundle


def _kit(repo):
    """The kit's relationships' attributes by target title."""
    hang = next(
        i
        for i in repo.list_individuals(
            class_id=repo.get_by_identifier("house_activity").id, limit=None
        )
        if i.title == "Hang a picture"
    )
    return {
        repo.get_individual(rel.target_id).title: rel.attributes
        for rel in repo.list_relationships(source_id=hang.id, limit=None)
    }


def test_relationship_attributes_load_reload_and_update(importer, service, repo, session_factory):
    summary = load_bundle(importer, _kit_bundle())
    assert summary.kind("relationship").created == 3
    assert _kit(repo) == {
        "Picture hooks": {"quantity": 2, "unit": "each"},
        "Level": {"optional": True},
    }

    before = _written(session_factory)
    assert load_bundle(importer, _kit_bundle()).changed == 0
    assert _written(session_factory) == before

    changed = _kit_bundle()
    changed["relationships"][1]["attributes"] = {"quantity": 3, "unit": "each"}
    del changed["relationships"][2]["attributes"]
    summary = load_bundle(importer, changed)

    assert summary.kind("relationship").updated == 2
    assert _kit(repo) == {"Picture hooks": {"quantity": 3, "unit": "each"}, "Level": {}}
    with session_factory() as session:
        updates = (
            session.query(ChangeEvent)
            .filter(ChangeEvent.entity_type == "relationship", ChangeEvent.operation == "update")
            .all()
        )
    assert sorted(e.previous_state["attributes"].get("quantity", 0) for e in updates) == [0, 2]


def test_a_relationship_attribute_changing_type_is_updated(importer, service, repo):
    first = _kit_bundle()
    first["relationships"][2]["attributes"] = {"optional": 1}
    load_bundle(importer, first)

    summary = load_bundle(importer, _kit_bundle())  # optional: true

    assert summary.kind("relationship").updated == 1
    assert _kit(repo)["Level"]["optional"] is True


def test_relationship_attributes_are_exported_and_round_trip(
    importer, service, repo, session_factory
):
    load_bundle(importer, _kit_bundle())

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    kit = [r for r in exported["relationships"] if r["source"] == "hang"]
    assert kit == [
        {
            "source": "hang",
            "property": "house_activity_requires_resource",
            "target": "hooks",
            "attributes": {"quantity": 2, "unit": "each"},
        },
        {
            "source": "hang",
            "property": "house_activity_requires_resource",
            "target": "level",
            "attributes": {"optional": True},
        },
    ]
    assert "attributes" not in next(r for r in exported["relationships"] if r["source"] != "hang")


def test_class_hierarchy_cycle_is_rejected(importer, service, repo):
    bundle = _bundle()
    bundle["classes"][1]["parent"] = "house_room"

    with pytest.raises(BundleError, match="cycle"):
        load_bundle(importer, bundle)


def test_read_bundle_checks_the_header(tmp_path):
    path = tmp_path / "bundle.json"
    path.write_text(json.dumps({"format": "something-else", "version": 0}))

    with pytest.raises(BundleError, match="Not a context-studio-bundle v0"):
        read_bundle(path)


def test_dropping_an_attributes_enum_and_description_applies_once(importer, service, repo):
    bundle = _bundle()
    bundle["classes"][2]["attributes"][0].update(
        {"description": "Typical minutes.", "allowed_values": ["5", "10"]}
    )
    load_bundle(importer, bundle)

    first = load_bundle(importer, _bundle())
    second = load_bundle(importer, _bundle())

    activity = repo.get_by_identifier("house_activity")
    [attribute] = service.list_attribute_definitions(class_id=activity.id, limit=None)
    assert not attribute.allowed_values
    assert not attribute.description
    assert first.kind("attribute").updated == 1
    assert second.changed == 0


def test_class_moves_to_another_scheme_and_parent(importer, service, repo):
    load_bundle(importer, _bundle())
    moved = _bundle()
    moved["schemes"].append({"identifier": "house_spaces", "title": "Spaces"})
    moved["classes"][0]["scheme"] = "house_spaces"  # Room, leaving Place
    moved["classes"][0]["parent"] = None

    summary = load_bundle(importer, moved)

    spaces = repo.get_by_identifier("house_spaces")
    room = repo.get_by_identifier("house_room")
    assert room.concept_scheme_id == spaces.id
    assert room.parent_class_id is None
    assert summary.kind("class").updated == 1
    assert load_bundle(importer, moved).changed == 0


def test_moving_a_class_with_subclasses_to_another_scheme_is_refused(importer, service, repo):
    """A proposal can't move a class with subclasses to another scheme; nothing is stored."""
    load_bundle(importer, _bundle())
    moved = _bundle()
    moved["schemes"].append({"identifier": "house_spaces", "title": "Spaces"})
    moved["classes"][1]["scheme"] = "house_spaces"  # Place
    moved["classes"][0]["scheme"] = "house_spaces"  # Room, still under Place

    with pytest.raises(ProposalValidationError, match="subclasses can't move"):
        load_bundle(importer, moved)
    assert repo.get_by_identifier("house_spaces") is None


def test_a_link_from_vacuuming_to_a_user_individual_survives_a_replan(importer, service, repo):
    """Only links between the source's individuals are the bundle's to drop (F2)."""
    load_bundle(importer, _bundle())
    activity = repo.get_by_identifier("house_activity")
    vacuuming = next(
        i for i in repo.list_individuals(class_id=activity.id, limit=None) if i.title == "Vacuuming"
    )
    sweeping = service.create_individual(activity.id, "Sweeping")
    is_a = repo.get_property_definition_by_identifier("house_activity_is_a_activity")
    link = service.create_relationship(vacuuming.id, sweeping.id, is_a.id)

    summary = load_bundle(importer, _bundle())

    assert summary.operations == [] and summary.deletes == []
    assert repo.get_relationship(link.id) is not None


def test_dropped_relationships_and_attributes_are_reported(importer, service, repo):
    load_bundle(importer, _bundle())
    smaller = _bundle(relationships=[])
    smaller["classes"][2]["attributes"] = []

    summary = load_bundle(importer, smaller)

    assert "Relationship 'Vacuuming' house_activity_is_a_activity 'Cleaning'" in summary.deletes
    assert (
        "AttributeDefinition 'Estimate (minutes)' (house_estimate_minutes) on 'Activity'"
        in summary.deletes
    )


def test_hand_made_class_is_matched_without_writes(importer, service, repo, session_factory):
    """A class made by hand is matched on its identifier; nothing about it is rewritten."""
    taxonomy = service.create_taxonomy(
        title="House",
        identifier="house",
        description=BUNDLE["taxonomy"]["description"],
        vision=BUNDLE["taxonomy"]["vision"],
    )
    for predicate in {p["predicate"] for p in BUNDLE["properties"]}:
        service.create_predicate(taxonomy.id, predicate)
    scheme = service.create_scheme(
        taxonomy_id=taxonomy.id, title="Kinds", identifier="house_kinds", description="Node kinds."
    )
    place = service.create_class(
        concept_scheme_id=scheme.id,
        title="Place",
        description="A room or area where tasks happen.",
        identifier="house_place",
    )
    with session_factory() as session:
        before = session.query(ChangeEvent).filter(ChangeEvent.entity_id == place.id).count()

    summary = load_bundle(importer, _bundle())

    assert repo.get_by_identifier("house_place").external_references == []
    assert summary.kind("class").unchanged == 1
    with session_factory() as session:
        after = session.query(ChangeEvent).filter(ChangeEvent.entity_id == place.id).count()
    assert after == before


def test_unrelated_relationship_type_is_refused(importer, service, repo):
    service.create_property_definition(
        identifier="house_activity_is_a_activity", title="Someone else's is_a"
    )

    with pytest.raises(BundleError, match="does not lie within this taxonomy"):
        load_bundle(importer, _bundle())


def test_relationship_type_reaching_another_taxonomy_is_refused_not_retargeted(
    importer, service, repo
):
    """A type with one end here and one elsewhere is not this bundle's to rewrite."""
    load_bundle(importer, _bundle())
    other = service.create_taxonomy(title="Other", identifier="other")
    scheme = service.create_scheme(taxonomy_id=other.id, title="Kinds", identifier="other_kinds")
    site = service.create_class(concept_scheme_id=scheme.id, title="Site", identifier="other_site")
    activity = repo.get_by_identifier("house_activity")
    service.create_property_definition(
        identifier="house_done_at",
        title="done at (a Site)",
        domain_class_id=activity.id,
        range_class_id=site.id,
    )
    bundle = _bundle()
    bundle["properties"].append(
        {
            "identifier": "house_done_at",
            "title": "done at",
            "domain": "house_activity",
            "range": "house_place",
        }
    )

    with pytest.raises(BundleError, match="house_done_at"):
        load_bundle(importer, bundle)
    prop = repo.get_property_definition_by_identifier("house_done_at")
    assert (prop.title, prop.range_class_id) == ("done at (a Site)", site.id)


# ---------------------------------------------------------------- round trips

# A snapshot of the House repo's ontology/house.bundle.json (tinkermonkey/house#32).
HOUSE_BUNDLE = Path(__file__).parent.parent / "fixtures" / "bundles" / "house.bundle.json"


def _written(session_factory) -> dict[str, int]:
    """Row counts of everything a load can write."""
    with session_factory() as session:
        return {
            model.__name__: session.query(model).count()
            for model in (
                models.OntologyEntity,
                models.IndividualClass,
                models.Relationship,
                models.PropertyDefinition,
                models.AttributeDefinition,
                ChangeEvent,
            )
        }


def _taxonomy_id(repo, identifier):
    return repo.get_by_identifier(identifier).id


def _as_v0(bundle):
    """
    A v3 export in v0's shape (#1483), to compare with House's cached v0 file:
    structure and edge attributes back into `constraints` under House's keys,
    derived back as its legacy metadata copy, and no predicate catalog.
    """
    result = copy.deepcopy(bundle)
    assert result.pop("version") == 3
    result["version"] = 0
    assert result.pop("mappings") == []
    result.pop("predicates")
    for prop in result["properties"]:
        cardinality = prop.pop("cardinality")
        constraints = prop["constraints"]
        constraints.update(
            min=cardinality["min_per_source"],
            max=cardinality["max_per_source"],
            hierarchy=prop.pop("hierarchy"),
            symmetric=prop.pop("symmetric"),
        )
        if cardinality["max_per_target"] is not None:
            constraints["max_per_target"] = cardinality["max_per_target"]
        attributes = prop.pop("attributes", [])
        if attributes:
            constraints["edge_properties"] = [a["identifier"] for a in attributes]
        if prop["derived"]:
            constraints["derived"] = True
    return result


def _normalized(bundle):
    """A bundle with list order and absent-vs-empty optional class keys made irrelevant."""
    result = copy.deepcopy(bundle)
    for kind, key in (
        ("schemes", "identifier"),
        ("classes", "identifier"),
        ("properties", "identifier"),
        ("individuals", "id"),
    ):
        result[kind] = sorted(result[kind], key=lambda entry: entry[key])
    for cls in result["classes"]:
        cls.setdefault("parent", None)
        cls.setdefault("attributes", [])
        # House's file predates class constraints (#1465); absent keeps a class's metadata.
        cls.setdefault("constraints", {})
    for entry in result["classes"] + result["properties"]:
        # And derived (#1465): without the key, import takes it from constraints.
        entry.setdefault("derived", bool(entry["constraints"].get("derived")))
    result["relationships"] = sorted(
        result["relationships"], key=lambda r: (r["source"], r["property"], r["target"])
    )
    return result


def _assert_round_trip_writes_nothing(importer, repo, session_factory, taxonomy_id):
    exported = BundleExporter(repo).export(taxonomy_id)
    before = _written(session_factory)

    summary = load_bundle(importer, exported)

    assert summary.changed == 0, summary.counts
    assert summary.deletes == []
    assert _written(session_factory) == before
    assert BundleExporter(repo).export(taxonomy_id) == exported
    return exported


def test_house_bundle_round_trip_writes_nothing(importer, service, repo, session_factory):
    house = read_bundle(HOUSE_BUNDLE)
    load_bundle(importer, house)

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    assert _normalized(_as_v0(exported)) == _normalized(house)


def house_with_kits():
    """
    The real House bundle plus kits as House emits them: resources, and `requires`
    edges from starter activities carrying quantity, unit and optional.
    """
    house = read_bundle(HOUSE_BUNDLE)
    house["individuals"] += [
        {
            "id": "kit_hooks",
            "classes": ["house_resource_supply"],
            "title": "Picture hooks",
            "description": "Small hooks.",
            "data": {},
        },
        {
            "id": "kit_hammer",
            "classes": ["house_resource_tool"],
            "title": "Hammer",
            "description": "A claw hammer.",
            "data": {},
        },
        {
            "id": "kit_level",
            "classes": ["house_resource_tool"],
            "title": "Level",
            "description": "A spirit level.",
            "data": {},
        },
    ]
    requires = "house_activity_requires_resource"
    house["relationships"] += [
        {
            "source": "starter_hang_a_picture",
            "property": requires,
            "target": "kit_hooks",
            "attributes": {"quantity": 2, "unit": "each", "optional": False},
        },
        {
            "source": "starter_hang_a_picture",
            "property": requires,
            "target": "kit_hammer",
            "attributes": {"quantity": 1, "unit": "each"},
        },
        {
            "source": "starter_hang_a_shelf",
            "property": requires,
            "target": "kit_level",
            "attributes": {"optional": True},
        },
    ]
    return house


def test_house_bundle_with_kits_round_trip_writes_nothing(importer, service, repo, session_factory):
    house = house_with_kits()
    load_bundle(importer, house)

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    assert _normalized(_as_v0(exported)) == _normalized(house)


def test_reference_identifier_that_differs_from_the_key_is_kept(
    importer, service, repo, session_factory
):
    """The DR importer keys references by spec id, not by the entity identifier."""
    load_bundle(importer, _bundle())
    prop = repo.get_property_definition_by_identifier("house_activity_is_a_activity")
    spec_reference = ExternalReference(
        source="house",
        identifier="house.activity.is-a.activity",
        uri="https://example.test/is-a",
        metadata=MappingProxyType({"kind": "taxonomic", "acyclic": True}),
    )
    service.update_property_definition(prop.id, external_references=[spec_reference])

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )
    [spec] = exported["properties"]
    spec["constraints"] = {"kind": "taxonomic"}
    load_bundle(importer, exported)

    [reference] = repo.get_property_definition_by_identifier(
        "house_activity_is_a_activity"
    ).external_references
    assert (reference.identifier, reference.uri) == (spec_reference.identifier, spec_reference.uri)
    assert dict(reference.metadata) == {"kind": "taxonomic"}


@pytest.fixture()
def authored(service):
    """A taxonomy built in Context Studio: no bundle source references anywhere."""
    taxonomy = service.create_taxonomy(
        title="Garden", identifier="garden", description="Beds and plants."
    )
    scheme = service.create_scheme(
        taxonomy_id=taxonomy.id, title="Kinds", identifier="garden_kinds"
    )
    bed = service.create_class(concept_scheme_id=scheme.id, title="Bed", identifier="garden_bed")
    raised = service.create_class(
        concept_scheme_id=scheme.id,
        title="Raised bed",
        identifier="garden_raised_bed",
        parent_class_id=bed.id,
    )
    plant = service.create_class(
        concept_scheme_id=scheme.id, title="Plant", identifier="garden_plant"
    )
    # Left at the default sort_order 0, as the UI creates them.
    for identifier, title in (("garden_sun", "Sun"), ("garden_soil", "Soil")):
        service.create_attribute_definition(
            class_id=bed.id, identifier=identifier, title=title, datatype="string"
        )
    grows_in = service.create_property_definition(
        identifier="garden_grows_in",
        title="grows in",
        canonical_predicate="grows_in",
        domain_class_id=plant.id,
        range_class_id=bed.id,
        create_missing_predicate=True,
    )
    north = service.create_individual([raised.id], title="North bed")
    tomato = service.create_individual([plant.id], title="Tomato", description="Cherry.")
    service.create_relationship(tomato.id, north.id, grows_in.id)
    return {"taxonomy": taxonomy, "tomato": tomato, "north": north}


def test_authored_taxonomy_round_trip_writes_nothing(
    importer, service, repo, session_factory, authored
):
    tomato, north = authored["tomato"], authored["north"]

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, authored["taxonomy"].id
    )

    assert exported["source"] == "garden"
    assert {i["id"] for i in exported["individuals"]} == {tomato.id, north.id}
    assert exported["relationships"] == [
        {"source": tomato.id, "property": "garden_grows_in", "target": north.id}
    ]
    assert repo.get_individual(tomato.id).external_references == []


def test_retitling_tied_attributes_settles_in_one_load(importer, service, repo, authored):
    """Sun and Soil both sit at sort_order 0; renaming Sun would flip the tie-break."""
    taxonomy_id = authored["taxonomy"].id
    bundle = BundleExporter(repo).export(taxonomy_id)
    [bed] = [c for c in bundle["classes"] if c["identifier"] == "garden_bed"]
    assert [a["identifier"] for a in bed["attributes"]] == ["garden_soil", "garden_sun"]
    bed["attributes"][1]["title"] = "Aspect"

    first = load_bundle(importer, bundle)
    second = load_bundle(importer, bundle)

    assert first.kind("attribute").updated >= 1
    assert second.changed == 0
    [bed] = [
        c
        for c in BundleExporter(repo).export(taxonomy_id)["classes"]
        if c["identifier"] == "garden_bed"
    ]
    assert [a["identifier"] for a in bed["attributes"]] == ["garden_soil", "garden_sun"]


def test_authored_bundle_reproduces_in_another_workspace(repo, authored, tmp_path):
    exported = BundleExporter(repo).export(authored["taxonomy"].id)
    other_factory = _workspace(tmp_path / "other.db")
    other_repo = SQLiteOntologyRepository(other_factory)

    load_bundle(build_bundle_importer(other_factory, FakeEmbeddingService()), exported)

    assert BundleExporter(other_repo).export(_taxonomy_id(other_repo, "garden")) == exported
    other_factory.kw["bind"].dispose()


def test_individual_added_in_context_studio_round_trips_without_duplicates(
    importer, service, repo, session_factory
):
    load_bundle(importer, _bundle())
    activity = repo.get_by_identifier("house_activity")
    mopping = service.create_individual([activity.id], title="Mopping")

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    assert mopping.id in {i["id"] for i in exported["individuals"]}
    titles = [i.title for i in repo.list_individuals(class_id=activity.id, limit=None)]
    assert titles.count("Mopping") == 1


def test_mixed_loaded_and_authored_entities_round_trip_writes_nothing(
    importer, service, repo, session_factory
):
    """House as loaded, plus a class, attribute, type, individuals and links made here."""
    load_bundle(importer, read_bundle(HOUSE_BUNDLE))
    place = repo.get_by_identifier("house_place")
    activity = repo.get_by_identifier("house_activity")
    shed = service.create_class(
        concept_scheme_id=place.concept_scheme_id,
        title="Shed",
        identifier="house_place_shed",
        parent_class_id=place.id,
    )
    service.create_attribute_definition(
        class_id=place.id, identifier="house_floor_area", title="Floor area", datatype="integer"
    )
    stored_in = service.create_property_definition(
        identifier="house_activity_stored_in_shed",
        title="activity gear stored in shed",
        domain_class_id=activity.id,
        range_class_id=shed.id,
    )
    garden_shed = service.create_individual([shed.id], title="Garden shed")
    edging = service.create_individual([activity.id], title="Edging the lawn")
    vacuuming = next(
        i for i in repo.list_individuals(class_id=activity.id, limit=None) if i.title == "Vacuuming"
    )
    service.create_relationship(edging.id, garden_shed.id, stored_in.id)
    service.create_relationship(vacuuming.id, garden_shed.id, stored_in.id)
    is_a = repo.get_property_definition_by_identifier("house_activity_is_a_activity")
    cleaning = next(
        i for i in repo.list_individuals(class_id=activity.id, limit=None) if i.title == "Cleaning"
    )
    service.create_relationship(edging.id, cleaning.id, is_a.id)

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    assert {"house_place_shed"} <= {c["identifier"] for c in exported["classes"]}
    assert {
        (edging.id, "house_activity_stored_in_shed", garden_shed.id),
        (edging.id, "house_activity_is_a_activity", "starter_cleaning"),
        ("starter_vacuuming", "house_activity_stored_in_shed", garden_shed.id),
    } <= {(r["source"], r["property"], r["target"]) for r in exported["relationships"]}
    assert repo.get_property_definition(stored_in.id).external_references == []


def test_uuid_id_does_not_match_an_individual_in_another_taxonomy(importer, service, repo):
    load_bundle(importer, _bundle())
    other = service.create_taxonomy(title="Other", identifier="other")
    scheme = service.create_scheme(taxonomy_id=other.id, title="Kinds", identifier="other_kinds")
    thing = service.create_class(concept_scheme_id=scheme.id, title="Thing", identifier="o_thing")
    outsider = service.create_individual([thing.id], title="Outsider")
    bundle = _bundle()
    bundle["individuals"].append(
        {"id": outsider.id, "classes": ["house_activity"], "title": "Insider", "data": {}}
    )

    summary = load_bundle(importer, bundle)

    assert summary.kind("individual").created == 1
    after = repo.get_individual(outsider.id)
    assert (after.title, after.class_ids, after.external_references) == (
        "Outsider",
        [thing.id],
        [],
    )
    activity = repo.get_by_identifier("house_activity")
    [insider] = [
        i for i in repo.list_individuals(class_id=activity.id, limit=None) if i.title == "Insider"
    ]
    assert [(r.source, r.identifier) for r in insider.external_references] == [
        ("house", outsider.id)
    ]


def test_data_for_a_context_studio_individual_is_carried_on_reload(importer, service, repo):
    load_bundle(importer, _bundle())
    activity = repo.get_by_identifier("house_activity")
    mopping = service.create_individual([activity.id], title="Mopping")
    bundle = BundleExporter(repo).export(_taxonomy_id(repo, "house"))
    next(i for i in bundle["individuals"] if i["id"] == mopping.id)["data"] = {"aliases": ["mop"]}

    summary = load_bundle(importer, bundle)

    [reference] = repo.get_individual(mopping.id).external_references
    assert (reference.source, reference.identifier) == ("house", mopping.id)
    assert dict(reference.metadata) == {"aliases": ["mop"]}
    assert summary.kind("individual").updated == 1


def test_export_refuses_a_class_without_an_identifier(service, repo, authored):
    scheme = repo.get_by_identifier("garden_kinds")
    service.create_class(concept_scheme_id=scheme.id, title="Path")

    with pytest.raises(BundleError, match="Class 'Path'"):
        BundleExporter(repo).export(authored["taxonomy"].id)


# ------------------------------------- external references and derived flags (#1465)


def dr_reference(identifier, **metadata):
    return ExternalReference(
        source="documentation_robotics",
        identifier=identifier,
        metadata=MappingProxyType(metadata) if metadata else None,
    )


@pytest.fixture()
def dr_tagged(service, repo, authored):
    """The authored taxonomy as DR loads one: each entity carries its DR id."""
    bed = repo.get_by_identifier("garden_bed")
    grows_in = repo.get_property_definition_by_identifier("garden_grows_in")
    service.update_class(bed.id, external_references=[dr_reference("garden.bed")])
    service.update_property_definition(
        grows_in.id,
        external_references=[
            dr_reference(
                "garden.plant.grows-in.garden.bed", cardinality="many-to-one", strength="high"
            )
        ],
    )
    service.update_individual(
        authored["tomato"].id, external_references=[dr_reference("garden.plant.tomato")]
    )
    return authored


def by_key(entries, key, value):
    return next(e for e in entries if e[key] == value)


def test_dr_ids_cardinality_and_strength_travel_in_the_bundle(
    importer, repo, session_factory, dr_tagged, tmp_path
):
    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, dr_tagged["taxonomy"].id
    )

    bed = by_key(exported["classes"], "identifier", "garden_bed")
    assert bed["external_references"] == [
        {"source": "documentation_robotics", "identifier": "garden.bed"}
    ]
    [grows_in] = exported["properties"]
    assert grows_in["external_references"] == [
        {
            "source": "documentation_robotics",
            "identifier": "garden.plant.grows-in.garden.bed",
            "metadata": {"cardinality": "many-to-one", "strength": "high"},
        }
    ]
    tomato = by_key(exported["individuals"], "id", dr_tagged["tomato"].id)
    assert tomato["external_references"][0]["identifier"] == "garden.plant.tomato"
    assert "external_references" not in by_key(exported["classes"], "identifier", "garden_plant")

    # Another workspace gets the same DR ids and metadata.
    other_factory = _workspace(tmp_path / "other.db")
    other_repo = SQLiteOntologyRepository(other_factory)
    load_bundle(build_bundle_importer(other_factory, FakeEmbeddingService()), exported)
    assert BundleExporter(other_repo).export(_taxonomy_id(other_repo, "garden")) == exported
    other_factory.kw["bind"].dispose()


def test_listed_references_are_added_or_updated_never_removed(importer, service, repo, dr_tagged):
    exported = BundleExporter(repo).export(dr_tagged["taxonomy"].id)
    bed = repo.get_by_identifier("garden_bed")
    # Context Studio grounds the class after the client pulled its file.
    wikidata = ExternalReference(source="wikidata", identifier="Q1")
    service.update_class(bed.id, external_references=[*bed.external_references, wikidata])
    [grows_in] = exported["properties"]
    grows_in["external_references"][0]["metadata"]["strength"] = "low"
    plant = by_key(exported["classes"], "identifier", "garden_plant")
    plant["external_references"] = [{"source": "dbpedia", "identifier": "Plant"}]

    load_bundle(importer, exported)

    assert repo.get_by_identifier("garden_bed").external_references == [
        dr_reference("garden.bed"),
        wikidata,
    ]
    [reference] = repo.get_property_definition_by_identifier("garden_grows_in").external_references
    assert dict(reference.metadata) == {"cardinality": "many-to-one", "strength": "low"}
    assert repo.get_by_identifier("garden_plant").external_references == [
        ExternalReference(source="dbpedia", identifier="Plant")
    ]


def test_class_constraints_round_trip(importer, service, repo, session_factory):
    bundle = _bundle()
    by_key(bundle["classes"], "identifier", "house_place")["constraints"] = {"rollup": "rooms"}
    load_bundle(importer, bundle)

    place = repo.get_by_identifier("house_place")
    assert [dict(r.metadata or {}) for r in place.external_references] == [{"rollup": "rooms"}]
    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )
    assert by_key(exported["classes"], "identifier", "house_place")["constraints"] == {
        "rollup": "rooms"
    }
    assert by_key(exported["classes"], "identifier", "house_room")["constraints"] == {}

    # A file from before class constraints keeps the metadata; an empty object clears it.
    assert load_bundle(importer, _bundle()).changed == 0
    cleared = _bundle()
    by_key(cleared["classes"], "identifier", "house_place")["constraints"] = {}
    load_bundle(importer, cleared)
    assert repo.get_by_identifier("house_place").external_references[0].metadata is None


def test_house_derived_flags_lift_into_the_field_and_round_trip(
    importer, service, repo, session_factory
):
    """House's earlier {"derived": true} metadata becomes the first-class flag."""
    bundle = _bundle()
    by_key(bundle["classes"], "identifier", "house_place")["constraints"] = {"derived": True}
    [prop] = bundle["properties"]
    prop["constraints"]["derived"] = True
    # The client computes a derived type's relationships; a bundle doesn't carry them.
    bundle["relationships"] = []
    load_bundle(importer, bundle)

    assert repo.get_by_identifier("house_place").derived is True
    assert repo.get_by_identifier("house_room").derived is False
    assert repo.get_property_definition_by_identifier(prop["identifier"]).derived is True
    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )
    place = by_key(exported["classes"], "identifier", "house_place")
    # v1 carries the flag as `derived` alone; the legacy metadata copy stays put.
    assert (place["derived"], place["constraints"]) == (True, {})
    assert by_key(exported["classes"], "identifier", "house_room")["derived"] is False
    assert exported["properties"][0]["derived"] is True

    # The derived key wins over the metadata; a file without either keeps the flag.
    place["derived"] = False
    load_bundle(importer, exported)
    assert repo.get_by_identifier("house_place").derived is False
    service.update_class(repo.get_by_identifier("house_place").id, derived=True)
    older = _bundle(relationships=[])
    older["properties"][0]["constraints"]["derived"] = True
    assert load_bundle(importer, older).kind("class").updated == 0
    assert repo.get_by_identifier("house_place").derived is True


def test_a_bundle_cant_add_members_to_a_derived_type(importer, repo):
    flagged = _bundle()
    flagged["properties"][0]["derived"] = True
    with pytest.raises(BundleError, match="new member of a derived class or relationship"):
        load_bundle(importer, flagged)

    load_bundle(importer, _bundle())
    kinds = _bundle()
    by_key(kinds["classes"], "identifier", "house_activity")["derived"] = True
    kinds["individuals"].append(
        {"id": "mopping", "classes": ["house_activity"], "title": "Mopping", "data": {}}
    )
    with pytest.raises(BundleError, match="Individual 'mopping' would be a new member"):
        load_bundle(importer, kinds)

    # Members that already exist are left alone: the flag isn't enforced on stored data.
    by_key(kinds["classes"], "identifier", "house_activity")["derived"] = True
    kinds["individuals"].pop()
    load_bundle(importer, kinds)
    assert repo.get_by_identifier("house_activity").derived is True


def test_clearing_a_derived_flag_comes_before_adding_members(importer, service, repo):
    load_bundle(importer, _bundle(relationships=[]))
    prop = repo.get_property_definition_by_identifier("house_activity_is_a_activity")
    service.update_property_definition(prop.id, derived=True)
    activity = repo.get_by_identifier("house_activity")
    service.update_class(activity.id, derived=True)
    bundle = _bundle()
    by_key(bundle["classes"], "identifier", "house_activity")["derived"] = False
    bundle["properties"][0]["derived"] = False
    bundle["individuals"].append(
        {"id": "mopping", "classes": ["house_activity"], "title": "Mopping", "data": {}}
    )

    plan = load_bundle(importer, bundle)

    first = [(o.kind.value, o.fields) for o in plan.operations[:2]]
    assert sorted(first, key=str) == [
        ("class", {"derived": False}),
        ("property", {"derived": False}),
    ]
    assert repo.get_by_identifier("house_activity").derived is False
    assert len(repo.list_relationships(property_id=prop.id, limit=None)) == 1
    titles = [i.title for i in repo.list_individuals(class_id=activity.id, limit=None)]
    assert "Mopping" in titles


def test_a_derived_flag_that_isnt_a_boolean_is_refused(importer):
    bundle = _bundle()
    by_key(bundle["classes"], "identifier", "house_place")["derived"] = "yes"

    with pytest.raises(BundleError, match="'house_place': derived must be true or false"):
        load_bundle(importer, bundle)


@pytest.mark.parametrize(
    "references, message",
    [
        ({"source": "x"}, "needs a source and an identifier"),
        ([{"source": "house", "identifier": "house_place"}], "lists a 'house' external reference"),
        ([{"source": "x", "identifier": "y", "metadata": []}], "metadata must be an object"),
        ([{"source": "x", "identifier": ""}], "needs a source and an identifier"),
    ],
)
def test_malformed_external_references_are_refused(importer, references, message):
    bundle = _bundle()
    by_key(bundle["classes"], "identifier", "house_place")["external_references"] = (
        references if isinstance(references, list) else [references]
    )

    with pytest.raises(BundleError, match=message):
        load_bundle(importer, bundle)


def test_an_integer_edge_attribute_round_trips_without_a_retype(
    importer, service, repo, session_factory
):
    """#1482 review: v0 infers number, but an integer that holds the values is kept."""
    load_bundle(importer, _kit_bundle())
    requires = repo.get_property_definition_by_identifier("house_activity_requires_resource")
    [quantity] = [
        a
        for a in repo.list_attribute_definitions(property_definition_id=requires.id, limit=None)
        if a.identifier == "quantity"
    ]
    service.update_attribute_definition(quantity.id, datatype="integer")

    _assert_round_trip_writes_nothing(importer, repo, session_factory, _taxonomy_id(repo, "house"))


def test_a_retype_applies_before_a_new_relationship_that_needs_it(importer, repo):
    first = _kit_bundle()
    for rel in first["relationships"]:
        if "quantity" in (rel.get("attributes") or {}):
            rel["attributes"]["quantity"] = str(rel["attributes"]["quantity"])
    load_bundle(importer, first)

    summary = load_bundle(importer, _kit_bundle())  # quantities as numbers again

    assert summary.kind("attribute").updated == 1
    requires = repo.get_property_definition_by_identifier("house_activity_requires_resource")
    datatypes = {
        a.identifier: a.datatype.value
        for a in repo.list_attribute_definitions(property_definition_id=requires.id, limit=None)
    }
    assert datatypes["quantity"] == "number"


def test_a_required_default_settles_on_re_import(importer, service, repo, session_factory):
    load_bundle(importer, _kit_bundle())
    requires = repo.get_property_definition_by_identifier("house_activity_requires_resource")
    [unit] = [
        a
        for a in repo.list_attribute_definitions(property_definition_id=requires.id, limit=None)
        if a.identifier == "unit"
    ]
    service.update_attribute_definition(unit.id, is_required=True, default_value="each")
    bundle = _kit_bundle()
    for rel in bundle["relationships"]:
        (rel.get("attributes") or {}).pop("unit", None)
    load_bundle(importer, bundle)

    assert load_bundle(importer, bundle).kind("relationship").updated == 0
