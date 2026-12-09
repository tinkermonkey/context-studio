"""
Integration tests (#1756): a v2 bundle's `mappings` section is planned as
`mapping` and `mapping_rule` operations on the bundle's taxonomy, through real
SQLite wired as in app.py, and #1757's round trip: export dr_spec, import it with
the C4 bundle into an empty workspace, and get the same mapping back.
"""

import copy
import json
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.events.in_process import InProcessEventPublisher
from adapters.persistence.sqlite.change_repo import SQLiteChangeRepository
from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.mapping_repo import SQLiteMappingRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from adapters.persistence.sqlite.proposal_repo import SQLiteChangeProposalRepository
from adapters.persistence.sqlite.transaction import SharedSessionFactory, SqliteTransactionScope
from domain.interchange.bundle import BundleError, BundleExporter, plan_bundle
from domain.interchange.mapping_export import MappingBundleExporter
from domain.mapping.services import MappingService
from domain.ontology.services import OntologyService
from domain.versioning.bundle_import import BundleImportService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import OperationStatus, OperationType, ProposalStatus
from domain.versioning.revert_service import RevertService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.utils.change_recording import wire_change_recorder
from tests.utils.reverted_proposals import revert

C4_BUNDLE = Path(__file__).parent.parent / "fixtures" / "bundles" / "c4.bundle.json"


@pytest.fixture()
def session_factory():
    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'local.db'}")
        Base.metadata.create_all(engine)
        yield sessionmaker(bind=engine)
        engine.dispose()


class Workspace:
    """An empty workspace wired as in app.py: ontology, mappings, proposals and bundle import."""

    def __init__(self, session_factory):
        shared = SharedSessionFactory(session_factory)
        self.repo = SQLiteOntologyRepository(session_factory=shared)
        changes = SQLiteChangeRepository(session_factory=shared)
        publisher = InProcessEventPublisher()
        wire_change_recorder(publisher, changes)
        self.ontology = OntologyService(self.repo, FakeEmbeddingService(), publisher)
        self.mapping_repo = SQLiteMappingRepository(shared)
        self.mappings = MappingService(self.mapping_repo, self.repo, publisher)
        self.proposals = ProposalService(
            SQLiteChangeProposalRepository(shared),
            self.ontology,
            self.repo,
            RevertService(
                change_repo=changes,
                ontology_repo=self.repo,
                transaction_scope=SqliteTransactionScope(shared),
                mapping_repo=self.mapping_repo,
            ),
            transaction_scope=SqliteTransactionScope(shared),
            mapping_service=self.mappings,
        )
        self.importer = BundleImportService(
            self.proposals, self.ontology, self.repo, self.mapping_repo
        )
        self.exporter = BundleExporter(
            self.repo, MappingBundleExporter(self.repo, self.mapping_repo)
        )

    def import_bundle(self, bundle, **kwargs):
        return self.importer.import_bundle(copy.deepcopy(bundle), **kwargs)

    def taxonomy(self, identifier):
        return self.repo.get_by_identifier(identifier)

    def export(self, identifier):
        return self.exporter.export(self.taxonomy(identifier).id)

    def class_id(self, identifier):
        return self.repo.get_by_identifier(identifier).id

    def dr_mapping_id(self):
        return self.mapping_repo.list_mappings(self.taxonomy("dr_spec").id)[0].id


def c4_bundle():
    return json.loads(C4_BUNDLE.read_text())


def dr_bundle():
    """A dr_spec bundle (v2) with a C4 mapping, as DR's translation of its own mapping would give."""
    rules = [
        {
            "kind": "element",
            "identifier": "persona-is-person",
            "description": "A persona is a person",
            "params": {"source_class": "persona", "target_class": "c4:c4_person"},
            "curation": {"justification": "semapv:ManualMappingCuration", "confidence": 0.9},
        },
        {
            "kind": "element",
            "params": {
                "source_class": "actor",
                "target_class": "c4:c4_person",
                "when": {"attribute": "actor.type", "in": ["human"]},
                "set": [{"attribute": "c4:c4_container.technology", "value": "people"}],
            },
        },
        {
            "kind": "element",
            "params": {"source_class": "actor", "target_class": "c4:c4_external_system"},
        },
        {
            "kind": "relationship",
            "params": {"predicate": "serves", "target_relation": "c4:uses", "direction": "flip"},
        },
    ]
    return {
        "format": "context-studio-bundle",
        "version": 2,
        "source": "dr_spec",
        "taxonomy": {"identifier": "dr_spec", "title": "DR spec"},
        "schemes": [{"identifier": "security", "title": "Security"}],
        "predicates": [{"identifier": "serves", "title": "serves"}],
        "classes": [
            {
                "identifier": "actor",
                "scheme": "security",
                "title": "Actor",
                "attributes": [
                    {
                        "identifier": "type",
                        "title": "Type",
                        "datatype": "string",
                        "allowed_values": ["human", "system"],
                    }
                ],
            },
            {"identifier": "persona", "scheme": "security", "title": "Persona"},
        ],
        "properties": [],
        "mappings": [
            {
                "identifier": "c4",
                "title": "DR spec as C4",
                "description": None,
                "target": "c4",
                "settings": {"merge_by_name": ["c4:c4_person"]},
                "rules": rules,
            }
        ],
    }


@pytest.fixture()
def workspace(session_factory):
    workspace = Workspace(session_factory)
    workspace.import_bundle(c4_bundle(), apply=True)
    return workspace


def landed(result):
    """The import's proposal, every operation of which was applied."""
    assert result.proposal is not None
    assert {o.status for o in result.proposal.operations} == {OperationStatus.APPLIED}, [
        o.reason for o in result.proposal.operations
    ]
    return result.proposal


def test_a_bundle_carrying_a_mapping_onto_c4_imports_whole(workspace):
    result = workspace.import_bundle(dr_bundle(), apply=True)

    proposal = landed(result)
    kinds = [o.kind.value for o in proposal.operations]
    assert kinds.count("mapping") == 1
    assert kinds.count("mapping_rule") == 4
    assert result.plan.counts["mapping"].created == 1
    assert result.plan.counts["mapping_rule"].created == 4
    (mapping,) = workspace.mapping_repo.list_mappings(workspace.taxonomy("dr_spec").id)
    assert mapping.target_taxonomy_id == workspace.taxonomy("c4").id
    assert mapping.settings == {"merge_by_name": [workspace.class_id("c4_person")]}
    rules = workspace.mapping_repo.list_rules(mapping.id)
    assert [(r.kind.value, r.position, r.identifier) for r in rules] == [
        ("element", 0, "persona-is-person"),
        ("element", 1, None),
        ("element", 2, None),
        ("relationship", 0, None),
    ]
    assert rules[1].params["target_class"] == workspace.class_id("c4_person")
    assert rules[0].curation.confidence == 0.9
    assert workspace.export("dr_spec")["mappings"] == dr_bundle()["mappings"]


def test_the_mapping_waits_for_review_when_the_import_is_not_applied(workspace):
    result = workspace.import_bundle(dr_bundle())

    assert result.proposal is not None
    assert workspace.mapping_repo.list_mappings(workspace.taxonomy("dr_spec").id) == []


def test_a_dry_run_reimport_proposes_nothing(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))

    result = workspace.import_bundle(dr_bundle(), dry_run=True)

    assert result.plan.operations == []
    assert result.proposal is None
    assert result.plan.counts["mapping"].unchanged == 1
    assert result.plan.counts["mapping_rule"].unchanged == 4


def test_one_changed_rule_comes_back_as_a_one_operation_proposal(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    changed = dr_bundle()
    changed["mappings"][0]["rules"][0]["params"]["target_class"] = "c4:c4_software_system"

    result = workspace.import_bundle(changed, dry_run=True)

    (operation,) = result.proposal.operations
    assert (operation.op, operation.kind.value) == (OperationType.UPDATE, "mapping_rule")
    assert operation.fields["params"]["target_class"] == workspace.class_id("c4_software_system")


def test_a_rule_without_an_identifier_whose_params_change_is_a_delete_and_a_create(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    changed = dr_bundle()
    changed["mappings"][0]["rules"][2]["params"]["target_class"] = "c4:c4_software_system"

    result = workspace.import_bundle(changed, dry_run=True)

    assert sorted((o.op.value, o.kind.value) for o in result.proposal.operations) == [
        ("create", "mapping_rule"),
        ("delete", "mapping_rule"),
    ]
    assert result.plan.counts["mapping_rule"].unchanged == 3


def test_a_rule_matches_by_identifier_even_when_its_params_change(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    changed = dr_bundle()
    rule = changed["mappings"][0]["rules"][0]
    rule["params"]["target_class"] = "c4:c4_external_system"
    rule["description"] = "Reworded"

    result = workspace.import_bundle(changed, dry_run=True)

    (operation,) = result.proposal.operations
    assert operation.op is OperationType.UPDATE
    assert set(operation.fields) == {"params", "description"}


def test_the_mapping_itself_changes_by_its_title_description_and_settings(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    changed = dr_bundle()
    changed["mappings"][0].update(title="DR as C4", description="Why", settings={})

    result = workspace.import_bundle(changed, dry_run=True)

    (operation,) = result.proposal.operations
    assert (operation.op, operation.kind.value) == (OperationType.UPDATE, "mapping")
    assert operation.fields == {"title": "DR as C4", "description": "Why", "settings": {}}


def test_reordered_rules_move_and_a_new_rule_is_created_at_its_place(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    changed = dr_bundle()
    rules = changed["mappings"][0]["rules"]
    rules[0], rules[2] = rules[2], rules[0]
    rules.insert(
        1,
        {
            "kind": "element",
            "params": {"source_class": "persona", "target_class": "c4:c4_external_system"},
        },
    )

    result = workspace.import_bundle(changed)
    workspace.proposals.apply(result.proposal.id, [o.id for o in result.proposal.operations])

    assert result.plan.deletes == []
    assert workspace.import_bundle(changed, dry_run=True).plan.operations == []
    assert workspace.export("dr_spec")["mappings"][0]["rules"] == rules


def test_a_rule_the_bundle_no_longer_lists_is_a_breaking_delete(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    smaller = dr_bundle()
    del smaller["mappings"][0]["rules"][1]

    result = workspace.import_bundle(smaller)

    (operation,) = result.proposal.operations
    assert (operation.op, operation.kind.value) == (OperationType.DELETE, "mapping_rule")
    assert operation.scope.value == "breaking"
    assert len(result.plan.deletes) == 1
    assert len(workspace.mapping_repo.list_rules(workspace.dr_mapping_id())) == 4


def test_a_mapping_the_bundle_does_not_list_is_left_alone(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    bundle = dr_bundle()
    bundle["mappings"] = []

    assert workspace.import_bundle(bundle, dry_run=True).plan.operations == []


def test_a_missing_target_taxonomy_refuses_the_bundle(session_factory):
    workspace = Workspace(session_factory)

    with pytest.raises(BundleError, match="'c4'.*not in the workspace.*import the target"):
        workspace.import_bundle(dr_bundle())
    assert workspace.taxonomy("dr_spec") is None


def test_names_that_do_not_resolve_are_reported_against_their_rules(workspace):
    bundle = dr_bundle()
    rules = bundle["mappings"][0]["rules"]
    rules[0]["params"]["source_class"] = "no_such_class"
    rules[1]["params"]["target_class"] = "c4:c4_nothing"
    rules[2]["params"]["target_class"] = "c4_person"  # not written behind its taxonomy
    rules[3]["params"]["predicate"] = "unserves"

    with pytest.raises(BundleError) as excinfo:
        workspace.import_bundle(bundle)

    message = str(excinfo.value)
    assert "mapping 'c4' element rule 'persona-is-person': source_class 'no_such_class'" in message
    assert "mapping 'c4' element rule #2: target_class 'c4:c4_nothing'" in message
    assert "mapping 'c4' element rule #3: target_class 'c4_person'" in message
    assert "mapping 'c4' relationship rule #1: predicate 'unserves'" in message
    assert workspace.taxonomy("dr_spec") is None


def test_a_malformed_rule_is_reported_against_its_rule(workspace):
    bundle = dr_bundle()
    bundle["mappings"][0]["rules"] = [{"kind": "element", "params": {"source_class": "actor"}}]

    with pytest.raises(BundleError, match="mapping 'c4' element rule #1: target_class is required"):
        workspace.import_bundle(bundle)


def test_a_mapping_cannot_move_to_another_target_taxonomy(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    other = {
        "format": "context-studio-bundle",
        "version": 2,
        "source": "other",
        "taxonomy": {"identifier": "other", "title": "Other"},
        "schemes": [{"identifier": "other_scheme", "title": "Other"}],
        "predicates": [{"identifier": "other_uses", "title": "uses"}],
        "classes": [],
    }
    workspace.import_bundle(other, apply=True)
    bundle = dr_bundle()
    bundle["mappings"][0].update(
        target="other",
        settings={},
        rules=[
            {
                "kind": "relationship",
                "params": {
                    "predicate": "serves",
                    "target_relation": "other:other_uses",
                    "direction": "keep",
                },
            }
        ],
    )

    with pytest.raises(BundleError, match="can't change"):
        workspace.import_bundle(bundle, dry_run=True)


def test_mappings_need_a_v2_bundle_and_a_workspace_that_plans_them(workspace):
    v1 = dr_bundle()
    v1["version"] = 1
    with pytest.raises(BundleError, match="v2 bundle"):
        workspace.import_bundle(v1, dry_run=True)

    with pytest.raises(BundleError, match="can't plan mappings"):
        plan_bundle(workspace.repo, dr_bundle())


def test_reverting_the_import_removes_the_mapping_again(workspace):
    proposal = landed(workspace.import_bundle(dr_bundle(), apply=True))

    revert(workspace.proposals, proposal.id)

    assert workspace.proposals.get(proposal.id).status is ProposalStatus.REVERSED
    assert workspace.mapping_repo.list_mappings(workspace.taxonomy("dr_spec").id) == []


def test_the_round_trip_gives_the_same_mapping_back(session_factory):
    """Export dr_spec; import it with the C4 bundle into an empty workspace (#1757)."""
    first = Workspace(session_factory)
    first.import_bundle(c4_bundle(), apply=True)
    first.import_bundle(dr_bundle(), apply=True)
    first.mappings.update_rule(
        first.mapping_repo.list_rules(first.dr_mapping_id())[1].id,
        curation={"justification": "semapv:ManualMappingCuration", "comment": "checked"},
    )
    exported = first.export("dr_spec")
    assert len(exported["mappings"][0]["rules"]) == 4

    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'second.db'}")
        Base.metadata.create_all(engine)
        try:
            second = Workspace(sessionmaker(bind=engine))
            second.import_bundle(c4_bundle(), apply=True)
            landed(second.import_bundle(exported, apply=True))

            assert second.export("dr_spec") == exported
            assert second.import_bundle(exported, dry_run=True).plan.operations == []
        finally:
            engine.dispose()


def test_a_rule_cannot_change_kind_under_the_same_identifier(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    changed = dr_bundle()
    rule = changed["mappings"][0]["rules"][0]
    rule["kind"] = "identity"
    rule["params"] = {"predicate": "serves", "target_class": "c4:c4_person"}

    with pytest.raises(BundleError, match="persona-is-person.*can't change kind"):
        workspace.import_bundle(changed, dry_run=True)


def test_a_class_leaves_with_the_rule_that_names_it(workspace):
    landed(workspace.import_bundle(dr_bundle(), apply=True))
    smaller = dr_bundle()
    smaller["classes"] = [c for c in smaller["classes"] if c["identifier"] != "persona"]
    del smaller["mappings"][0]["rules"][0]

    result = workspace.import_bundle(smaller)

    assert [(o.op.value, o.kind.value) for o in result.proposal.operations] == [
        ("delete", "mapping_rule"),
        ("delete", "class"),
    ]
    workspace.proposals.apply(result.proposal.id, [o.id for o in result.proposal.operations])
    assert workspace.import_bundle(smaller, dry_run=True).plan.operations == []
