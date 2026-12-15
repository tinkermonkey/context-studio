"""
Unit tests (#1785): a reviewed proposal's verdicts are read as labels, the
sample keeps every changed operation, and opinions are scored against them.
#2197: an items file's known-good and known-bad changes are proposed in a
seeded order, labelled, and recall is split by fault.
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
    failed_advocates,
    item_labels,
    item_operation,
    label_operations,
    order_items,
    pick_sample,
    recall_by_fault,
    resolve_classes,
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


def _item(key, label, fault=None):
    return {"key": key, "label": label, "fault": fault}


def test_items_are_asked_in_a_seeded_order_that_mixes_good_and_bad():
    items = [_item(f"g{i}", "good") for i in range(6)] + [
        _item(f"b{i}", "bad", "visible") for i in range(6)
    ]
    ordered = order_items(items, seed=2026)
    assert ordered == order_items(items, seed=2026)
    assert sorted(i["key"] for i in ordered) == sorted(i["key"] for i in items)
    assert [i["label"] for i in ordered] != [i["label"] for i in items]


def test_an_item_reads_as_kept_or_rejected_with_its_fault():
    labels, faults = item_labels([_item("g1", "good"), _item("b1", "bad", "lookup")])
    assert labels == {1: KEPT, 2: REJECTED}
    assert faults == {1: "none", 2: "lookup"}


def test_an_item_operation_names_its_classes_by_id_and_keeps_other_text():
    spec = {
        "op": "create",
        "kind": "property",
        "ref": "a_serves_b",
        "fields": {
            "identifier": "a_serves_b",
            "description": "class:a is how the text happens to start",
            "domain_class_id": "class:a",
            "range_class_id": "class:b",
        },
    }
    operation = item_operation(spec, 3, None, {"a": "id-a", "b": "id-b"})
    assert operation["seq"] == 3 and operation["ref"] == "a_serves_b"
    assert "target_id" not in operation
    assert operation["fields"]["domain_class_id"] == "id-a"
    assert operation["fields"]["range_class_id"] == "id-b"
    assert operation["fields"]["description"] == "class:a is how the text happens to start"
    update = item_operation({"op": "update", "kind": "class", "fields": {}}, 1, "id-a", {})
    assert update["target_id"] == "id-a" and "ref" not in update
    assert resolve_classes({"class_id": "class:a"}, {"a": "id-a"}) == {"class_id": "id-a"}


def test_recall_by_fault_counts_the_bad_operations_flagged_in_each_group():
    faults = {1: "none", 2: "inverse", 3: "inverse", 4: "lookup"}
    opinions = [
        {"seq": 1, "stance": "oppose"},
        {"seq": 2, "stance": "concern"},
        {"seq": 4, "stance": "oppose"},
        {"seq": None, "stance": "oppose"},
    ]
    opposed = recall_by_fault(faults, opinions, ("oppose",))
    assert opposed == {
        "inverse": {"hits": 0, "of": 2, "rate": 0.0},
        "lookup": {"hits": 1, "of": 1, "rate": 1.0},
    }
    assert recall_by_fault(faults, opinions, ("oppose", "concern"))["inverse"]["hits"] == 1


def test_a_run_names_the_advocates_that_failed():
    summary = {
        "advocates": [
            {
                "name": "Ontologist",
                "status": "failed",
                "failure_reason": "cut off at the output limit",
            },
            {"name": "Engineer", "status": "answered", "failure_reason": None},
        ]
    }
    assert failed_advocates(summary) == [
        {"name": "Ontologist", "failure_reason": "cut off at the output limit"}
    ]
    assert failed_advocates({}) == []
