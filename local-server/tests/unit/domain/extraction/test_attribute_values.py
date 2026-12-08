"""
Unit tests for the fill_attributes stage (#2071): what a call is given, how its
answer is read and checked, and how ExtractionService finds the attributes of a
typed individual's class (its own, and a parent's).
"""

import json
import os
import sys

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

import pytest

from domain.extraction.attribute_values import (
    ATTRIBUTE_VALUES_MAX_TOKENS,
    BATCH_SIZE,
    AttributeTarget,
    fill_attribute_values,
)
from domain.extraction.prompts import FILL_ATTRIBUTES_STAGE
from domain.extraction.services import ExtractionService
from domain.ontology.entities import AttributeDefinition
from domain.pipelines.exceptions import LLMRequestRefusedError
from domain.pipelines.ports import LLMResponse
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.fakes.fake_event_publisher import FakeEventPublisher
from tests.fakes.fake_extraction_repository import FakeExtractionRepository
from tests.fakes.fake_extraction_run_repo import FakeExtractionRunRepository
from tests.fakes.fake_llm_provider import FakeLLMProvider
from tests.fakes.fake_nlp_processor import FakeNLPProcessor
from tests.unit.domain.versioning.test_proposal_service import (  # noqa: F401 - fixtures
    ontology,
    proposals,
    publisher,
    repo,
    reverter,
)


def _attribute(identifier, datatype="string", allowed=None, description="What it is."):
    return AttributeDefinition(
        id=identifier,
        class_id="c-1",
        identifier=identifier,
        title=identifier.title(),
        datatype=datatype,
        description=description,
        allowed_values=allowed,
    )


ATTRIBUTES = {
    "dr.requirement": {
        "obligation": _attribute("obligation", allowed=["must", "should", "may"]),
        "priority": _attribute("priority", "integer"),
    }
}
TARGETS = [
    AttributeTarget("Encrypt backups", "dr.requirement", 'The system "shall" encrypt backups.'),
    AttributeTarget("Backup logging", "dr.requirement", "Logs are kept."),
    AttributeTarget("Backup team", "dr.team", "The backup team."),
]


class _LLM:
    """Answers each call with the next of ``answers`` (an exception is raised), recording requests."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests: list[dict] = []

    def complete(self, **request):
        self.requests.append(request)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return LLMResponse(answer, 100, 50, 1.0, "end_turn", request["model"])

    def forget(self, **request):
        pass


def _fill(llm, targets=TARGETS, attributes=ATTRIBUTES, **kwargs):
    return fill_attribute_values(
        llm,
        lambda _: None,
        targets,
        attributes,
        "claude-haiku-5-5",
        0.0,
        FILL_ATTRIBUTES_STAGE.default,
        **kwargs,
    )


def _answer(*items):
    return json.dumps({"individuals": [{"item": n, "attributes": a} for n, a in items]})


class TestTheCall:
    def test_it_lists_the_classes_attributes_and_each_individual_with_its_passage(self):
        llm = _LLM(_answer())

        result = _fill(llm, effort="low")

        [request] = llm.requests
        prompt = request["user_prompt"]
        assert "## dr.requirement" in prompt
        assert "- obligation (string; one of: must, should, may): What it is." in prompt
        assert "- priority (integer): What it is." in prompt
        assert (
            '1. Encrypt backups | dr.requirement | "The system "shall" encrypt backups."' in prompt
        )
        assert '2. Backup logging | dr.requirement | "Logs are kept."' in prompt
        assert "Backup team" not in prompt  # its class has no attributes: not asked
        assert request["max_tokens"] == ATTRIBUTE_VALUES_MAX_TOKENS
        assert request["effort"] == "low" and request["response_format"] == "json"
        assert result.metadata["asked"] == 2 and result.metadata["tokens_used"] == 150

    def test_no_call_is_made_when_no_class_has_attributes(self):
        llm = _LLM()

        result = _fill(llm, attributes={})

        assert llm.requests == [] and result.values == {} and result.metadata["asked"] == 0

    def test_individuals_are_read_in_batches(self):
        targets = [
            AttributeTarget(f"Req {n}", "dr.requirement", f"Passage {n}")
            for n in range(BATCH_SIZE + 1)
        ]
        llm = _LLM(_answer((1, {"obligation": "must"})), _answer((1, {"obligation": "may"})))

        result = _fill(llm, targets)

        assert len(llm.requests) == 2
        # Numbers restart in each batch; values land on the right individual
        assert result.values == {0: {"obligation": "must"}, BATCH_SIZE: {"obligation": "may"}}


class TestReadingTheAnswer:
    def test_values_are_set_for_the_individual_the_answer_names(self):
        llm = _LLM(_answer((1, {"obligation": "must", "priority": 1})))

        result = _fill(llm)

        assert result.values == {0: {"obligation": "must", "priority": 1}}
        assert result.metadata["filled"] == 1 and result.warnings == []

    def test_a_value_that_does_not_fit_or_is_not_an_attribute_is_left_out_and_counted(self):
        llm = _LLM(
            _answer(
                (1, {"obligation": "shall", "priority": 2, "colour": "red"}),
                (2, {"priority": "high"}),
                (9, {"obligation": "must"}),  # no such item
            )
        )

        result = _fill(llm)

        assert result.values == {0: {"priority": 2}}
        assert result.warnings == [
            "3 attribute values were left out because the attribute is not the class's"
            " or the value does not fit it"
        ]

    def test_a_null_value_sets_nothing(self):
        result = _fill(_LLM(_answer((1, {"obligation": None}))))

        assert result.values == {} and result.warnings == []

    def test_an_answer_that_is_not_json_is_asked_again(self):
        llm = _LLM("no values here", _answer((1, {"obligation": "should"})))

        result = _fill(llm)

        assert len(llm.requests) == 2
        assert result.values == {0: {"obligation": "should"}}


class TestAFailedBatch:
    def test_it_leaves_its_individuals_without_values_and_says_so(self):
        targets = [
            AttributeTarget(f"Req {n}", "dr.requirement", f"Passage {n}")
            for n in range(BATCH_SIZE + 1)
        ]
        llm = _LLM("not json", "not json", "not json", _answer((1, {"obligation": "may"})))

        result = _fill(llm, targets)

        assert result.values == {BATCH_SIZE: {"obligation": "may"}}
        assert result.metadata["not_read"] == BATCH_SIZE
        [warning] = result.warnings
        assert warning.startswith(f"Attribute values of {BATCH_SIZE} individuals could not be read")

    def test_a_provider_that_refuses_the_model_is_asked_no_more(self):
        targets = [
            AttributeTarget(f"Req {n}", "dr.requirement", f"Passage {n}")
            for n in range(BATCH_SIZE + 1)
        ]
        llm = _LLM(LLMRequestRefusedError("the key was rejected"))

        result = _fill(llm, targets)

        assert len(llm.requests) == 1
        assert result.provider_refused and result.metadata["not_read"] == BATCH_SIZE + 1


@pytest.fixture()
def requirement(ontology, repo):
    taxonomy = ontology.create_taxonomy(title="DR")
    scheme = ontology.create_scheme(taxonomy_id=taxonomy.id, title="Motivation")
    parent = ontology.create_class(scheme.id, "Statement", identifier="statement")
    requirement = ontology.create_class(
        scheme.id, "Requirement", identifier="requirement", parent_class_id=parent.id
    )
    team = ontology.create_class(scheme.id, "Team", identifier="team")
    derived = ontology.create_class(scheme.id, "Computed", identifier="computed", derived=True)
    ontology.create_attribute_definition(parent.id, "obligation", "Obligation", "string")
    ontology.create_attribute_definition(requirement.id, "priority", "Priority", "integer")
    ontology.create_attribute_definition(derived.id, "score", "Score", "integer")
    return {"taxonomy": taxonomy.id, "repo": repo}


def _service(repo, answer):
    return ExtractionService(
        ontology_repo=repo,
        embedding_service=FakeEmbeddingService(),
        llm=FakeLLMProvider(response_content=answer),
        nlp=FakeNLPProcessor(),
        reference_sources=[],
        event_publisher=FakeEventPublisher(),
        extraction_repo=FakeExtractionRepository(),
        extraction_run_repo=FakeExtractionRunRepository(),
    )


class TestTheServiceFindsTheAttributesOfAClass:
    def test_a_class_has_its_own_attributes_and_its_parents(self, requirement):
        service = _service(requirement["repo"], _answer((1, {"obligation": "must", "priority": 1})))

        result = service.fill_attributes(
            [AttributeTarget("Encrypt backups", "Requirement", "The system shall encrypt.")],
            requirement["taxonomy"],
            "claude-haiku-5-5",
            0.0,
        )

        assert result.values == {0: {"obligation": "must", "priority": 1}}

    def test_a_class_without_attributes_and_a_derived_class_are_not_asked(self, requirement):
        service = _service(requirement["repo"], _answer())

        result = service.fill_attributes(
            [
                AttributeTarget("Backup team", "team", "The backup team."),
                AttributeTarget("Risk score", "computed", "A score."),
            ],
            requirement["taxonomy"],
            "claude-haiku-5-5",
            0.0,
        )

        assert result.values == {} and result.metadata["asked"] == 0
