"""
Unit tests (#2183): the carry_individuals takes answer an unchanged prompt from
the default's recording and call the model only for a changed one; the default's
configuration carries 50 (#2192) and the other arm turns it off.
"""

import json
import os
import sys

import pytest
from typing import Any

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from domain.pipelines.individual_extraction.find_then_type import CARRY_SETTING
from domain.pipelines.ports import LLMResponse
import scripts.benchmark_carry as benchmark_carry
from scripts.benchmark_carry import CARRY, ReuseThenCall, carry_target, off_target
from scripts.benchmark_pre_review import REVIEW_SETTINGS, _ArmTarget, base_target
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


def test_the_default_carries_and_the_off_arm_turns_it_off():
    """#2192: the default's configuration carries CARRY; the pairs' other arm sets 0."""
    default = resolve_target("single_call")
    target = carry_target()

    assert default.config[CARRY_SETTING] == CARRY
    assert target.config == default.config
    assert off_target().config == {**default.config, CARRY_SETTING: 0}
    assert (target.implementation, target.configuration, target.model) == (
        default.implementation,
        default.configuration,
        default.model,
    )


def test_the_pre_review_arms_replay_with_carry_off():
    """#2192: the pre-review takes (and R1's comparison) were recorded with the setting off."""
    for arm in ("off", *REVIEW_SETTINGS):
        assert _ArmTarget(base_target(), REVIEW_SETTINGS.get(arm)).config[CARRY_SETTING] == 0


def test_merge_adds_a_takes_answers_to_the_defaults_recording(tmp_path, monkeypatch):
    """#2192: merge keeps the default's answers, adds the take's new ones, refuses a clash."""
    take = tmp_path / "carry" / "take2"
    take.mkdir(parents=True)
    default = tmp_path / "default.json"
    default.write_text(json.dumps({"same": {"content": "a"}}))
    (take / "doc.json").write_text(json.dumps({"same": {"content": "a"}, "new": {"content": "b"}}))
    monkeypatch.setattr(benchmark_carry, "CARRY_DIR", tmp_path / "carry")
    monkeypatch.setattr(benchmark_carry, "default_take_path", lambda document_id, n: default)

    assert benchmark_carry.merge(2) == [("doc", 1)]
    assert json.loads(default.read_text()) == {"same": {"content": "a"}, "new": {"content": "b"}}
    assert benchmark_carry.merge(2) == [("doc", 0)]

    default.write_text(json.dumps({"same": {"content": "other"}}))
    with pytest.raises(SystemExit, match="1 answers differ"):
        benchmark_carry.merge(2)
