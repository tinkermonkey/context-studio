"""
Integration tests (#2018): a bundle's mapping carries a placement rule (one instance
element per host of a relationship type) through import, review and export unchanged.

The taxonomies are two small invented ones, a source that has hosts and the things they
host and a target that has an instance of a hosted thing, so nothing here depends on
which vocabulary a client reads placements for.
"""

import copy
import json
import tempfile
from pathlib import Path

import pytest
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.connection import create_local_db_engine
from adapters.persistence.sqlite.models import Base
from domain.interchange.bundle import BundleError
from domain.versioning.proposals import (
    OperationDraft,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
    ProposalStatus,
)
from tests.integration.interchange.test_bundle_mappings_import import (
    Workspace,
    landed,
    session_factory,  # noqa: F401  (a fixture)
)
from tests.utils.reverted_proposals import revert

PLACEMENT = {
    "kind": "placement",
    "identifier": "service-on-host",
    "description": "A service on three hosts is three instances",
    "params": {
        "relationship_type": "host_hosts_service",
        "host": "source",
        "target_class": "place:service_instance",
    },
    "curation": {"justification": "semapv:ManualMappingCuration", "confidence": 0.8},
}


def placed_bundle():
    """The target: a taxonomy with the class a placement makes an instance of."""
    return {
        "format": "context-studio-bundle",
        "version": 2,
        "source": "place",
        "taxonomy": {"identifier": "place", "title": "Placed things"},
        "schemes": [{"identifier": "things", "title": "Things"}],
        "predicates": [],
        "classes": [{"identifier": "service_instance", "scheme": "things", "title": "Service"}],
        "properties": [],
        "mappings": [],
    }


def hosting_bundle():
    """The source: hosts, what they host, the relationship type between them, and a mapping."""
    return {
        "format": "context-studio-bundle",
        "version": 2,
        "source": "hosting",
        "taxonomy": {"identifier": "hosting", "title": "Hosting"},
        "schemes": [{"identifier": "infra", "title": "Infrastructure"}],
        "predicates": [{"identifier": "hosts", "title": "hosts"}],
        "classes": [
            {"identifier": "host", "scheme": "infra", "title": "Host"},
            {"identifier": "service", "scheme": "infra", "title": "Service"},
        ],
        "properties": [
            {
                "identifier": "host_hosts_service",
                "title": "host hosts service",
                "predicate": "hosts",
                "domain": "host",
                "range": "service",
            }
        ],
        "mappings": [
            {
                "identifier": "placed",
                "title": "Hosting as placed things",
                "description": None,
                "target": "place",
                "settings": {},
                "rules": [
                    {
                        "kind": "element",
                        "params": {
                            "source_class": "service",
                            "target_class": "place:service_instance",
                        },
                    },
                    copy.deepcopy(PLACEMENT),
                ],
            }
        ],
    }


@pytest.fixture()
def workspace(session_factory):  # noqa: F811
    workspace = Workspace(session_factory)
    workspace.import_bundle(placed_bundle(), apply=True)
    return workspace


def stored_rules(workspace):
    (mapping,) = workspace.mapping_repo.list_mappings(workspace.taxonomy("hosting").id)
    return workspace.mapping_repo.list_rules(mapping.id)


def test_a_placement_rule_imports_and_exports_unchanged(workspace):
    landed(workspace.import_bundle(hosting_bundle(), apply=True))

    (placement,) = [r for r in stored_rules(workspace) if r.kind.value == "placement"]
    assert placement.identifier == "service-on-host"
    assert placement.params == {
        "relationship_type": (
            workspace.repo.get_property_definition_by_identifier("host_hosts_service").id
        ),
        "host": "source",
        "target_class": workspace.class_id("service_instance"),
    }
    assert placement.curation.confidence == 0.8
    assert workspace.export("hosting")["mappings"] == hosting_bundle()["mappings"]


def test_a_placement_rule_waits_for_review_and_lands_when_applied(workspace):
    result = workspace.import_bundle(hosting_bundle())

    rule_operations = [o for o in result.proposal.operations if o.kind.value == "mapping_rule"]
    assert [o.fields["kind"] for o in rule_operations] == ["element", "placement"]
    placement = rule_operations[1]
    assert placement.op is OperationType.CREATE
    assert placement.fields["params"]["host"] == "source"
    assert workspace.mapping_repo.list_mappings(workspace.taxonomy("hosting").id) == []

    workspace.proposals.apply(result.proposal.id, [o.id for o in result.proposal.operations])

    assert workspace.proposals.get(result.proposal.id).status is ProposalStatus.DONE
    assert [r.kind.value for r in stored_rules(workspace)] == ["element", "placement"]
    assert workspace.export("hosting")["mappings"] == hosting_bundle()["mappings"]


def test_reimporting_the_same_bundle_proposes_nothing(workspace):
    landed(workspace.import_bundle(hosting_bundle(), apply=True))

    result = workspace.import_bundle(hosting_bundle(), dry_run=True)

    assert result.plan.operations == []
    assert result.plan.counts["mapping_rule"].unchanged == 2


def test_changing_the_host_end_comes_back_as_a_one_operation_proposal(workspace):
    landed(workspace.import_bundle(hosting_bundle(), apply=True))
    changed = hosting_bundle()
    changed["mappings"][0]["rules"][1]["params"]["host"] = "target"

    result = workspace.import_bundle(changed, dry_run=True)

    (operation,) = result.proposal.operations
    assert (operation.op, operation.kind.value) == (OperationType.UPDATE, "mapping_rule")
    assert operation.fields["params"]["host"] == "target"


def test_a_placement_rule_the_bundle_drops_is_a_breaking_delete(workspace):
    landed(workspace.import_bundle(hosting_bundle(), apply=True))
    smaller = hosting_bundle()
    del smaller["mappings"][0]["rules"][1]

    result = workspace.import_bundle(smaller)

    (operation,) = result.proposal.operations
    assert (operation.op, operation.kind.value) == (OperationType.DELETE, "mapping_rule")
    assert operation.scope.value == "breaking"


@pytest.mark.parametrize(
    "change, message",
    [
        (
            {"host": "both"},
            "mapping 'placed' placement rule 'service-on-host': host must be one of: source, target",
        ),
        (
            {"relationship_type": "no_such_type"},
            "mapping 'placed' placement rule 'service-on-host': relationship_type 'no_such_type'",
        ),
        (
            {"target_class": "service_instance"},  # not written behind its taxonomy
            "mapping 'placed' placement rule 'service-on-host': target_class 'service_instance'",
        ),
        (
            {"target_class": "place:no_such_class"},
            "mapping 'placed' placement rule 'service-on-host': target_class 'place:no_such_class'",
        ),
    ],
)
def test_a_placement_rule_that_does_not_check_refuses_the_bundle(workspace, change, message):
    bundle = hosting_bundle()
    bundle["mappings"][0]["rules"][1]["params"].update(change)

    with pytest.raises(BundleError, match=message):
        workspace.import_bundle(bundle)
    assert workspace.taxonomy("hosting") is None


def test_a_class_may_not_stand_in_for_the_relationship_type(workspace):
    bundle = hosting_bundle()
    bundle["mappings"][0]["rules"][1]["params"]["relationship_type"] = "service"

    with pytest.raises(BundleError, match="placement rule 'service-on-host': relationship_type"):
        workspace.import_bundle(bundle)


def test_reverting_the_import_removes_the_placement_rule(workspace):
    proposal = landed(workspace.import_bundle(hosting_bundle(), apply=True))

    revert(workspace.proposals, proposal.id)

    assert workspace.mapping_repo.list_mappings(workspace.taxonomy("hosting").id) == []


def test_the_round_trip_gives_the_placement_rule_back(workspace):
    landed(workspace.import_bundle(hosting_bundle(), apply=True))
    exported = workspace.export("hosting")
    placed = workspace.export("place")

    with tempfile.TemporaryDirectory() as tmpdir:
        engine = create_local_db_engine(f"sqlite:///{Path(tmpdir) / 'second.db'}")
        Base.metadata.create_all(engine)
        try:
            second = Workspace(sessionmaker(bind=engine))
            second.import_bundle(json.loads(json.dumps(placed)), apply=True)
            landed(second.import_bundle(exported, apply=True))

            assert second.export("hosting") == exported
            assert second.import_bundle(exported, dry_run=True).plan.operations == []
        finally:
            engine.dispose()


def test_every_operation_of_the_import_is_applied(workspace):
    proposal = landed(workspace.import_bundle(hosting_bundle(), apply=True))

    assert {o.status for o in proposal.operations} == {OperationStatus.APPLIED}


def test_deleting_the_relationship_type_a_placement_rule_names_is_flagged_and_refused(workspace):
    landed(workspace.import_bundle(hosting_bundle(), apply=True))
    hosting = workspace.taxonomy("hosting")
    hosts = workspace.repo.get_property_definition_by_identifier("host_hosts_service")
    proposal = workspace.proposals.propose(
        hosting.id,
        "Drop the hosting link",
        [OperationDraft(1, OperationType.DELETE, OperationKind.PROPERTY, target_id=hosts.id)],
        ProposalSource.MCP,
    )

    (uses,) = workspace.proposals.mapping_uses(proposal).values()
    (use,) = uses
    assert (use.rule_kind.value, use.role) == ("placement", "relationship_type")

    applied = workspace.proposals.apply(proposal.id, [o.id for o in proposal.operations])
    assert applied.operations[0].status is OperationStatus.FAILED
    assert workspace.repo.get_property_definition(hosts.id) is not None
