"""
Integration tests (#2030): bundle v3 classes carry `standard_reference`,
`evidence_signals` and `distinguish_from`, and attributes their `schema`, as
optional keys. They round-trip through export and import, an entry without a
key leaves the field alone, and a bad value refuses the bundle.
"""

import copy

import pytest

from domain.interchange.bundle import BundleError, BundleExporter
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

SCHEMA = {"items": {"type": "string"}, "minItems": 1}


def _house(importer, repo):
    load_bundle(importer, house_with_kits())
    return BundleExporter(repo).export(_taxonomy_id(repo, "house"))


def _defined(exported):
    """The House export with one class defined, and one attribute given a schema."""
    bundle = copy.deepcopy(exported)
    tool = by_key(bundle["classes"], "identifier", "house_resource_tool")
    tool.update(
        standard_reference="Tools Standard 4.2 clause 7",
        evidence_signals=["is held in a hand", "has a handle"],
        distinguish_from=[{"class": "house_activity", "when": "the thing is done, not held"}],
    )
    activity = by_key(bundle["classes"], "identifier", "house_activity")
    attribute = by_key(activity["attributes"], "identifier", "house_estimate_minutes")
    attribute["schema"] = SCHEMA
    return bundle


def test_an_export_without_definitions_lists_none(importer, repo):
    exported = _house(importer, repo)

    for cls in exported["classes"]:
        assert not {"standard_reference", "evidence_signals", "distinguish_from"} & set(cls)
        for attribute in cls.get("attributes", []):
            assert "schema" not in attribute


def test_definitions_round_trip_through_import_and_export(importer, repo, session_factory):
    load_bundle(importer, _defined(_house(importer, repo)))

    tool = repo.get_by_identifier("house_resource_tool")
    activity = repo.get_by_identifier("house_activity")
    assert tool.standard_reference == "Tools Standard 4.2 clause 7"
    assert tool.evidence_signals == ["is held in a hand", "has a handle"]
    assert tool.distinguish_from == [
        {"class_id": activity.id, "when": "the thing is done, not held"}
    ]

    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    tool_spec = by_key(exported["classes"], "identifier", "house_resource_tool")
    assert tool_spec["standard_reference"] == "Tools Standard 4.2 clause 7"
    assert tool_spec["evidence_signals"] == ["is held in a hand", "has a handle"]
    assert tool_spec["distinguish_from"] == [
        {"class": "house_activity", "when": "the thing is done, not held"}
    ]
    activity_spec = by_key(exported["classes"], "identifier", "house_activity")
    attribute = by_key(activity_spec["attributes"], "identifier", "house_estimate_minutes")
    assert attribute["schema"] == SCHEMA


def test_new_classes_can_name_each_other_and_carry_definitions(importer, repo, session_factory):
    base = _house(importer, repo)
    bundle = copy.deepcopy(base)
    template = by_key(bundle["classes"], "identifier", "house_resource_tool")
    for name, other in (("house_widget", "house_gadget"), ("house_gadget", "house_widget")):
        bundle["classes"].append(
            {
                **{k: template[k] for k in ("scheme", "derived", "constraints")},
                "identifier": name,
                "title": name,
                "description": None,
                "standard_reference": f"Standard for {name}",
                "evidence_signals": ["a signal"],
                "distinguish_from": [{"class": other, "when": f"it is not a {other}"}],
            }
        )

    load_bundle(importer, bundle)

    widget = repo.get_by_identifier("house_widget")
    gadget = repo.get_by_identifier("house_gadget")
    assert widget.distinguish_from == [{"class_id": gadget.id, "when": "it is not a house_gadget"}]
    assert gadget.distinguish_from == [{"class_id": widget.id, "when": "it is not a house_widget"}]
    assert widget.standard_reference == "Standard for house_widget"
    _assert_round_trip_writes_nothing(importer, repo, session_factory, _taxonomy_id(repo, "house"))


def test_a_distinguish_from_entry_with_unknown_keys_is_read_without_them(importer, repo):
    exported = _house(importer, repo)
    load_bundle(importer, _defined(exported))
    bundle = _house(importer, repo)
    tool = by_key(bundle["classes"], "identifier", "house_resource_tool")
    tool["distinguish_from"][0]["note"] = "a producer's own key"

    plan = load_bundle(importer, bundle)

    assert plan.changed == 0
    assert repo.get_by_identifier("house_resource_tool").distinguish_from


def test_a_bundle_without_the_keys_leaves_them(importer, repo):
    exported = _house(importer, repo)
    load_bundle(importer, _defined(exported))

    plan = load_bundle(importer, exported)

    assert plan.changed == 0
    tool = repo.get_by_identifier("house_resource_tool")
    assert tool.standard_reference and tool.evidence_signals and tool.distinguish_from
    attribute = repo.list_attribute_definitions(
        repo.get_by_identifier("house_activity").id, limit=None
    )
    assert any(
        r.metadata and r.metadata.get("schema") == SCHEMA
        for a in attribute
        for r in a.external_references
    )


def test_empty_values_clear_them(importer, repo):
    defined = _defined(_house(importer, repo))
    load_bundle(importer, defined)
    cleared = copy.deepcopy(defined)
    tool = by_key(cleared["classes"], "identifier", "house_resource_tool")
    tool.update(standard_reference=None, evidence_signals=[], distinguish_from=[])
    activity = by_key(cleared["classes"], "identifier", "house_activity")
    by_key(activity["attributes"], "identifier", "house_estimate_minutes")["schema"] = None

    plan = load_bundle(importer, cleared)

    assert plan.kind("class").updated == 1
    tool = repo.get_by_identifier("house_resource_tool")
    assert (tool.standard_reference, tool.evidence_signals, tool.distinguish_from) == (None, [], [])
    exported = BundleExporter(repo).export(_taxonomy_id(repo, "house"))
    activity_spec = by_key(exported["classes"], "identifier", "house_activity")
    assert "schema" not in by_key(
        activity_spec["attributes"], "identifier", "house_estimate_minutes"
    )


@pytest.mark.parametrize(
    "change",
    [
        {"distinguish_from": [{"class": "nowhere", "when": "x"}]},
        {"distinguish_from": [{"class": "house_resource_tool", "when": "x"}]},
        {"distinguish_from": [{"class": "house_activity"}]},
        {"distinguish_from": "house_activity"},
        {"evidence_signals": "a signal"},
        {"standard_reference": 4},
    ],
)
def test_a_bad_value_refuses_the_bundle(importer, repo, change):
    bundle = _house(importer, repo)
    by_key(bundle["classes"], "identifier", "house_resource_tool").update(change)

    with pytest.raises(BundleError):
        load_bundle(importer, bundle)


def test_a_bad_schema_refuses_the_bundle(importer, repo):
    bundle = _defined(_house(importer, repo))
    activity = by_key(bundle["classes"], "identifier", "house_activity")
    by_key(activity["attributes"], "identifier", "house_estimate_minutes")["schema"] = "string"

    with pytest.raises(BundleError):
        load_bundle(importer, bundle)
