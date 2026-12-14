"""
Unit tests (#1969): where a take of a benchmark target is kept, how its spread
over takes is measured, and how the ledger of paid calls is summed.
"""

import json
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts import benchmark_takes
from scripts.benchmark_replay import cassette_path, resolve_target
from scripts.benchmark_takes import ledger_cost, recorded_takes, spread, take_path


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
