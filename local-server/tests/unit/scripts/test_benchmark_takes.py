"""
Unit tests (#1969): where a take of a benchmark target is kept, how its spread
over takes is measured, and how the ledger of paid calls is summed.
"""

import json
import os
import sys
from types import SimpleNamespace

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts import benchmark_takes
from scripts.benchmark_replay import cassette_path, resolve_target
from scripts.benchmark_takes import (
    fill,
    ledger_cost,
    recorded_takes,
    score_takes,
    spread,
    take_path,
)
from tests.integration.pipelines._harness.cassettes import _compute_prompt_hash


def test_take_one_is_the_committed_recording_and_later_takes_have_folders_of_their_own():
    target = resolve_target("single_call")

    assert take_path(target, "edit_check", 1) == cassette_path("edit_check", target)
    later = take_path(target, "edit_check", 3)
    assert later.parts[-3:] == ("single_call", "take3", "edit_check.json")
    assert later.parent.parent.parent == benchmark_takes.TAKES_DIR


def test_recorded_takes_lists_the_committed_take_then_each_take_folder_in_order(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(benchmark_takes, "TAKES_DIR", tmp_path)
    for take in (10, 2, 3):
        (tmp_path / "find_then_type" / f"take{take}").mkdir(parents=True)

    assert recorded_takes(resolve_target("find_then_type")) == [1, 2, 3, 10]
    assert recorded_takes(resolve_target("single_call")) == [1]


def test_spread_is_the_mean_the_range_and_the_sample_deviation():
    assert spread([0.5, 0.6, 0.55]) == {"mean": 0.55, "range": 0.1, "sd": 0.05}
    assert spread([0.4]) == {"mean": 0.4, "range": 0.0, "sd": 0.0}


def test_ledger_cost_sums_calls_tokens_and_dollars_by_take(tmp_path, monkeypatch):
    ledger = tmp_path / "ledger.jsonl"
    usage = {"input": 10, "cache_write": 100, "cache_read": 1000, "output": 5}
    entries = [
        {"implementation": "single_call", "take": 2, "usage": usage, "usd": 0.5},
        {"implementation": "single_call", "take": 2, "usage": usage, "usd": 0.25},
        {"implementation": "find_then_type", "take": 3, "usage": usage, "usd": 0.125},
    ]
    ledger.write_text("\n".join(json.dumps(e) for e in entries) + "\n")
    monkeypatch.setattr(benchmark_takes, "LEDGER", ledger)

    cost = ledger_cost()

    assert cost["by_take"]["single_call take2"] == {
        "calls": 2,
        "input": 20,
        "cache_write": 200,
        "cache_read": 2000,
        "output": 10,
        "usd": 0.75,
    }
    assert cost["total"]["calls"] == 3
    assert cost["total"]["usd"] == 0.875


def test_only_takes_scored_whole_count_toward_the_spread_and_the_paired_deltas(monkeypatch):
    # take 2 of find_then_type was not recorded: it must not move either implementation's
    # spread, nor appear among the paired deltas; take 3 is scored for both.
    typed = {("single_call", 2): 0.6, ("single_call", 3): 0.5, ("find_then_type", 3): 0.3}
    measures = {
        "typed_f1": 0.0,
        "f1": 0.0,
        "relationship_recall": 0.0,
        "attribute_precision": 0.0,
        "attribute_recall": 0.0,
    }

    async def replay(target, take):
        value = typed.get((target.implementation, take))
        if value is None:
            return []
        return [
            SimpleNamespace(document_id="a", score=SimpleNamespace(metrics={"typed_f1": value}))
        ]

    def summarize(results, target):
        if not results:
            return {"status": "not_recorded", "documents": 0, "dev": {}, "holdout": {}}
        value = results[0].score.metrics["typed_f1"]
        split = {**measures, "typed_f1": value}
        return {"status": "scored", "documents": 1, "dev": split, "holdout": split}

    monkeypatch.setattr(benchmark_takes, "recorded_takes", lambda target: [2, 3])
    monkeypatch.setattr(benchmark_takes, "replay_take", replay)
    monkeypatch.setattr(benchmark_takes, "summarize", summarize)
    monkeypatch.setattr(benchmark_takes, "benchmark_documents", lambda: ["a"])

    report = score_takes()

    single, find = report["targets"]["single_call"], report["targets"]["find_then_type"]
    assert single["spread"]["dev_typed_f1"] == {"mean": 0.55, "range": 0.1, "sd": 0.0707}
    assert find["takes"][2]["status"] == "not_recorded"
    assert find["spread"]["dev_typed_f1"] == {"mean": 0.3, "range": 0.0, "sd": 0.0}
    assert find["document_spread"] == {"a": {"mean": 0.3, "range": 0.0, "sd": 0.0}}
    assert list(report["paired_deltas"]["by_take"]) == [3]
    assert report["paired_deltas"]["by_take"][3]["dev_typed_f1"] == 0.2


def test_fill_adds_the_new_answers_to_the_take_and_keeps_the_recorded_ones(tmp_path, monkeypatch):
    # The take answers the find prompt; the fill prompt is new and goes to the model
    model = "claude-test"
    found = _compute_prompt_hash("find", "doc", model, 0.0, None)
    unused = "an answer no prompt of this run asks for"
    path = tmp_path / "edit_check.json"
    recorded = {
        found: {
            "content": "{}",
            "tokens_in": 1,
            "tokens_out": 1,
            "model": model,
            "finish_reason": "stop",
        },
        unused: {
            "content": "{}",
            "tokens_in": 1,
            "tokens_out": 1,
            "model": model,
            "finish_reason": "stop",
        },
    }
    path.write_text(json.dumps(recorded))
    live_calls = []

    class Live:
        def complete(self, **kwargs):
            live_calls.append(kwargs["system_prompt"])
            return SimpleNamespace(
                content='{"individuals": []}',
                tokens_in=5,
                tokens_out=3,
                duration_ms=1.0,
                finish_reason="stop",
                model=model,
            )

    async def extract(ontology, provider, document_id, target, **kwargs):
        provider.complete(system_prompt="find", user_prompt="doc", model=model)
        provider.complete(system_prompt="fill", user_prompt="doc", model=model)
        return [], []

    monkeypatch.setattr(benchmark_takes, "take_path", lambda target, document, take: path)
    monkeypatch.setattr(benchmark_takes, "metered_router", lambda ledger, where, phase: Live())
    monkeypatch.setattr(benchmark_takes, "extract_document", extract)
    monkeypatch.setattr(benchmark_takes, "benchmark_ontology", lambda: None)
    monkeypatch.setattr(benchmark_takes, "FILL_LEDGER", tmp_path / "fill_ledger.jsonl")

    fill("single_call", 1, ["edit_check"], 1.0)

    assert live_calls == ["fill"]
    saved = json.loads(path.read_text())
    assert set(saved) == {found, unused, _compute_prompt_hash("fill", "doc", model, 0.0, None)}
    assert saved[found] == recorded[found]
    assert not (tmp_path / "edit_check.fill.json").exists()

    # Run again, every prompt is answered: nothing is called and the file stays as it is
    fill("single_call", 1, ["edit_check"], 1.0)
    assert live_calls == ["fill"]
    assert json.loads(path.read_text()) == saved
