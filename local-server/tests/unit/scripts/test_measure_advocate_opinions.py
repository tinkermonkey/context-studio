"""
Unit tests (#1785): a reviewed proposal's verdicts are read as labels, the
sample keeps every changed operation, and opinions are scored against them.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from scripts.measure_advocate_opinions import (
    KEPT,
    REJECTED,
    REJECTED_WITH_END,
    RETYPED,
    _pending_copy,
    cost_usd,
    label_operations,
    pick_sample,
    run_costs,
    score,
)


def _individual(seq, ref, status, applied_class=None):
    return {
        "seq": seq,
        "op": "create",
        "kind": "individual",
        "ref": ref,
        "target_id": None,
        "fields": {"title": ref, "class_ids": ["c-assessment"]},
        "status": status,
        "applied_fields": {"title": ref, "class_ids": [applied_class]} if applied_class else None,
        "notes": "benchmark tier: core",
        "rationale": None,
        "evidence": [{"quote": ref}],
    }


def _relationship(seq, source, target, status):
    return {
        "seq": seq,
        "op": "create",
        "kind": "relationship",
        "ref": None,
        "target_id": None,
        "fields": {
            "source_id": f"${source}",
            "target_id": f"${target}",
            "property_definition_id": "p",
        },
        "status": status,
        "applied_fields": None,
        "notes": None,
        "rationale": None,
        "evidence": [],
    }


PROPOSAL = {
    "taxonomy_id": "t",
    "title": "Gold check: Edit check",
    "client_metadata": {"source_id": "s"},
    "operations": [
        _individual(1, "a", "applied"),
        _individual(2, "b", "applied", applied_class="c-driver"),
        _individual(3, "c", "rejected"),
        # Applied with the class it was proposed with: kept
        _individual(4, "d", "applied", applied_class="c-assessment"),
        _relationship(5, "a", "b", "applied"),
        _relationship(6, "a", "c", "rejected"),
        _relationship(7, "a", "d", "rejected"),
    ],
}


def test_labels_tell_kept_retyped_rejected_and_rejected_with_an_end():
    assert label_operations(PROPOSAL) == {
        1: KEPT,
        2: RETYPED,
        3: REJECTED,
        4: KEPT,
        5: KEPT,
        6: REJECTED_WITH_END,
        7: REJECTED,
    }


def test_the_copy_is_pending_and_carries_no_verdict_or_tier():
    copy = _pending_copy(PROPOSAL, "dataset")
    assert copy["dataset_id"] == "dataset" and copy["review_only"] is True
    assert copy["title"] == "Extraction: Edit check"
    assert copy["client_metadata"] == {"source_id": "s"}
    for operation in copy["operations"]:
        assert not {"status", "applied_fields", "notes"} & set(operation)
    assert copy["operations"][1]["fields"]["class_ids"] == ["c-assessment"]


def test_the_sample_keeps_every_changed_operation_and_draws_kept_ones_by_kind():
    labels = {s: KEPT for s in range(1, 41)}
    labels.update({41: REJECTED, 42: RETYPED, 43: REJECTED_WITH_END})
    kinds = {s: "individual" if s <= 30 else "relationship" for s in range(1, 44)}
    sample = pick_sample(labels, kinds, size=10, seed=7)
    assert len(sample) == 10
    assert {41, 42} <= set(sample) and 43 not in sample
    kept = [s for s in sample if labels[s] == KEPT]
    # 30 individuals and 10 relationships kept: 8 places split 6 and 2
    assert sum(kinds[s] == "individual" for s in kept) == 6
    assert sample == pick_sample(labels, kinds, size=10, seed=7)


def test_score_counts_the_panel_and_each_advocate():
    labels = {1: KEPT, 2: RETYPED, 3: REJECTED, 4: KEPT, 6: REJECTED_WITH_END}
    opinions = [
        {"advocate_id": "x", "advocate_name": "Ontologist", "seq": 2, "stance": "oppose"},
        {"advocate_id": "x", "advocate_name": "Ontologist", "seq": 1, "stance": "concern"},
        {"advocate_id": "y", "advocate_name": "Engineer", "seq": 3, "stance": "concern"},
        {"advocate_id": "y", "advocate_name": "Engineer", "seq": 4, "stance": "support"},
        # Not scored: outside the labels a verdict covers, or on the whole proposal
        {"advocate_id": "y", "advocate_name": "Engineer", "seq": 6, "stance": "oppose"},
        {"advocate_id": "y", "advocate_name": "Engineer", "seq": None, "stance": "oppose"},
    ]
    opposed = score(labels, [1, 2, 3, 4, 6], opinions)
    assert opposed["panel"]["flagged"] == 1
    assert opposed["panel"]["precision"] == {"hits": 1, "of": 1, "rate": 1.0}
    assert opposed["panel"]["recall"] == {"hits": 1, "of": 2, "rate": 0.5}
    assert opposed["panel"]["retyped_recall"]["hits"] == 1
    assert opposed["Engineer"]["flagged"] == 0
    assert opposed["Engineer"]["precision"]["rate"] is None

    flagged = score(labels, [1, 2, 3, 4, 6], opinions, ("oppose", "concern"))
    assert flagged["panel"]["recall"] == {"hits": 2, "of": 2, "rate": 1.0}
    assert flagged["panel"]["kept_flagged"] == {"hits": 1, "of": 2, "rate": 0.5}
    assert flagged["Ontologist"]["precision"] == {"hits": 1, "of": 2, "rate": 0.5}


def test_run_costs_price_every_input_token_uncached():
    costs = run_costs(
        {
            "model": "claude-sonnet-5-5",
            "tokens_in": 1_000_000,
            "tokens_out": 100_000,
            "wall_ms": 5.0,
            "advocates": [{"tool_calls": 3}, {"tool_calls": 2}],
        }
    )
    assert costs["tool_calls"] == 5
    assert costs["cost_usd"] == cost_usd("claude-sonnet-5-5", 1_000_000, 100_000) == 3.0
