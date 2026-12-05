"""
Unit tests (#1993): LitmusService over in-memory stores. A test sits only on
entities of its own taxonomy, can't be made kept by a change, and every
create, update and delete is published for the change record.
"""

import pytest

from domain.litmus.events import LitmusEntityCreated, LitmusEntityDeleted, LitmusEntityUpdated
from domain.litmus.exceptions import (
    DuplicateLitmusError,
    InvalidLitmusError,
    LitmusNotFoundError,
)
from domain.litmus.services import LitmusService
from domain.litmus.value_objects import LitmusState
from domain.ontology.services import OntologyService
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_litmus_repository import FakeLitmusRepository
from tests.fakes.fake_ontology_repository import FakeOntologyRepository


class World:
    def __init__(self):
        self.repo = FakeOntologyRepository()
        o = OntologyService(self.repo, FakeEmbeddingService(), FakeEventPublisher())
        self.dr = o.create_taxonomy(title="DR spec", identifier="dr_spec")
        scheme = o.create_scheme(taxonomy_id=self.dr.id, title="Motivation")
        self.risk = o.create_class(scheme.id, "Risk", identifier="risk")
        self.goal = o.create_class(scheme.id, "Goal", identifier="goal")
        self.serves = o.create_predicate(self.dr.id, "serves")
        self.outage = o.create_individual(self.risk.id, "Data center outage")
        threatens = o.create_property_definition("threatens", "threatens")
        self.link = o.create_relationship(self.outage.id, self.goal.id, threatens.id)
        self.c4 = o.create_taxonomy(title="C4", identifier="c4")
        c4_scheme = o.create_scheme(taxonomy_id=self.c4.id, title="C4")
        self.person = o.create_class(c4_scheme.id, "Person", identifier="person")
        self.events = FakeEventPublisher()
        self.store = FakeLitmusRepository()
        self.litmus = LitmusService(self.store, self.repo, self.events)

    def a_test(self, identifier="names_a_harm"):
        return self.litmus.create_test(
            taxonomy_id=self.dr.id,
            identifier=identifier,
            question="Does the text name something that could go wrong?",
        )


@pytest.fixture()
def world():
    return World()


def test_entity_problem_places_each_kind_in_its_taxonomy(world):
    problem = world.litmus.entity_problem
    assert problem(world.dr.id, "class", world.risk.id) is None
    assert problem(world.dr.id, "predicate", world.serves.id) is None
    assert problem(world.dr.id, "individual", world.outage.id) is None
    assert problem(world.dr.id, "relationship", world.link.id) is None
    assert "not in taxonomy" in problem(world.dr.id, "class", world.person.id)
    assert "not in taxonomy" in problem(world.c4.id, "individual", world.outage.id)
    assert "not an existing class" in problem(world.dr.id, "class", world.serves.id)
    assert "entity_kind must be one of" in problem(world.dr.id, "scheme", world.risk.id)


def test_create_publishes_and_reads_back_with_titles(world):
    test = world.a_test()
    attachment = world.litmus.create_attachment(
        test_id=test.id, entity_kind="relationship", entity_id=world.link.id, polarity="toward"
    )
    world.litmus.create_example(
        test_id=test.id, snippet="An outage.", expected_answer=True, reason="A harm."
    )
    assert world.litmus.attached_entity(attachment).title == "Data center outage threatens Goal"
    assert [t.id for t in world.litmus.list_tests(entity_id=world.link.id)] == [test.id]
    created = world.events.get_events_of_type(LitmusEntityCreated)
    assert [e.entity_type for e in created] == [
        "litmus_test",
        "litmus_attachment",
        "litmus_example",
    ]


def test_an_entity_deleted_later_reads_as_not_found(world):
    test = world.a_test()
    attachment = world.litmus.create_attachment(
        test_id=test.id, entity_kind="class", entity_id=world.goal.id, polarity="away"
    )
    world.repo.delete_class(world.goal.id)
    assert world.litmus.attached_entity(attachment).found is False


def test_create_refuses_a_missing_taxonomy_test_or_entity(world):
    with pytest.raises(InvalidLitmusError):
        world.litmus.create_test(taxonomy_id="nope", identifier="x_test", question="Q?")
    with pytest.raises(LitmusNotFoundError):
        world.litmus.create_example(test_id="nope", snippet="S.", expected_answer=True, reason="R.")
    test = world.a_test()
    with pytest.raises(InvalidLitmusError):
        world.litmus.create_attachment(
            test_id=test.id, entity_kind="class", entity_id=world.person.id, polarity="toward"
        )


def test_identifiers_are_unique_in_a_taxonomy(world):
    world.a_test()
    with pytest.raises(DuplicateLitmusError):
        world.a_test()


def test_an_update_publishes_only_what_changed_and_never_makes_a_test_kept(world):
    test = world.a_test()
    world.litmus.update_test(test.id, question=test.question, state="retired")
    (updated,) = world.events.get_events_of_type(LitmusEntityUpdated)
    assert (updated.old_values, updated.new_values) == ({"state": "draft"}, {"state": "retired"})

    with pytest.raises(InvalidLitmusError):
        world.litmus.update_test(test.id, state="kept")
    with pytest.raises(InvalidLitmusError):
        world.litmus.update_test(test.id, question=" ")
    assert world.store.get_test(test.id).state is LitmusState.RETIRED
    assert world.store.get_test(test.id).question == test.question
    with pytest.raises(InvalidLitmusError):
        world.litmus.update_test(test.id, taxonomy_id=world.c4.id)


def test_an_attachment_changes_only_its_polarity(world):
    test = world.a_test()
    attachment = world.litmus.create_attachment(
        test_id=test.id, entity_kind="class", entity_id=world.risk.id, polarity="toward"
    )
    assert world.litmus.update_attachment(attachment.id, polarity="away").polarity.value == "away"
    with pytest.raises(InvalidLitmusError):
        world.litmus.update_attachment(attachment.id, entity_id=world.goal.id)


def test_deleting_a_test_deletes_and_publishes_its_parts_first(world):
    test = world.a_test()
    world.litmus.create_attachment(
        test_id=test.id, entity_kind="class", entity_id=world.risk.id, polarity="toward"
    )
    world.litmus.create_example(test_id=test.id, snippet="S.", expected_answer=False, reason="R.")
    world.litmus.delete_test(test.id)
    deleted = world.events.get_events_of_type(LitmusEntityDeleted)
    assert [e.entity_type for e in deleted] == [
        "litmus_attachment",
        "litmus_example",
        "litmus_test",
    ]
    assert world.store.tests == world.store.attachments == world.store.examples == {}
