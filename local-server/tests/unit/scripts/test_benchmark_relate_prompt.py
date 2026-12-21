"""
Unit tests (#2202): the two arms of the relate-prompt experiment differ in the
relate stage's prompt only, and the tally reads how many relationship objects
are not among the individuals a prompt lists.
"""

import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from domain.extraction.prompts import (
    DERIVE_RELATIONSHIPS,
    DERIVE_RELATIONSHIPS_STAGE,
)
from domain.pipelines.ports import LLMResponse
from scripts.benchmark_relate_prompt import (
    BEFORE_SYSTEM,
    BEFORE_USER,
    RELATE_MARK,
    answer_key,
    arm_target,
    listed_individuals,
    relate_usage,
)

USER_PROMPT = """State the relationships the following text asserts.

Text:
Alice reviews Bob's patch for readability.

Ontology: DR spec

Identified individuals:
- Alice (a Person)
- Bob's patch (a Change)

Allowed relations by the SUBJECT individual's class (choose from the list):
- From a Person: reviews (-> Change)"""


def test_the_before_arm_sets_the_old_prompt_and_the_after_arm_keeps_the_default():
    before = arm_target("single_call", before=True).config["stage_prompts"]
    assert before == {DERIVE_RELATIONSHIPS: {"system": BEFORE_SYSTEM, "user": BEFORE_USER}}
    assert "stage_prompts" not in arm_target("single_call", before=False).config


def test_the_old_prompt_invites_concept_objects_and_the_default_does_not():
    default = DERIVE_RELATIONSHIPS_STAGE.default
    assert "new concept" in BEFORE_SYSTEM and "new concept" in BEFORE_USER
    assert "new concept" not in default.system and "new concept" not in default.user
    assert RELATE_MARK in BEFORE_SYSTEM and RELATE_MARK in default.system


def test_an_answer_is_found_by_the_text_and_individuals_whatever_the_instructions_say():
    reworded = USER_PROMPT.replace("State the relationships", "List the relationships")
    assert answer_key(reworded) == answer_key(USER_PROMPT)
    assert answer_key(USER_PROMPT).startswith("Alice reviews")


def test_the_listed_individuals_are_read_without_their_classes():
    assert listed_individuals(USER_PROMPT) == {"alice", "bob's patch"}


def test_relate_usage_counts_objects_that_are_not_listed_individuals():
    answer = json.dumps(
        {
            "triples": [
                {"subject": {"label": "Alice"}, "object": {"label": "Bob's patch"}},
                {"subject": {"label": "Alice"}, "object": {"label": "readability"}},
            ]
        }
    )
    response = LLMResponse(
        content=f"```json\n{answer}\n```",
        tokens_in=1000,
        tokens_out=200,
        duration_ms=0.0,
        finish_reason="stop",
        model="claude-opus-5-5",
    )
    usage = relate_usage([(USER_PROMPT, response)])
    assert (usage["calls"], usage["triples"], usage["unlisted_objects"]) == (1, 2, 1)
    assert (usage["input"], usage["output"]) == (1000, 200)
    assert usage["usd"] == (1000 * 4.0 + 200 * 20.0) / 1e6
