"""
Unit tests (#1682): the arm differs from the control in the find prompt's
examples alone, the examples are the person's retypes and none come from the
holdout, and the find-only provider answers the relate stage without a call.
"""

import os
import sys
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from domain.extraction.prompts import _FIND_INDIVIDUALS_SYSTEM, FIND_INDIVIDUALS
from scripts.benchmark_decision_examples import (
    ANCHOR,
    DECISIONS,
    EXAMPLE_DOCUMENTS,
    RELATE_MARK,
    SCORED,
    FindOnly,
    arm_system,
    arm_target,
    decision_block,
)
from tests.integration.pipelines._harness.benchmark import HOLDOUT_DOCUMENTS, load_gold


class CountingProvider:
    def __init__(self) -> None:
        self.calls = 0

    def complete(self, **kwargs: Any) -> str:
        self.calls += 1
        return "called"


def test_the_arm_adds_the_examples_before_what_to_extract_and_changes_nothing_else():
    system = arm_system()
    assert system.replace(decision_block() + "\n\n", "") == _FIND_INDIVIDUALS_SYSTEM
    assert system.index(decision_block()) < system.index(ANCHOR)
    assert arm_target(True).config["stage_prompts"] == {FIND_INDIVIDUALS: {"system": system}}
    assert "stage_prompts" not in arm_target(False).config


def test_each_example_is_a_retype_the_person_made_and_none_is_from_the_holdout():
    for decision in DECISIONS:
        gold = load_gold(decision.document)
        individual = next(i for i in gold.individuals if i.key == decision.key)
        assert decision.drafted != individual.class_ref
        assert f"first {decision.drafted}, the reviewer chose {individual.class_ref}" in (
            decision_block()
        )
        assert decision.document not in HOLDOUT_DOCUMENTS


def test_the_documents_the_examples_came_from_are_not_scored():
    assert not set(EXAMPLE_DOCUMENTS) & set(SCORED)
    assert set(HOLDOUT_DOCUMENTS) <= set(SCORED)


def test_find_only_answers_the_relate_stage_without_a_call_and_passes_the_rest_on():
    inner = CountingProvider()
    provider = FindOnly(inner)
    answer = provider.complete(system_prompt=f"{RELATE_MARK} ...", user_prompt="", model="m")
    assert answer.content == '{"triples": []}'
    assert inner.calls == 0
    assert provider.complete(system_prompt="find", user_prompt="", model="m") == "called"
    assert inner.calls == 1
