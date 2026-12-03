"""
Integration tests (#1900): bundle v3 gives each predicate its inverse and OWL
characteristics (transitive, symmetric, reflexive, functional). They round-trip
through export and import, appear in the OWL export, and a v0 to v2 bundle,
which has none, changes none.
"""

import copy

import pytest
from rdflib import RDF, RDFS, Graph, Literal

from adapters.interchange.owl import OWL, OWLSerializer
from domain.interchange.bundle import BundleError, BundleExporter
from domain.interchange.value_objects import SerializationScope, SerializationScopeType
from tests.integration.interchange.test_bundle import (  # noqa: F401 - fixtures
    _assert_round_trip_writes_nothing,
    _taxonomy_id,
    by_key,
    house_with_kits,
    importer,
    load_bundle,
    repo,
    service,
    session_factory,
)


def _house_v3(importer, repo):
    load_bundle(importer, house_with_kits())
    return BundleExporter(repo).export(_taxonomy_id(repo, "house"))


def _characterised(exported):
    """The House export with part_of given an inverse and characteristics."""
    changed = copy.deepcopy(exported)
    part_of = by_key(changed["predicates"], "identifier", "part_of")
    part_of.update(inverse="has_part", transitive=True, reflexive=True)
    return changed


def test_v3_lists_every_predicates_inverse_and_characteristics(importer, repo):
    exported = _house_v3(importer, repo)

    assert exported["version"] == 3
    for predicate in exported["predicates"]:
        assert predicate["inverse"] is None
        assert [predicate[n] for n in ("transitive", "symmetric", "reflexive", "functional")] == [
            False
        ] * 4


def test_characteristics_round_trip_through_export_and_import(
    importer, repo, session_factory
):
    load_bundle(importer, _characterised(_house_v3(importer, repo)))

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    part_of = by_key(exported["predicates"], "identifier", "part_of")
    assert (part_of["inverse"], part_of["transitive"], part_of["reflexive"]) == (
        "has_part",
        True,
        True,
    )
    assert (part_of["symmetric"], part_of["functional"]) == (False, False)


def test_a_new_predicate_is_created_with_them(importer, repo):
    exported = _house_v3(importer, repo)
    exported["predicates"].append(
        {"identifier": "next_to", "inverse": "next_to", "symmetric": True}
    )

    load_bundle(importer, exported)

    predicate = repo.get_predicate_by_identifier(_taxonomy_id(repo, "house"), "next_to")
    assert (predicate.inverse, predicate.symmetric, predicate.transitive) == (
        "next_to",
        True,
        False,
    )


def test_a_v3_bundle_clears_an_inverse(importer, repo):
    load_bundle(importer, _characterised(_house_v3(importer, repo)))
    exported = BundleExporter(repo).export(_taxonomy_id(repo, "house"))
    by_key(exported["predicates"], "identifier", "part_of").update(inverse=None, transitive=False)

    plan = load_bundle(importer, exported)

    assert plan.kind("predicate").updated == 1
    part_of = repo.get_predicate_by_identifier(_taxonomy_id(repo, "house"), "part_of")
    assert (part_of.inverse, part_of.transitive, part_of.reflexive) == (None, False, True)


def test_a_v2_bundle_leaves_them_as_they_are(importer, repo):
    load_bundle(importer, _characterised(_house_v3(importer, repo)))
    v2 = BundleExporter(repo).export(_taxonomy_id(repo, "house"))
    v2["version"] = 2
    for predicate in v2["predicates"]:
        for name in ("inverse", "transitive", "symmetric", "reflexive", "functional"):
            del predicate[name]

    plan = load_bundle(importer, v2)

    assert plan.kind("predicate").updated == 0
    part_of = repo.get_predicate_by_identifier(_taxonomy_id(repo, "house"), "part_of")
    assert (part_of.inverse, part_of.transitive) == ("has_part", True)


@pytest.mark.parametrize(
    "change", [{"inverse": "Has Part"}, {"inverse": 3}, {"transitive": "yes"}]
)
def test_a_bad_value_refuses_the_bundle(importer, repo, change):
    exported = _house_v3(importer, repo)
    by_key(exported["predicates"], "identifier", "part_of").update(change)

    with pytest.raises(BundleError, match="part_of"):
        importer.import_bundle(exported)


def test_they_appear_in_the_owl_export(importer, repo):
    load_bundle(importer, _characterised(_house_v3(importer, repo)))
    taxonomy_id = _taxonomy_id(repo, "house")

    exported = OWLSerializer(repo).serialize(
        SerializationScope(scope_type=SerializationScopeType.TAXONOMY, taxonomy_id=taxonomy_id)
    )

    graph = Graph().parse(data=exported, format="turtle")
    part_of_types = [
        p for p in repo.list_property_definitions(taxonomy_id=taxonomy_id, limit=None)
        if p.canonical_predicate == "part_of"
    ]
    assert part_of_types
    for prop in part_of_types:
        uri = OWLSerializer(repo)._entity_uri(prop.id)
        types = set(graph.objects(uri, RDF.type))
        assert {OWL.ObjectProperty, OWL.TransitiveProperty, OWL.ReflexiveProperty} <= types
        assert OWL.FunctionalProperty not in types
        inverse = graph.value(uri, OWL.inverseOf)
        assert graph.value(inverse, RDFS.label) == Literal("has_part")
        # The inverse isn't declared a property, so an import doesn't make it a type.
        assert (inverse, RDF.type, OWL.ObjectProperty) not in graph
