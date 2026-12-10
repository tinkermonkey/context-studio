"""
Integration tests (#1893): a v3 bundle's `previous_identifiers` let a renamed
class, attribute, relationship type or predicate re-import as an update of the
same entity (never a delete plus a create), and its `revision` is recorded on
the import proposal. Exports list neither; a v2 bundle still imports.
"""

import copy

import pytest

from domain.interchange.bundle import BundleError, BundleExporter
from domain.ontology.value_objects import DataPropertyValue, ExternalReference, SourceRevision

from domain.versioning.proposal_document import export_document
from domain.versioning.proposals import OperationStatus, OperationType
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.integration.interchange.test_bundle import (  # noqa: F401 - fixtures
    _assert_round_trip_writes_nothing,
    _workspace,
    build_bundle_importer,
    _taxonomy_id,
    by_key,
    house_with_kits,
    importer,
    load_bundle,
    repo,
    service,
    session_factory,
)
from tests.utils.reverted_proposals import revert

REVISION = {"repo": "tinkermonkey/house", "commit": "abc1234", "version": "3.1.0"}


@pytest.fixture()
def house(importer, repo):
    """House with kits loaded; returns its v3 export."""
    load_bundle(importer, house_with_kits())
    return BundleExporter(repo).export(_taxonomy_id(repo, "house"))


def _renamed(entries, old, new):
    entry = by_key(entries, "identifier", old)
    entry.update(identifier=new, previous_identifiers=[old])
    return entry


def _rename_class(bundle, old, new):
    """Rename a class and every reference to it in the bundle."""
    _renamed(bundle["classes"], old, new)
    for cls in bundle["classes"]:
        if cls.get("parent") == old:
            cls["parent"] = new
    for prop in bundle["properties"]:
        for end in ("domain", "range"):
            if prop[end] == old:
                prop[end] = new
    for individual in bundle["individuals"]:
        individual["classes"] = [new if c == old else c for c in individual["classes"]]


def _titles(repo, class_id):
    return sorted(i.title for i in repo.list_individuals(class_id=class_id, limit=None))


def _operations(plan):
    return [(o.op, o.kind.value) for o in plan.operations]


def test_a_renamed_class_is_updated_and_keeps_what_it_has(importer, repo, house):
    tool = repo.get_by_identifier("house_resource_tool")
    activity = repo.get_by_identifier("house_activity")
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_resource_implement")
    _rename_class(renamed, "house_activity", "house_work")

    plan = load_bundle(importer, renamed)

    assert plan.kind("class").updated == 2
    assert (plan.kind("class").created, plan.deletes) == (0, [])
    implement = repo.get_by_identifier("house_resource_implement")
    assert implement.id == tool.id
    assert repo.get_by_identifier("house_resource_tool") is None
    assert _titles(repo, tool.id) == ["Hammer", "Level"]
    work = repo.get_by_identifier("house_work")
    assert work.id == activity.id
    assert {a.identifier for a in repo.list_attribute_definitions(activity.id)} >= {
        "house_estimate_minutes"
    }
    requires = repo.get_property_definition_by_identifier("house_activity_requires_resource")
    assert requires.domain_class_id == activity.id
    # The renamed bundle now matches: a second import plans nothing.
    assert load_bundle(importer, renamed).changed == 0


def test_a_renamed_class_takes_its_source_reference_with_it(importer, repo, service, house):
    tool = repo.get_by_identifier("house_resource_tool")
    source = ExternalReference(source=house["source"], identifier="house_resource_tool")
    dr = ExternalReference(source="documentation_robotics", identifier="house.tool")
    service.update_class(tool.id, external_references=[source, dr])
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_resource_implement")

    load_bundle(importer, renamed)

    assert [r.identifier for r in repo.get_class(tool.id).external_references] == [
        "house_resource_implement",
        "house.tool",
    ]


def test_a_rename_and_a_scheme_move_together(importer, repo, house):
    tool = repo.get_by_identifier("house_resource_tool")
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_implement")
    implement = by_key(renamed["classes"], "identifier", "house_implement")
    implement.update(scheme="house_records", parent=None)

    plan = load_bundle(importer, renamed)

    assert ("move", "class") in {(o.op.value, o.kind.value) for o in plan.operations}
    assert plan.kind("class").created == 0
    moved = repo.get_class(tool.id)
    assert (moved.identifier, moved.concept_scheme_id, moved.parent_class_id) == (
        "house_implement",
        repo.get_by_identifier("house_records").id,
        None,
    )
    assert _titles(repo, tool.id) == ["Hammer", "Level"]


def test_a_renamed_class_attribute_keeps_its_values(importer, repo, service, house):
    activity = repo.get_by_identifier("house_activity")
    vacuuming = next(
        i for i in repo.list_individuals(class_id=activity.id, limit=None) if i.title == "Vacuuming"
    )
    service.update_individual(
        vacuuming.id, data_properties=[DataPropertyValue("house_estimate_minutes", 30)]
    )
    renamed = copy.deepcopy(house)
    cls = by_key(renamed["classes"], "identifier", "house_activity")
    _renamed(cls["attributes"], "house_estimate_minutes", "house_minutes")

    plan = load_bundle(importer, renamed)

    assert plan.kind("attribute").updated == 1
    assert (plan.kind("attribute").created, plan.deletes) == (0, [])
    assert "house_minutes" in {a.identifier for a in repo.list_attribute_definitions(activity.id)}
    values = repo.get_individual(vacuuming.id).data_properties
    assert [(v.property_identifier, v.value) for v in values] == [("house_minutes", 30)]
    assert load_bundle(importer, renamed).changed == 0


def test_a_renamed_edge_attribute_keeps_its_values(importer, repo, house):
    renamed = copy.deepcopy(house)
    requires = by_key(renamed["properties"], "identifier", "house_activity_requires_resource")
    _renamed(requires["attributes"], "quantity", "count")
    for rel in renamed["relationships"]:
        if "quantity" in rel.get("attributes", {}):
            rel["attributes"]["count"] = rel["attributes"].pop("quantity")

    plan = load_bundle(importer, renamed)

    assert (plan.kind("attribute").created, plan.deletes) == (0, [])
    assert plan.kind("relationship").updated == 0
    hammer = by_key(
        BundleExporter(repo).export(_taxonomy_id(repo, "house"))["relationships"],
        "target",
        "kit_hammer",
    )
    assert hammer["attributes"] == {"count": 1, "unit": "each"}
    assert load_bundle(importer, renamed).changed == 0


def test_a_renamed_relationship_type_keeps_its_relationships(importer, repo, house):
    requires = repo.get_property_definition_by_identifier("house_activity_requires_resource")
    before = len(repo.list_relationships(property_id=requires.id, limit=None))
    renamed = copy.deepcopy(house)
    _renamed(renamed["properties"], "house_activity_requires_resource", "house_activity_needs")
    for rel in renamed["relationships"]:
        if rel["property"] == "house_activity_requires_resource":
            rel["property"] = "house_activity_needs"

    plan = load_bundle(importer, renamed)

    assert plan.kind("property").updated == 1
    assert (plan.kind("property").created, plan.kind("relationship").created) == (0, 0)
    needs = repo.get_property_definition_by_identifier("house_activity_needs")
    assert needs.id == requires.id
    assert len(repo.list_relationships(property_id=requires.id, limit=None)) == before
    assert load_bundle(importer, renamed).changed == 0


def test_a_renamed_predicate_keeps_its_relationship_types(importer, repo, house):
    renamed = copy.deepcopy(house)
    _renamed(renamed["predicates"], "depends_on", "waits_for")
    for prop in renamed["properties"]:
        if prop["predicate"] == "depends_on":
            prop["predicate"] = "waits_for"

    plan = load_bundle(importer, renamed)

    assert plan.kind("property").updated == 0
    taxonomy_id = _taxonomy_id(repo, "house")
    assert repo.get_predicate_by_identifier(taxonomy_id, "depends_on") is None
    assert repo.get_predicate_by_identifier(taxonomy_id, "waits_for") is not None
    depends = repo.get_property_definition_by_identifier("house_task_depends_on_task")
    assert depends.canonical_predicate == "waits_for"
    assert load_bundle(importer, renamed).changed == 0


def test_an_applied_rename_reverts(importer, repo, house):
    tool = repo.get_by_identifier("house_resource_tool")
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_implement")
    requires = by_key(renamed["properties"], "identifier", "house_activity_requires_resource")
    _renamed(requires["attributes"], "quantity", "count")
    for rel in renamed["relationships"]:
        if "quantity" in rel.get("attributes", {}):
            rel["attributes"]["count"] = rel["attributes"].pop("quantity")
    result = importer.import_bundle(renamed)
    pending = [o.id for o in result.proposal.pending if o.op is not OperationType.DELETE]
    importer._proposals.apply(result.proposal.id, pending)

    revert(importer._proposals, result.proposal.id)

    assert repo.get_class(tool.id).identifier == "house_resource_tool"
    exported = BundleExporter(repo).export(_taxonomy_id(repo, "house"))
    assert by_key(exported["relationships"], "target", "kit_hammer")["attributes"] == {
        "quantity": 1,
        "unit": "each",
    }
    assert exported == house


def test_a_rename_proposal_document_names_targets_as_they_were(importer, repo, house):
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_implement")
    requires = by_key(renamed["properties"], "identifier", "house_activity_requires_resource")
    _renamed(requires["attributes"], "quantity", "count")
    for rel in renamed["relationships"]:
        if "quantity" in rel.get("attributes", {}):
            rel["attributes"]["count"] = rel["attributes"].pop("quantity")
    result = importer.import_bundle(renamed)
    pending = [o.id for o in result.proposal.pending if o.op is not OperationType.DELETE]
    applied = importer._proposals.apply(result.proposal.id, pending)

    document = export_document(applied, repo)

    renames = {
        o["kind"]: (o["target"], o["fields"]["identifier"])
        for o in document["operations"]
        if "identifier" in o.get("fields", {})
    }
    assert renames["class"] == ("house_resource_tool", "house_implement")
    assert renames["attribute"][0].endswith(".quantity")
    assert renames["attribute"][1] == "count"


def _apply(importer, bundle, deletes=False):
    result = importer.import_bundle(bundle)
    chosen = [o.id for o in result.proposal.pending if deletes or o.op is not OperationType.DELETE]
    return importer._proposals.apply(result.proposal.id, chosen)


def _edge_renamed(bundle):
    requires = by_key(bundle["properties"], "identifier", "house_activity_requires_resource")
    _renamed(requires["attributes"], "quantity", "count")
    for rel in bundle["relationships"]:
        if "quantity" in rel.get("attributes", {}):
            rel["attributes"]["count"] = rel["attributes"].pop("quantity")


def test_a_reversal_proposal_undoes_a_landed_rename(importer, repo, house):
    tool = repo.get_by_identifier("house_resource_tool")
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_implement")
    _edge_renamed(renamed)
    proposals = importer._proposals
    applied = _apply(importer, renamed)
    proposals.mark_landed(applied.id, SourceRevision(commit="abc1234"))

    reversal = proposals.propose_reversal(applied.id)
    proposals.apply(reversal.id, [o.id for o in reversal.pending])

    assert repo.get_class(tool.id).identifier == "house_resource_tool"
    exported = BundleExporter(repo).export(_taxonomy_id(repo, "house"))
    assert by_key(exported["relationships"], "target", "kit_hammer")["attributes"] == {
        "quantity": 1,
        "unit": "each",
    }


def test_a_reversal_fails_when_the_old_name_was_taken_since(importer, repo, service, house):
    tool = repo.get_by_identifier("house_resource_tool")
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_implement")
    applied = _apply(importer, renamed)
    service.create_class(tool.concept_scheme_id, "Tool again", identifier="house_resource_tool")

    reversal = revert(importer._proposals, applied.id)

    [rename_back] = [o for o in reversal.operations if o.target_id == tool.id]
    assert rename_back.status is OperationStatus.FAILED
    assert "house_resource_tool" in rename_back.reason
    assert repo.get_class(tool.id).identifier == "house_implement"


def test_restoring_an_attribute_whose_name_its_owner_reused_fails(importer, repo, service, house):
    activity = repo.get_by_identifier("house_activity")
    dropped = copy.deepcopy(house)
    cls = by_key(dropped["classes"], "identifier", "house_activity")
    cls["attributes"] = [
        a for a in cls["attributes"] if a["identifier"] != "house_estimate_minutes"
    ]
    applied = _apply(importer, dropped, deletes=True)
    service.create_attribute_definition(
        activity.id, "house_estimate_minutes", "Estimate", "integer"
    )

    reversal = revert(importer._proposals, applied.id)

    [restore] = [o for o in reversal.operations if o.op is OperationType.CREATE]
    assert restore.status is OperationStatus.FAILED
    assert "house_estimate_minutes" in restore.reason


def test_an_old_name_may_be_reused_once_the_workspace_has_dropped_it(importer, repo, house):
    tool = repo.get_by_identifier("house_resource_tool")
    renamed = copy.deepcopy(house)
    _rename_class(renamed, "house_resource_tool", "house_implement")
    load_bundle(importer, renamed)
    reused = copy.deepcopy(renamed)
    reused["classes"].append(
        {"identifier": "house_resource_tool", "scheme": "house_vocabulary", "title": "Hand tool"}
    )

    plan = load_bundle(importer, reused)

    assert (plan.kind("class").created, plan.kind("class").updated) == (1, 0)
    assert repo.get_by_identifier("house_implement").id == tool.id
    assert repo.get_by_identifier("house_resource_tool").id != tool.id


def test_a_rename_onto_another_kinds_identifier_is_refused(importer, house):
    bundle = copy.deepcopy(house)
    _rename_class(bundle, "house_resource_tool", "house_task_depends_on_task")

    with pytest.raises(BundleError, match="another entity has"):
        importer.import_bundle(bundle)


def test_a_v3_bundle_round_trips(importer, repo, session_factory, house):
    exported = _assert_round_trip_writes_nothing(
        importer, repo, session_factory, _taxonomy_id(repo, "house")
    )

    assert "revision" not in exported
    for kind in ("predicates", "classes", "properties"):
        assert all("previous_identifiers" not in e for e in exported[kind])
    for entry in exported["classes"] + exported["properties"]:
        assert all("previous_identifiers" not in a for a in entry.get("attributes", []))


@pytest.mark.parametrize(
    "rename, message",
    [
        # A previous identifier that is another entry's current one.
        (
            lambda b: by_key(b["classes"], "identifier", "house_resource_tool").update(
                previous_identifiers=["house_activity"]
            ),
            "house_activity",
        ),
        # Two entries claim the same entity.
        (
            lambda b: (
                _rename_class(b, "house_resource_tool", "house_implement"),
                b["classes"].append(
                    {
                        "identifier": "house_gadget",
                        "scheme": "house_vocabulary",
                        "title": "Gadget",
                        "previous_identifiers": ["house_resource_tool"],
                    }
                ),
            ),
            "both claim",
        ),
        # Not a list of strings.
        (
            lambda b: by_key(b["predicates"], "identifier", "depends_on").update(
                previous_identifiers="blocks"
            ),
            "previous_identifiers",
        ),
    ],
)
def test_an_ambiguous_previous_identifier_is_refused(importer, house, rename, message):
    bundle = copy.deepcopy(house)
    rename(bundle)

    with pytest.raises(BundleError, match=message):
        importer.import_bundle(bundle)


def test_a_previous_identifier_matching_two_entities_is_refused(importer, repo, house):
    bundle = copy.deepcopy(house)
    # Both the tool class and the activity class are still in the workspace: one
    # new class may not claim both.
    for old in ("house_resource_tool", "house_activity"):
        bundle["classes"] = [c for c in bundle["classes"] if c["identifier"] != old]
    bundle["classes"].append(
        {
            "identifier": "house_merged",
            "scheme": "house_vocabulary",
            "title": "Merged",
            "previous_identifiers": ["house_resource_tool", "house_activity"],
        }
    )

    with pytest.raises(BundleError, match="house_merged"):
        importer.import_bundle(bundle)


def test_the_revision_is_recorded_on_the_proposal(importer, repo, house):
    bundle = copy.deepcopy(house)
    bundle["revision"] = REVISION
    by_key(bundle["classes"], "identifier", "house_resource_tool")["title"] = "Tools"

    dry = importer.import_bundle(bundle, dry_run=True)
    real = importer.import_bundle(bundle)

    for proposal in (dry.proposal, real.proposal):
        revision = proposal.source_revision
        assert (revision.repo, revision.commit, revision.spec_version) == (
            "tinkermonkey/house",
            "abc1234",
            "3.1.0",
        )


def test_a_dry_run_of_a_new_taxonomy_records_the_revision(house, tmp_path):
    bundle = copy.deepcopy(house)
    bundle["revision"] = REVISION
    factory = _workspace(tmp_path / "other.db")

    result = build_bundle_importer(factory, FakeEmbeddingService()).import_bundle(
        bundle, dry_run=True
    )

    factory.kw["bind"].dispose()
    assert result.taxonomy_created
    assert result.proposal.source_revision.commit == "abc1234"


@pytest.mark.parametrize(
    "revision",
    ["abc1234", {"commit": 7}],
)
def test_a_malformed_revision_is_refused(importer, house, revision):
    bundle = copy.deepcopy(house)
    bundle["revision"] = revision

    with pytest.raises(BundleError, match="revision"):
        importer.import_bundle(bundle)


def test_a_revision_with_unknown_keys_is_read_without_them(importer, house):
    bundle = copy.deepcopy(house)
    bundle["revision"] = {**REVISION, "branch": "main"}
    by_key(bundle["classes"], "identifier", "house_resource_tool")["title"] = "Tools"

    result = importer.import_bundle(bundle, dry_run=True)

    assert result.proposal.source_revision.commit == "abc1234"


def test_a_v2_bundle_still_imports(importer, repo, house):
    bundle = copy.deepcopy(house)
    bundle["version"] = 2
    by_key(bundle["classes"], "identifier", "house_resource_tool")["title"] = "Tools"

    plan = load_bundle(importer, bundle)

    assert plan.kind("class").updated == 1
    assert repo.get_by_identifier("house_resource_tool").title == "Tools"
