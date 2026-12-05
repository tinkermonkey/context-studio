"""
Integration tests (#1993): SQLiteLitmusRepository over real SQLite. Tests,
attachments and examples round-trip with their enums, a test lists by
taxonomy or by an entity it sits on, identifiers are unique in a taxonomy,
a test sits on an entity once, and deleting a test or its taxonomy takes its
attachments and examples with it.
"""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.litmus_repo import SQLiteLitmusRepository
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest
from domain.litmus.exceptions import DuplicateLitmusError, LitmusNotFoundError
from domain.litmus.value_objects import AttachedKind, ExampleOrigin, LitmusState, Polarity
from domain.ontology.entities import Taxonomy


@pytest.fixture
def session_factory(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'local.db'}")

    @event.listens_for(engine, "connect")
    def _foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


@pytest.fixture
def ontology(session_factory):
    ontology = SQLiteOntologyRepository(session_factory)
    ontology.save_taxonomy(Taxonomy(id="dr", identifier="dr_spec", title="DR spec"))
    ontology.save_taxonomy(Taxonomy(id="c4", identifier="c4", title="C4"))
    return ontology


@pytest.fixture
def repo(session_factory, ontology):
    return SQLiteLitmusRepository(session_factory)


def a_test(test_id="t1", taxonomy_id="dr", identifier="names_a_harm"):
    return LitmusTest(
        id=test_id,
        taxonomy_id=taxonomy_id,
        identifier=identifier,
        question="Does the text name something that could go wrong?",
    )


def an_attachment(attachment_id="a1", test_id="t1", entity_id="risk", polarity="toward"):
    return LitmusAttachment(
        id=attachment_id,
        test_id=test_id,
        entity_kind="class",
        entity_id=entity_id,
        polarity=polarity,
    )


def an_example(example_id="e1", test_id="t1"):
    return LitmusExample(
        id=example_id,
        test_id=test_id,
        snippet="A regional outage could take the service down.",
        expected_answer=True,
        reason="It names a harm.",
        origin="gold",
    )


def test_everything_round_trips(repo):
    test = a_test()
    test.state = LitmusState.KEPT
    test.measured_agreement = 0.9
    test.measured_examples = 12
    repo.save_test(test)
    repo.save_attachment(an_attachment(polarity="away"))
    repo.save_example(an_example())

    stored = repo.get_test("t1")
    assert (stored.state, stored.measured_agreement, stored.measured_examples) == (
        LitmusState.KEPT,
        0.9,
        12,
    )
    (attachment,) = repo.list_attachments("t1")
    assert (attachment.entity_kind, attachment.polarity) == (AttachedKind.CLASS, Polarity.AWAY)
    (example,) = repo.list_examples("t1")
    assert (example.expected_answer, example.origin) == (True, ExampleOrigin.GOLD)
    assert repo.get_attachment("a1") == attachment
    assert repo.get_example("e1") == example


def test_tests_list_by_taxonomy_or_by_an_entity_they_sit_on(repo):
    repo.save_test(a_test("t2", identifier="b_test"))
    repo.save_test(a_test("t1", identifier="a_test"))
    repo.save_test(a_test("t3", taxonomy_id="c4", identifier="a_test"))
    repo.save_attachment(an_attachment("a1", "t2", entity_id="risk"))
    assert [t.id for t in repo.list_tests()] == ["t1", "t3", "t2"]
    assert [t.id for t in repo.list_tests(taxonomy_id="dr")] == ["t1", "t2"]
    assert [t.id for t in repo.list_tests(entity_id="risk")] == ["t2"]
    assert repo.list_tests(taxonomy_id="c4", entity_id="risk") == []


def test_identifiers_are_unique_in_a_taxonomy(repo):
    repo.save_test(a_test())
    with pytest.raises(DuplicateLitmusError):
        repo.save_test(a_test("t2"))


def test_a_test_sits_on_an_entity_once(repo):
    repo.save_test(a_test())
    repo.save_attachment(an_attachment())
    with pytest.raises(DuplicateLitmusError):
        repo.save_attachment(an_attachment("a2"))


def test_parts_need_their_test(repo):
    with pytest.raises(LitmusNotFoundError):
        repo.save_attachment(an_attachment())
    with pytest.raises(LitmusNotFoundError):
        repo.save_example(an_example())


def test_deleting_a_test_takes_its_parts(repo):
    repo.save_test(a_test())
    repo.save_attachment(an_attachment())
    repo.save_example(an_example())
    assert repo.delete_test("t1") is True
    assert (repo.get_attachment("a1"), repo.get_example("e1")) == (None, None)
    assert repo.delete_test("t1") is False
    assert repo.delete_attachment("a1") is False
    assert repo.delete_example("e1") is False


def test_deleting_a_taxonomy_takes_its_tests(repo, ontology):
    repo.save_test(a_test())
    repo.save_attachment(an_attachment())
    repo.save_example(an_example())
    ontology.delete_taxonomy("dr")
    assert repo.get_test("t1") is None
    assert (repo.get_attachment("a1"), repo.get_example("e1")) == (None, None)
