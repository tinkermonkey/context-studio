"""
Integration tests (#1995): a reviewer's why on an extracted individual lands as
a proposal on its class's taxonomy, held for review: an example on each litmus
test between the two classes, with the answer the test's polarities call for,
or a draft test that tells them apart when none can take one.
"""

import pytest

from domain.litmus.value_objects import LitmusState
from domain.versioning.approval_policy import ApprovalPolicy, AutoApplyRule
from domain.versioning.proposals import (
    OperationDraft,
    OperationStatus,
    ProposalSource,
    ProposalStatus,
)
from domain.versioning.proposals import OperationKind as K
from domain.versioning.proposals import OperationType as T
from domain.versioning.review_why import ReviewWhyService
from tests.integration.versioning.test_litmus_proposals import (  # noqa: F401 - fixtures
    World,
    session_factory,
)

QUOTE = "A data center outage would take the edit check offline."


@pytest.fixture()
def world(session_factory):  # noqa: F811
    world = World(session_factory)
    world.why = ReviewWhyService(world.service, world.litmus, world.repo)
    return world


def _extraction(world, class_id=None, evidence=None):
    """An extraction's proposal with one individual create, typed as an assessment."""
    proposal = world.service.propose(
        world.dr.id,
        "Extract the edit check",
        [
            OperationDraft(
                0,
                T.CREATE,
                K.INDIVIDUAL,
                ref="outage",
                fields={"title": "Outage", "class_ids": [class_id or world.assessment.id]},
                evidence=[{"quote": QUOTE}] if evidence is None else evidence,
            )
        ],
        ProposalSource.PIPELINE,
    )
    return proposal, proposal.operations[0]


def _test_between(world, identifier, risk_polarity, assessment_polarity, state=None):
    """A test in the library, applied through a proposal, attached to risk and assessment."""
    drafts = [world.test_draft(seq=0, identifier=identifier)]
    for entity, polarity in ((world.risk, risk_polarity), (world.assessment, assessment_polarity)):
        if polarity is None:
            continue
        drafts.append(
            OperationDraft(
                len(drafts),
                T.CREATE,
                K.LITMUS_ATTACHMENT,
                fields={
                    "test_id": "$test",
                    "entity_kind": "class",
                    "entity_id": entity.id,
                    "polarity": polarity,
                },
            )
        )
    applied = world.apply_all(world.propose(*drafts))
    test = world.litmus.get_test(applied.operations[0].result_entity_id)
    if state is not None:
        world.litmus.update_test(test.id, state=state)
    return test


def _examples(proposal):
    return [o for o in proposal.operations if o.kind is K.LITMUS_EXAMPLE]


def test_another_class_adds_an_example_to_each_test_between_the_two(world):
    toward_risk = _test_between(world, "names_a_harm", "toward", "away")
    toward_assessment = _test_between(world, "judges_a_thing", "away", "toward")
    _test_between(world, "only_on_risk", "toward", None)
    _test_between(world, "retired_one", "toward", "away", state=LitmusState.RETIRED)
    proposal, operation = _extraction(world)

    why = world.why.propose_why(
        proposal.id, operation.id, "class", "It names a harm, not a judgement", world.risk.id
    )

    assert why.taxonomy_id == world.dr.id
    assert why.source is ProposalSource.USER
    assert why.status is ProposalStatus.OPEN
    answers = {o.fields["test_id"]: o.fields["expected_answer"] for o in _examples(why)}
    assert answers == {toward_risk.id: True, toward_assessment.id: False}
    for example in _examples(why):
        assert example.fields["snippet"] == QUOTE
        assert example.fields["reason"] == "It names a harm, not a judgement"
        assert example.fields["origin"] == "reviewer"
        assert example.status is OperationStatus.PENDING
    assert len(why.operations) == 2
    assert proposal.id in why.rationale


def test_a_test_whose_attachments_disagree_takes_no_example(world):
    # toward both: a yes pulls both ways, so the passage's answer is unclear
    _test_between(world, "ambiguous", "toward", "toward")
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, "class", "A harm", world.risk.id)

    # so a draft test is proposed instead
    assert [o.kind for o in why.operations] == [
        K.LITMUS_TEST,
        K.LITMUS_ATTACHMENT,
        K.LITMUS_ATTACHMENT,
        K.LITMUS_EXAMPLE,
    ]


def test_no_test_between_them_drafts_one_that_tells_them_apart(world):
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, "class", "A harm", world.risk.id)

    test, toward, away, example = why.operations
    assert test.fields == {
        "identifier": "risk_not_assessment",
        "question": "Is this a Risk rather than an Assessment?",
    }
    assert (toward.fields["entity_id"], toward.fields["polarity"]) == (world.risk.id, "toward")
    assert (away.fields["entity_id"], away.fields["polarity"]) == (world.assessment.id, "away")
    assert example.fields["expected_answer"] is True
    assert example.fields["test_id"] == "$test"

    # applied by a person, it is a draft test with its reviewer example
    world.apply_all(why)
    [drafted] = world.litmus.list_tests(entity_id=world.risk.id)
    assert drafted.state is LitmusState.DRAFT
    [stored] = world.litmus.list_examples(drafted.id)
    assert (stored.expected_answer, stored.origin.value) == (True, "reviewer")


def test_a_drafted_identifier_already_taken_gets_a_number(world):
    _test_between(world, "risk_not_assessment", None, None)
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, "class", "A harm", world.risk.id)

    assert why.operations[0].fields["identifier"] == "risk_not_assessment_2"


@pytest.mark.parametrize("should_be", ["none", "new_entity"])
def test_not_this_class_says_no_to_the_tests_on_the_proposed_class(world, should_be):
    on_assessment = _test_between(world, "judges_a_thing", None, "toward")
    away_from_assessment = _test_between(world, "is_a_fact", None, "away")
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, should_be, "Not modelled here")

    answers = {o.fields["test_id"]: o.fields["expected_answer"] for o in _examples(why)}
    assert answers == {on_assessment.id: False, away_from_assessment.id: True}


def test_not_this_class_with_no_test_drafts_one_on_it(world):
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, "none", "Mentioned in passing")

    test, attachment, example = why.operations
    assert test.fields["question"] == "Is this an Assessment?"
    assert test.fields["identifier"] == "is_assessment"
    assert (attachment.fields["entity_id"], attachment.fields["polarity"]) == (
        world.assessment.id,
        "toward",
    )
    assert example.fields["expected_answer"] is False


def test_the_why_is_never_applied_at_once(world):
    world.policies.save(ApprovalPolicy(world.dr.id, (AutoApplyRule(op=T.CREATE),)))
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, "class", "A harm", world.risk.id)
    # nor is an example a later why adds to it
    again = world.why.propose_why(proposal.id, operation.id, "class", "Still", world.risk.id)

    assert again.id == why.id
    assert all(o.status is OperationStatus.PENDING for o in again.operations)


def test_the_individuals_own_decision_is_untouched(world):
    proposal, operation = _extraction(world)

    world.why.propose_why(proposal.id, operation.id, "class", "A harm", world.risk.id)

    assert world.service.get(proposal.id).operations[0].status is OperationStatus.PENDING


def test_without_evidence_the_example_is_the_title(world):
    proposal, operation = _extraction(world, evidence=[])

    why = world.why.propose_why(proposal.id, operation.id, "none", "Too vague")

    assert _examples(why)[0].fields["snippet"] == "Outage"


@pytest.mark.parametrize(
    "should_be, class_id, reason, message",
    [
        ("class", None, "A harm", "Pick the class"),
        ("class", "assessment", "A harm", "the class it was proposed as"),
        ("class", "person", "A harm", "another taxonomy"),
        ("none", "risk", "A harm", "only when it should have been another class"),
        ("none", None, "  ", "one line"),
    ],
)
def test_refuses_a_why_that_doesnt_fit(world, should_be, class_id, reason, message):
    proposal, operation = _extraction(world)
    ids = {"assessment": world.assessment.id, "person": world.person.id, "risk": world.risk.id}

    with pytest.raises(ValueError, match=message):
        world.why.propose_why(proposal.id, operation.id, should_be, reason, ids.get(class_id or ""))


def test_refuses_an_operation_that_is_not_an_individual_create(world):
    proposal = world.propose(world.test_draft(seq=0))

    with pytest.raises(ValueError, match="individual create"):
        world.why.propose_why(
            proposal.id, proposal.operations[0].id, "class", "A harm", world.risk.id
        )


def test_a_drafted_identifier_comes_from_the_titles(world):
    world.ontology.update_class(world.risk.id, identifier="motivation_risk")
    proposal, operation = _extraction(world)

    why = world.why.propose_why(proposal.id, operation.id, "class", "A harm", world.risk.id)

    assert why.operations[0].fields["identifier"] == "risk_not_assessment"


def test_a_second_why_on_the_same_classes_joins_the_open_draft_test(world):
    first, first_op = _extraction(world)
    drafted = world.why.propose_why(first.id, first_op.id, "class", "A harm", world.risk.id)
    second, second_op = _extraction(world, evidence=[{"quote": "Floods could stop it."}])

    joined = world.why.propose_why(second.id, second_op.id, "class", "Also a harm", world.risk.id)

    assert joined.id == drafted.id
    examples = _examples(joined)
    assert [e.fields["snippet"] for e in examples] == [QUOTE, "Floods could stop it."]
    assert all(e.fields["test_id"] == "$test" for e in examples)
    assert all(o.status is OperationStatus.PENDING for o in joined.operations)
    # applied by a person, it is one test with both examples
    world.apply_all(joined)
    [test] = world.litmus.list_tests(entity_id=world.risk.id)
    assert len(world.litmus.list_examples(test.id)) == 2


def test_a_why_on_other_classes_drafts_its_own_test(world):
    first, first_op = _extraction(world)
    world.why.propose_why(first.id, first_op.id, "class", "A harm", world.risk.id)
    second, second_op = _extraction(world)

    other = world.why.propose_why(second.id, second_op.id, "none", "Not modelled")

    assert other.operations[0].fields["identifier"] == "is_assessment"
