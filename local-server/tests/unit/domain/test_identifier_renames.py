"""
Unit tests (#1893): a class's, attribute's or predicate's identifier changes by
update, with the checks a create makes; an attribute's stored values follow
its rename; proposals may set `identifier` on those updates.
"""

import pytest

from domain.ontology.events import AttributeDefinitionUpdated, ClassUpdated
from domain.ontology.exceptions import DuplicateEntityError, IdentifierConflictError
from domain.ontology.services import OntologyService
from domain.ontology.value_objects import DataPropertyValue
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    OperationDraft,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
)
from domain.versioning.revert_service import RevertResult
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_ontology_repository import FakeOntologyRepository
from tests.fakes.fake_proposal_repository import FakeChangeProposalRepository

T, K = OperationType, OperationKind


class StubRevertService:
    def revert_with_summary(self, run_id, on_reverted=None):
        return RevertResult(run_id=run_id, events_reverted=0)


@pytest.fixture()
def ontology():
    return OntologyService(FakeOntologyRepository(), FakeEmbeddingService(), FakeEventPublisher())


@pytest.fixture()
def house(ontology):
    """Place > Room, an attribute `size` on Place, and Tool with an edge type `uses`."""
    taxonomy = ontology.create_taxonomy(title="House", identifier="house")
    scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Kinds", identifier="kinds")
    place = ontology.create_class(scheme.id, "Place", identifier="place")
    room = ontology.create_class(scheme.id, "Room", identifier="room", parent_class_id=place.id)
    tool = ontology.create_class(scheme.id, "Tool", identifier="tool")
    size = ontology.create_attribute_definition(place.id, "size", "Size", "string")
    ontology.create_predicate(taxonomy.id, "uses")
    uses = ontology.create_property_definition(
        "place_uses_tool",
        "Place uses tool",
        canonical_predicate="uses",
        domain_class_id=place.id,
        range_class_id=tool.id,
    )
    quantity = ontology.create_attribute_definition(
        None, "quantity", "Quantity", "number", property_definition_id=uses.id
    )
    return {
        "taxonomy": taxonomy.id,
        "place": place.id,
        "room": room.id,
        "tool": tool.id,
        "size": size.id,
        "uses": uses.id,
        "quantity": quantity.id,
    }


def _values(ontology, individual_id):
    return {
        v.property_identifier: v.value
        for v in ontology.get_individual(individual_id).data_properties
    }


class TestClassRename:
    def test_an_update_renames_it_and_records_the_old_identifier(self, ontology, house):
        renamed = ontology.update_class(house["place"], identifier="location")

        assert (renamed.id, renamed.identifier) == (house["place"], "location")
        event = ontology._event_publisher.get_events_of_type(ClassUpdated)[-1]
        assert (event.old_values, event.new_values) == (
            {"identifier": "place"},
            {"identifier": "location"},
        )

    @pytest.mark.parametrize("taken", ["room", "house", "kinds", "place_uses_tool"])
    def test_an_identifier_in_use_is_refused(self, ontology, house, taken):
        with pytest.raises(IdentifierConflictError):
            ontology.update_class(house["place"], identifier=taken)


class TestAttributeRename:
    def test_its_values_follow_it_down_the_subclasses(self, ontology, house):
        lounge = ontology.create_individual(
            house["room"], "Lounge", data_properties=[DataPropertyValue("size", "large")]
        )

        ontology.update_attribute_definition(house["size"], identifier="area")

        assert _values(ontology, lounge.id) == {"area": "large"}
        event = ontology._event_publisher.get_events_of_type(AttributeDefinitionUpdated)[-1]
        assert (event.old_values, event.new_values) == (
            {"identifier": "size"},
            {"identifier": "area"},
        )

    def test_a_subclass_defining_it_keeps_its_own_values(self, ontology, house):
        ontology.create_attribute_definition(house["room"], "size", "Room size", "string")
        lounge = ontology.create_individual(
            house["room"], "Lounge", data_properties=[DataPropertyValue("size", "large")]
        )

        ontology.update_attribute_definition(house["size"], identifier="area")

        assert _values(ontology, lounge.id) == {"size": "large"}

    def test_an_edge_attributes_values_follow_it(self, ontology, house):
        hall = ontology.create_individual(house["place"], "Hall")
        hammer = ontology.create_individual(house["tool"], "Hammer")
        relationship = ontology.create_relationship(
            hall.id, hammer.id, house["uses"], attributes={"quantity": 2}
        )

        ontology.update_attribute_definition(house["quantity"], identifier="count")

        assert ontology.get_relationship(relationship.id).attributes == {"count": 2}

    def test_an_identifier_its_owner_has_is_refused(self, ontology, house):
        ontology.create_attribute_definition(house["place"], "area", "Area", "string")

        with pytest.raises(DuplicateEntityError):
            ontology.update_attribute_definition(house["size"], identifier="area")


class TestProposedRenames:
    @pytest.fixture()
    def proposals(self, ontology):
        return ProposalService(
            FakeChangeProposalRepository(), ontology, ontology._repository, StubRevertService()
        )

    def test_class_and_attribute_updates_may_set_the_identifier(self, ontology, proposals, house):
        drafts = [
            OperationDraft(1, T.UPDATE, K.CLASS, house["place"], fields={"identifier": "location"}),
            OperationDraft(2, T.UPDATE, K.ATTRIBUTE, house["size"], fields={"identifier": "area"}),
        ]
        proposal = proposals.propose(house["taxonomy"], "Rename", drafts, ProposalSource.MCP)

        applied = proposals.apply(proposal.id, [o.id for o in proposal.operations]).operations

        assert [o.status for o in applied] == [OperationStatus.APPLIED] * 2, applied
        assert ontology.get_class(house["place"]).identifier == "location"
        assert ontology.get_attribute_definition(house["size"]).identifier == "area"


class TestRenameValidation:
    def test_a_class_identifier_is_normalized_like_a_create(self, ontology, house):
        assert ontology.update_class(house["place"], identifier="Location").identifier == "location"

    @pytest.mark.parametrize("bad", ["house.Tool", "two words", " "])
    def test_an_invalid_identifier_is_refused(self, ontology, house, bad):
        with pytest.raises(ValueError):
            ontology.update_class(house["place"], identifier=bad)
        with pytest.raises(ValueError):
            ontology.update_attribute_definition(house["size"], identifier=bad)

    def test_a_proposal_refuses_an_invalid_one_when_proposed(self, ontology, house):
        proposals = ProposalService(
            FakeChangeProposalRepository(), ontology, ontology._repository, StubRevertService()
        )
        drafts = [
            OperationDraft(1, T.UPDATE, K.CLASS, house["place"], fields={"identifier": "a.B"}),
            OperationDraft(2, T.UPDATE, K.ATTRIBUTE, house["size"], fields={"identifier": 7}),
        ]

        with pytest.raises(ProposalValidationError) as caught:
            proposals.propose(house["taxonomy"], "Rename", drafts, ProposalSource.MCP)

        assert {(e.seq, e.code) for e in caught.value.errors} == {(1, "invalid"), (2, "invalid")}
