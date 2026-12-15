"""
Unit tests (#2084): gold's attribute values are proposed one per operation for
a person to check, and the verdicts are written back to `data_evidence`.
"""

import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import copy

import pytest

from scripts.extraction_benchmark import (
    GOLD_CHECK_KEY,
    _attribute_dataset,
    attribute_operations,
    describe_values,
    rewrite_attributes,
    written_by,
)
from tests.unit.scripts.test_extraction_benchmark_gold_check import (
    AT,
    by_key,
    decide,
    gold_file,
)

PASSAGE = {"quote": "Reference check", "start": 20, "end": 35}
ENTITIES = {"edit-check": "ent-1", "editors": "ent-3"}


def gold_with_values() -> dict:
    """The gold-check test file, with two values on one individual and one checked already."""
    gold = gold_file()
    items = by_key(gold)
    items["edit-check"]["data"] = {"status": "delivered", "priority": "high"}
    items["edit-check"]["data_evidence"] = {
        "status": dict(PASSAGE),
        "priority": {
            **PASSAGE,
            "checked": {"by": "user", "at": "2026-12-01", "proposal": "earlier"},
        },
    }
    items["editors"]["data"] = {"category": "primary"}
    items["editors"]["data_evidence"] = {"category": {"quote": "editors", "start": 40, "end": 47}}
    return gold


def attribute_proposal(gold: dict) -> dict:
    operations, mapping, _ = attribute_operations(gold, ENTITIES, "src-1")
    return {
        "id": "proposal-2",
        "taxonomy_id": "tax-1",
        "client_metadata": {
            "source_id": "src-1",
            GOLD_CHECK_KEY: {
                "document": "doc",
                "elements": {},
                "relationships": {},
                "attributes": mapping,
            },
        },
        "operations": [
            {**o, "id": f"op-{o['seq']}", "status": "pending", "added_by_reviewer": False}
            for o in operations
        ],
    }


class TestAttributeOperations:
    def test_one_update_per_individual_with_its_unchecked_values_and_their_passages(self):
        gold = gold_with_values()
        by_key(gold)["edit-check"]["data"]["kind"] = "tool"
        by_key(gold)["edit-check"]["data_evidence"]["kind"] = {
            "quote": "Edit Check",
            "start": 0,
            "end": 10,
        }

        proposal = attribute_proposal(gold)

        operations = proposal["operations"]
        assert [(o["op"], o["target_id"]) for o in operations] == [
            ("update", "ent-1"),
            ("update", "ent-3"),
        ]
        assert operations[0]["fields"] == {
            "data_properties": {"status": "delivered", "kind": "tool"}
        }
        assert [e["quote"] for e in operations[0]["evidence"]] == ["Reference check", "Edit Check"]
        assert proposal["client_metadata"][GOLD_CHECK_KEY]["attributes"] == {
            "1": {"key": "edit-check", "attributes": ["status", "kind"]},
            "2": {"key": "editors", "attributes": ["category"]},
        }

    def test_a_value_whose_individual_is_not_in_the_dataset_is_left_out_and_named(self):
        operations, _, missing = attribute_operations(
            gold_with_values(), {"edit-check": "ent-1"}, "src-1"
        )

        assert [o["target_id"] for o in operations] == ["ent-1"]
        assert missing == ["editors"]

    def test_a_gold_file_with_every_value_checked_proposes_nothing(self):
        assert attribute_operations(gold_file(), ENTITIES, "src-1") == ([], {}, [])

    def test_each_update_describes_the_class_and_the_attributes_it_sets(self):
        cls = {
            "title": "Feature",
            "description": "A unit of product functionality.",
            "attributes": [
                {
                    "identifier": "status",
                    "description": "Where it stands",
                    "allowed_values": ["planned", "delivered"],
                },
                {"identifier": "priority", "description": "How much it matters."},
            ],
        }

        operations, _, _ = attribute_operations(
            gold_with_values(), ENTITIES, "src-1", {"product.softwarecapability": cls}
        )

        assert operations[0]["rationale"] == (
            "Class: Feature (product.softwarecapability). A unit of product functionality."
            "\n\nstatus: Where it stands. Allowed: planned, delivered."
        )
        assert describe_values("x.y", None, ["a"]) == "Class x.y"


class TestRewriteAttributes:
    def test_an_accepted_value_is_marked_checked(self):
        gold = gold_with_values()
        proposal = attribute_proposal(gold)

        result = rewrite_attributes(gold, proposal, [decide(proposal, 1, "applied")]).gold

        passage = by_key(result)["edit-check"]["data_evidence"]["status"]
        assert passage["checked"] == {"by": "user", "at": AT, "proposal": "proposal-2"}
        assert by_key(result)["edit-check"]["data"]["status"] == "delivered"
        assert "checked" not in by_key(result)["editors"]["data_evidence"]["category"]
        assert written_by(result, "proposal-2")

    def test_a_rejected_value_leaves_data_and_its_note_is_reported(self):
        gold = gold_with_values()
        proposal = attribute_proposal(gold)

        rewrite = rewrite_attributes(
            gold, proposal, [decide(proposal, 2, "rejected", reason="It says secondary")]
        )

        editors = by_key(rewrite.gold)["editors"]
        assert "data" not in editors and "data_evidence" not in editors
        assert any("the note says: It says secondary" in n for n in rewrite.notes)

    def test_the_input_is_left_as_it_is_and_undecided_values_change_nothing(self):
        gold = gold_with_values()
        before = copy.deepcopy(gold)
        proposal = attribute_proposal(gold)

        result = rewrite_attributes(gold, proposal, []).gold

        assert gold == before
        assert result == before

    def test_an_edited_value_replaces_the_value_and_is_checked(self):
        gold = gold_with_values()
        proposal = attribute_proposal(gold)
        decision = decide(
            proposal,
            1,
            "applied",
            "applied_with_edits",
            applied_fields={"data_properties": {"status": "developing"}},
        )

        result = rewrite_attributes(gold, proposal, [decision]).gold

        edit_check = by_key(result)["edit-check"]
        assert edit_check["data"]["status"] == "developing"
        assert edit_check["data_evidence"]["status"]["checked"]["proposal"] == "proposal-2"

    def test_a_policy_decision_is_not_a_verdict(self):
        gold = gold_with_values()
        proposal = attribute_proposal(gold)
        decision = {**decide(proposal, 1, "applied"), "decided_by": "policy"}

        assert rewrite_attributes(gold, proposal, [decision]).gold == gold


class EmptyDatasetApi:
    """An API whose attribute check dataset exists but holds no individuals."""

    def get(self, path: str, **params):
        if path == "/api/datasets":
            return [{"id": "ds-1", "identifier": "gold-attributes-software_design_pattern"}]
        if path == "/api/individuals":
            return {"items": []}
        raise AssertionError(f"unexpected GET {path}")


class TestAttributeDataset:
    def test_a_dataset_left_without_individuals_is_refused_with_what_to_do(self):
        schema = type("Schema", (), {"taxonomy_id": "tax-1"})()
        with pytest.raises(SystemExit, match="has no individuals.*Delete the dataset"):
            _attribute_dataset(EmptyDatasetApi(), schema, "software_design_pattern")
