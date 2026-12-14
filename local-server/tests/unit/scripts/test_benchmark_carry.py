"""
Unit tests (#2183): the carry_individuals takes answer an unchanged prompt from
the default's recording and call the model only for a changed one, and run the
default's configuration with the setting on.
"""

import json
import os
import sys
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from domain.pipelines.individual_extraction.find_then_type import CARRY_SETTING
from domain.pipelines.ports import LLMResponse
from scripts.benchmark_carry import CARRY, ReuseThenCall, carry_target
from scripts.benchmark_replay import resolve_target
from tests.integration.pipelines._harness.cassettes import _compute_prompt_hash


class _Live:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def complete(self, **kwargs: Any) -> LLMResponse:
        self.prompts.append(kwargs["user_prompt"])
        return LLMResponse(
            content="live",
            tokens_in=1,
            tokens_out=1,
            duration_ms=0.0,
            finish_reason="end_turn",
            model=kwargs["model"],
        )


def test_a_recorded_prompt_is_reused_and_a_changed_one_is_called(tmp_path):
    key = _compute_prompt_hash("system", "unchanged", "claude-opus-5-5", 0.0, None)
    recorded = tmp_path / "take.json"
    recorded.write_text(
        json.dumps(
            {
                key: {
                    "content": "recorded",
                    "tokens_in": 5,
                    "tokens_out": 6,
                    "model": "claude-opus-5-5",
                    "finish_reason": "end_turn",
                }
            }
        )
    )
    live = _Live()
    provider = ReuseThenCall(recorded, live)

    reused = provider.complete("system", "unchanged", "claude-opus-5-5")
    called = provider.complete("system", "with carried individuals", "claude-opus-5-5")

    assert (reused.content, reused.tokens_in, reused.tokens_out) == ("recorded", 5, 6)
    assert called.content == "live"
    assert live.prompts == ["with carried individuals"]
    assert (provider.reused, provider.called) == (1, 1)


def test_the_carry_target_is_the_default_with_the_setting_on():
    default = resolve_target("single_call")
    target = carry_target()

    assert target.config == {**default.config, CARRY_SETTING: CARRY}
    assert CARRY_SETTING not in default.config
    assert (target.implementation, target.configuration, target.model) == (
        default.implementation,
        default.configuration,
        default.model,
    )
