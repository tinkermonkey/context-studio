"""
Unit tests (#1613): a gold check's proposal is built from a gold file, and the
decisions taken on it are written back by a pure rewrite of the gold file.
"""

import os
import shutil
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import copy
import json

import pytest

from scripts.extraction_benchmark import (
    GOLD_CHECK_KEY,
    class_reference,
    _with_origins,
    check_document,
    check_operations,
    gold_check_problem,
    gold_text,
    rewrite_gold,
    split_of,
    written_by,
)
from tests.integration.pipelines._harness.benchmark import (
    BENCHMARK_DIR,
    SCHEMA_BUNDLE,
    Predicted,
    benchmark_documents,
    load_gold,
    score,
    validate_gold,
)

AT = "2026-11-17T12:00:00+00:00"
CHECKED = {"by": "user", "at": AT, "proposal": "proposal-1"}


def rewrite(*args, **kwargs) -> dict:
    """The rewritten gold file."""
    return rewrite_gold(*args, **kwargs).gold


class _AnyProperty(dict):
    """Every relationship type's id, for building operations without a schema."""

    def __missing__(self, triple):
        return "prop:" + "|".join(triple)


def class_id(ref: str) -> str:
    return f"id:{ref}"


class _ClassIds(dict):
    def __missing__(self, ref):
        return class_id(ref)


class _ClassRefs(dict):
    def __missing__(self, identifier):
        if not identifier.startswith("id:"):
            raise KeyError(identifier)
        return identifier[3:]

    def __contains__(self, identifier):
        return isinstance(identifier, str) and identifier.startswith("id:")


CLASS_REF = _ClassRefs()


def proposal_of(gold: dict, document: str = "doc") -> dict:
    """The proposal a gold check makes of a gold file, as the API returns it: all pending."""
    operations, mapping = check_operations(gold, _ClassIds(), _AnyProperty(), "src-1")
    return {
        "id": "proposal-1",
        "taxonomy_id": "tax-1",
        "client_metadata": {
            "source_id": "src-1",
            GOLD_CHECK_KEY: {"document": document, **mapping},
        },
        "operations": [
            {**o, "id": f"op-{o['seq']}", "status": "pending", "added_by_reviewer": False}
            for o in operations
        ],
    }


def gold_file() -> dict:
    return {
        "format": "extraction-benchmark/1",
        "individuals": [
            {
                "key": "edit-check",
                "title": "Edit Check",
                "class": "product.softwarecapability",
                "tier": "core",
                "description": "Checks edits.",
                "aliases": ["Edit check"],
                "acceptable_classes": ["product.feature"],
                "evidence": [{"quote": "Edit check", "start": 0, "end": 10}],
            },
            {
                "key": "reference-check",
                "title": "Reference Check",
                "class": "product.feature",
                "tier": "core",
                "description": "Asks for a reference.",
                "evidence": [{"quote": "Reference check", "start": 20, "end": 35}],
            },
            {
                "key": "editors",
                "title": "Editors",
                "class": "business.businessactor",
                "tier": "supporting",
                "description": "People who edit.",
                "evidence": [{"quote": "editors", "start": 40, "end": 47}],
            },
        ],
        "relationships": [
            {
                "source": "reference-check",
                "predicate": "realizes",
                "target": "edit-check",
                "tier": "core",
                "evidence": [{"quote": "Reference check", "start": 20, "end": 35}],
            },
            {
                "source": "editors",
                "predicate": "uses",
                "target": "edit-check",
                "tier": "supporting",
                "evidence": [{"quote": "editors", "start": 40, "end": 47}],
            },
        ],
        "excluded": [{"label": "Edit filter", "reason": "Prior art."}],
    }


def decide(proposal, seq, status, decision=None, **fields):
    """Set an operation's outcome and return its decision, as the gold API lists it."""
    operation = next(o for o in proposal["operations"] if o["seq"] == seq)
    operation["status"] = status
    if status == "rejected":
        operation["reason"] = fields.get("reason")
        operation["reason_code"] = fields.get("reason_code")
    if fields.get("applied_fields") is not None:
        operation["applied_fields"] = fields["applied_fields"]
    return {
        "operation_id": operation["id"],
        "seq": seq,
        "decision": decision or ("rejected" if status == "rejected" else "applied"),
        "decided_by": "user",
        "decided_at": AT,
        "proposed": {"fields": dict(operation["fields"])},
        "applied_fields": fields.get("applied_fields"),
        "reason": fields.get("reason"),
        "reason_code": fields.get("reason_code"),
        "annotations": fields.get("annotations"),
        "added": False,
        "superseded_at": None,
    }


def by_key(gold: dict) -> dict:
    return {i["key"]: i for i in gold["individuals"]}


class TestCheckOperations:
    def test_each_element_keeps_its_gold_key_tier_and_acceptable_classes(self):
        proposal = proposal_of(gold_file(), "edit_check")

        individuals = [o for o in proposal["operations"] if o["kind"] == "individual"]
        assert [o["ref"] for o in individuals] == ["edit-check", "reference-check", "editors"]
        assert individuals[0]["fields"] == {
            "title": "Edit Check",
            "class_ids": ["id:product.softwarecapability"],
        }
        assert individuals[0]["evidence"][0]["source_id"] == "src-1"
        meta = proposal["client_metadata"][GOLD_CHECK_KEY]
        assert meta["elements"]["edit-check"] == {
            "key": "edit-check",
            "tier": "core",
            "acceptable_classes": ["product.feature"],
            "aliases": ["Edit check"],
        }
        [first, _] = [o for o in proposal["operations"] if o["kind"] == "relationship"]
        assert first["fields"]["source_id"] == "$reference-check"
        assert meta["relationships"][str(first["seq"])] == {
            "source": "reference-check",
            "predicate": "realizes",
            "target": "edit-check",
            "tier": "core",
        }

    def test_the_holdout_documents_are_the_holdout_split(self):
        assert split_of("microservices") == "holdout"
        assert split_of("activitypub") == "holdout"
        assert split_of("wikimedia_enterprise") == "dev"
        assert split_of("edit_check") == "dev"


class TestRoundTrip:
    @pytest.mark.parametrize("document", benchmark_documents())
    def test_no_decisions_give_the_gold_file_back(self, document):
        text = (BENCHMARK_DIR / document / "gold.json").read_text(encoding="utf-8")
        gold = json.loads(text)

        rewritten = rewrite(gold, proposal_of(gold, document), [], CLASS_REF)

        assert rewritten == gold
        assert gold_text(rewritten) == text

    def test_the_input_is_left_as_it_is(self):
        gold = gold_file()
        before = copy.deepcopy(gold)
        proposal = proposal_of(gold)
        decisions = [decide(proposal, 3, "rejected", reason="Not an element")]

        rewrite(gold, proposal, decisions, CLASS_REF)

        assert gold == before


class TestVerdicts:
    def test_correct_marks_it_checked(self):
        gold = gold_file()
        proposal = proposal_of(gold)

        rewritten = rewrite(gold, proposal, [decide(proposal, 1, "applied")], CLASS_REF)

        item = by_key(rewritten)["edit-check"]
        assert item["checked"] == CHECKED
        assert list(item)[-1] == "checked"  # the other keys keep their order
        assert {k: v for k, v in item.items() if k != "checked"} == by_key(gold)["edit-check"]
        assert "checked" not in by_key(rewritten)["reference-check"]

    def test_a_better_class_replaces_it_and_drops_the_old_one(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        edit = {"title": "Reference Check", "class_ids": ["id:product.softwarecapability"]}
        decision = decide(
            proposal, 2, "applied", decision="applied_with_edits", applied_fields=edit
        )

        item = by_key(rewrite(gold, proposal, [decision], CLASS_REF))["reference-check"]

        assert item["class"] == "product.softwarecapability"
        assert "acceptable_classes" not in item
        assert item["checked"] == CHECKED

    def test_a_better_class_keeps_the_old_one_when_marked_defensible(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        edit = {"title": "Reference Check", "class_ids": ["id:product.softwarecapability"]}
        decision = decide(
            proposal,
            2,
            "applied",
            decision="applied_with_edits",
            applied_fields=edit,
            annotations={"also_defensible": ["id:product.feature"]},
        )

        item = by_key(rewrite(gold, proposal, [decision], CLASS_REF))["reference-check"]

        assert item["class"] == "product.softwarecapability"
        assert item["acceptable_classes"] == ["product.feature"]

    def test_an_acceptable_class_chosen_as_the_class_leaves_the_acceptable_ones(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        edit = {"title": "Edit Check", "class_ids": ["id:product.feature"]}
        decision = decide(
            proposal, 1, "applied", decision="applied_with_edits", applied_fields=edit
        )

        item = by_key(rewrite(gold, proposal, [decision], CLASS_REF))["edit-check"]

        assert item["class"] == "product.feature"
        assert item["acceptable_classes"] == []

    def test_a_title_edit_keeps_the_old_title_as_an_alias(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        edit = {"title": "Edit check", "class_ids": ["id:product.softwarecapability"]}
        decision = decide(
            proposal, 1, "applied", decision="applied_with_edits", applied_fields=edit
        )

        item = by_key(rewrite(gold, proposal, [decision], CLASS_REF))["edit-check"]

        assert item["title"] == "Edit check"
        assert item["aliases"] == ["Edit Check"]

    def test_tier_and_also_defensible_annotations(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decision = decide(
            proposal,
            3,
            "applied",
            annotations={
                "tier": "core",
                "also_defensible": ["id:business.businessrole", "id:business.businessactor"],
            },
        )

        item = by_key(rewrite(gold, proposal, [decision], CLASS_REF))["editors"]

        assert item["tier"] == "core"
        # Its own class is never one of its acceptable ones
        assert item["acceptable_classes"] == ["business.businessrole"]
        assert list(item)[:5] == ["key", "title", "class", "tier", "description"]

    @pytest.mark.parametrize(
        ("reason", "reason_code", "written"),
        [
            ("Named only as prior art", "out_of_scope", "Named only as prior art"),
            (None, "too_generic", "Too generic to be an element."),
            (None, None, "Rejected in review."),
        ],
    )
    def test_not_an_element_moves_to_excluded_with_its_relationships(
        self, reason, reason_code, written
    ):
        gold = gold_file()
        proposal = proposal_of(gold)
        decision = decide(proposal, 3, "rejected", reason=reason, reason_code=reason_code)

        rewritten = rewrite(gold, proposal, [decision], CLASS_REF)

        assert "editors" not in by_key(rewritten)
        assert rewritten["excluded"][-1] == {"label": "Editors", "reason": written}
        assert [r["source"] for r in rewritten["relationships"]] == ["reference-check"]

    def test_added_from_the_text_is_a_new_individual(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        proposal["operations"].append(
            {
                "id": "op-added",
                "seq": 99,
                "op": "create",
                "kind": "individual",
                "status": "applied",
                "added_by_reviewer": True,
                "fields": {"title": "Edit Check", "class_ids": ["id:product.feature"]},
                "evidence": [
                    {
                        "source_id": "src-1",
                        "page": None,
                        "start": 50,
                        "end": 60,
                        "quote": "Edit Check",
                    }
                ],
            }
        )
        decision = {
            **decide(proposal, 99, "applied", annotations={"tier": "core"}),
            "added": True,
        }

        rewritten = rewrite(gold, proposal, [decision], CLASS_REF)

        added = rewritten["individuals"][-1]
        assert added == {
            "key": "edit-check-2",
            "title": "Edit Check",
            "class": "product.feature",
            "tier": "core",
            "description": "",
            "evidence": [{"quote": "Edit Check", "start": 50, "end": 60}],
            "checked": CHECKED,
        }

    def test_an_added_element_without_a_tier_is_supporting(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        proposal["operations"].append(
            {
                "id": "op-added",
                "seq": 99,
                "op": "create",
                "kind": "individual",
                "status": "applied",
                "added_by_reviewer": True,
                "fields": {
                    "title": "Visual Editor",
                    "class_ids": ["id:application.applicationcomponent"],
                },
                "evidence": [],
            }
        )

        rewritten = rewrite(gold, proposal, [decide(proposal, 99, "applied")], CLASS_REF)

        assert rewritten["individuals"][-1]["key"] == "visual-editor"
        assert rewritten["individuals"][-1]["tier"] == "supporting"

    def test_relationships_applied_are_checked_and_rejected_removed(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        realizes, uses = [o["seq"] for o in proposal["operations"] if o["kind"] == "relationship"]
        decisions = [decide(proposal, realizes, "applied"), decide(proposal, uses, "rejected")]

        rewritten = rewrite(gold, proposal, decisions, CLASS_REF)

        [kept] = rewritten["relationships"]
        assert (kept["source"], kept["checked"]) == ("reference-check", CHECKED)
        assert by_key(rewritten).keys() == by_key(gold).keys()

    def test_pending_and_failed_change_nothing(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        proposal["operations"][0]["status"] = "failed"

        assert rewrite(gold, proposal, [], CLASS_REF) == gold

    def test_a_superseded_decision_is_ignored(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decision = {**decide(proposal, 1, "applied"), "superseded_at": AT}
        proposal["operations"][0]["status"] = "pending"

        assert rewrite(gold, proposal, [decision], CLASS_REF) == gold


def split(proposal, seq, titles, part_fields=None, carry=None):
    """
    Split the element at `seq` into parts with these titles, as the review does:
    it is rejected with reason_code split and each part is added and applied.
    Each relationship naming it is rejected with reason_code split and no
    decision, and carried to the parts `carry` gives it (relationship seq ->
    part indexes; every part by default) as pending copies. Returns the
    decisions.
    """
    element = next(o for o in proposal["operations"] if o["seq"] == seq)
    named = f"${element['ref']}"
    decisions = [
        decide(
            proposal,
            seq,
            "rejected",
            reason=f"split into {'; '.join(titles)}",
            reason_code="split",
        )
    ]
    last = max(o["seq"] for o in proposal["operations"])
    parts = []
    for title in titles:
        last += 1
        part = {
            "id": f"op-{last}",
            "seq": last,
            "op": "create",
            "kind": "individual",
            "status": "applied",
            "added_by_reviewer": True,
            "split_from": element["id"],
            "ref": f"{element['ref']}_part{last}",
            "fields": {
                "title": title,
                "class_ids": element["fields"]["class_ids"],
                **(part_fields or {}),
            },
            "evidence": element["evidence"],
        }
        proposal["operations"].append(part)
        parts.append(part)
        decisions.append({**decide(proposal, last, "applied"), "added": True})
    relationships = [
        o
        for o in proposal["operations"]
        if o["kind"] == "relationship"
        and o["status"] == "pending"
        and named in o["fields"].values()
    ]
    for relationship in relationships:
        relationship.update(status="rejected", reason_code="split")
        for index in (carry or {}).get(relationship["seq"], range(len(parts))):
            last += 1
            fields = {
                name: f"${parts[index]['ref']}" if value == named else value
                for name, value in relationship["fields"].items()
            }
            proposal["operations"].append(
                {
                    **relationship,
                    "id": f"op-{last}",
                    "seq": last,
                    "status": "pending",
                    "reason_code": None,
                    "split_from": relationship["id"],
                    "fields": fields,
                }
            )
    return decisions


def copy_seq(proposal, seq, part_title):
    """The seq of the copy of relationship `seq` carried to the part with this title."""
    part = next(
        o
        for o in proposal["operations"]
        if o.get("split_from") and o["fields"].get("title") == part_title
    )
    original = next(o for o in proposal["operations"] if o["seq"] == seq)
    return next(
        o["seq"]
        for o in proposal["operations"]
        if o.get("split_from") == original["id"] and f"${part['ref']}" in o["fields"].values()
    )


class TestSplitPartKeepsTheTitle:
    """
    #2139: when a part of a split keeps the element's title, gold keeps the
    element as that part; the other parts are added and nothing is excluded.
    """

    def test_the_element_stays_as_the_part_and_the_others_are_added(self):
        gold = gold_file()
        proposal = proposal_of(gold)

        result = rewrite(
            gold, proposal, split(proposal, 1, ["Edit Check", "Paste Check"]), CLASS_REF
        )

        items = by_key(result)
        assert {**items["edit-check"], "checked": None} == {
            **gold["individuals"][0],
            "checked": None,
        }
        assert items["edit-check"]["checked"] == CHECKED
        assert "Edit Check" not in {e["label"] for e in result["excluded"]}
        assert result["excluded"] == gold["excluded"]
        assert result["individuals"][-1]["title"] == "Paste Check"
        assert [i["title"] for i in result["individuals"]].count("Edit Check") == 1
        # What uses it still does.
        assert result["relationships"] == gold["relationships"]

    def test_an_alias_is_the_title_kept(self):
        gold = gold_file()
        proposal = proposal_of(gold)

        result = rewrite(
            gold, proposal, split(proposal, 1, ["Edit check", "Paste Check"]), CLASS_REF
        )

        assert by_key(result)["edit-check"]["title"] == "Edit check"
        assert "Edit Check" in by_key(result)["edit-check"]["aliases"]
        assert result["excluded"] == gold["excluded"]

    def test_the_part_s_class_is_the_element_s(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = split(
            proposal,
            1,
            ["Edit Check", "Paste Check"],
            part_fields={"class_ids": ["id:product.feature"]},
        )

        result = rewrite(gold, proposal, decisions, CLASS_REF)

        assert by_key(result)["edit-check"]["class"] == "product.feature"

    def test_with_no_part_keeping_it_the_element_is_excluded_as_split(self):
        gold = gold_file()
        proposal = proposal_of(gold)

        result = rewrite(
            gold, proposal, split(proposal, 1, ["Desktop Edit Check", "Paste Check"]), CLASS_REF
        )

        assert "edit-check" not in by_key(result)
        assert result["excluded"][-1] == {
            "label": "Edit Check",
            "reason": "split into Desktop Edit Check; Paste Check",
        }

    def test_a_relationship_takes_the_verdict_on_its_copy_to_the_part(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = split(proposal, 1, ["Edit Check", "Paste Check"])
        realizes, uses = (
            o["seq"]
            for o in proposal["operations"]
            if o["kind"] == "relationship" and o["status"] == "rejected"
        )
        decisions += [
            decide(proposal, copy_seq(proposal, realizes, "Edit Check"), "rejected"),
            decide(proposal, copy_seq(proposal, uses, "Edit Check"), "applied"),
        ]

        result = rewrite(gold, proposal, decisions, CLASS_REF)

        assert [(r["source"], r["predicate"], r["target"]) for r in result["relationships"]] == [
            ("editors", "uses", "edit-check")
        ]
        assert result["relationships"][0]["checked"] == CHECKED

    def test_a_relationship_carried_only_to_another_part_is_removed(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        uses = next(
            o["seq"]
            for o in proposal["operations"]
            if o["kind"] == "relationship" and o["fields"].get("source_id") == "$editors"
        )
        decisions = split(proposal, 1, ["Edit Check", "Paste Check"], carry={uses: [1]})

        written = rewrite_gold(gold, proposal, decisions, CLASS_REF)

        assert [r["source"] for r in written.gold["relationships"]] == ["reference-check"]
        assert any("carried only to other parts" in n for n in written.notes)

    def test_a_part_taking_an_alias_is_added_and_the_alias_dropped(self):
        gold = gold_file()
        gold["individuals"][0]["aliases"].append("Check on edit")
        proposal = proposal_of(gold)

        written = rewrite_gold(
            gold, proposal, split(proposal, 1, ["Check on edit", "Edit Check"]), CLASS_REF
        )

        items = by_key(written.gold)
        # The title is kept over an alias, whatever the order of the parts.
        assert items["edit-check"]["title"] == "Edit Check"
        assert items["edit-check"]["aliases"] == ["Edit check"]
        assert written.gold["individuals"][-1]["title"] == "Check on edit"
        assert any("Check on edit" in n for n in written.notes)

    def test_a_part_split_again_keeps_the_title_through_it(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = split(proposal, 1, ["Edit and Paste Check", "Undo Check"])
        both = next(
            o["seq"]
            for o in proposal["operations"]
            if o["fields"].get("title") == "Edit and Paste Check"
        )
        decisions = [d for d in decisions if d["seq"] != both]
        decisions += split(proposal, both, ["Edit Check", "Paste Check"])

        result = rewrite(gold, proposal, decisions, CLASS_REF)

        assert by_key(result)["edit-check"]["checked"] == CHECKED
        assert result["excluded"] == gold["excluded"]
        assert [i["title"] for i in result["individuals"][3:]] == ["Undo Check", "Paste Check"]
        assert len(result["relationships"]) == 2

    def test_written_again_it_changes_nothing_more(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = split(proposal, 1, ["Edit Check", "Paste Check"])

        once = rewrite(gold, proposal, decisions, CLASS_REF)

        assert rewrite(once, proposal, decisions, CLASS_REF) == once


def test_a_split_part_keeping_the_title_validates_on_a_real_gold_file(tmp_path):
    """#2139: edit_check with an element split into itself and a new part passes validate."""
    document = "edit_check"
    shutil.copy(BENCHMARK_DIR / SCHEMA_BUNDLE, tmp_path / SCHEMA_BUNDLE)
    folder = tmp_path / document
    folder.mkdir()
    shutil.copy(BENCHMARK_DIR / document / "source.md", folder / "source.md")
    gold = json.loads((BENCHMARK_DIR / document / "gold.json").read_text(encoding="utf-8"))
    proposal = proposal_of(gold, document)
    first = gold["individuals"][0]

    decisions = split(proposal, 1, [first["title"], f"{first['title']} follow-up"])
    rewritten = rewrite(gold, proposal, decisions, CLASS_REF)
    (folder / "gold.json").write_text(gold_text(rewritten), encoding="utf-8")

    assert validate_gold(document, tmp_path) == []
    items = by_key(rewritten)
    assert items[first["key"]]["checked"]["proposal"] == "proposal-1"
    assert rewritten["individuals"][-1]["title"] == f"{first['title']} follow-up"
    assert rewritten.get("excluded") == gold.get("excluded")
    assert len(rewritten["relationships"]) == len(gold["relationships"])


class TestSplitInGold:
    """
    #2137: a split after a decision (the accept or reject reopened, its
    decision superseded) writes the same gold as a split before one.
    """

    @staticmethod
    def split(proposal, decided_first):
        """Split Edit Check (seq 1) into two parts; its relationships go to the first."""
        gold_decisions = []
        relationships = [
            o
            for o in proposal["operations"]
            if o["kind"] == "relationship" and "$edit-check" in o["fields"].values()
        ]
        if decided_first:
            for seq in [1] + [r["seq"] for r in relationships]:
                gold_decisions.append({**decide(proposal, seq, "applied"), "superseded_at": AT})
        gold_decisions.append(
            decide(
                proposal,
                1,
                "rejected",
                reason="split into Desktop Edit Check; Paste Check",
                reason_code="split",
            )
        )
        element = proposal["operations"][0]
        seq = max(o["seq"] for o in proposal["operations"])
        for title in ("Desktop Edit Check", "Paste Check"):
            seq += 1
            proposal["operations"].append(
                {
                    "id": f"op-{seq}",
                    "seq": seq,
                    "op": "create",
                    "kind": "individual",
                    "status": "applied",
                    "added_by_reviewer": True,
                    "split_from": element["id"],
                    "ref": f"edit-check_part{seq}",
                    "fields": {"title": title, "class_ids": element["fields"]["class_ids"]},
                    "evidence": element["evidence"],
                }
            )
            gold_decisions.append({**decide(proposal, seq, "applied"), "added": True})
        for relationship in relationships:
            # Carried to the parts with no decision of its own.
            relationship.update(status="rejected", reason_code="split")
        return gold_decisions

    def test_a_split_after_a_decision_writes_what_a_split_before_one_does(self):
        gold = gold_file()
        before = proposal_of(gold)
        after = proposal_of(gold)

        split_first = rewrite(gold, before, self.split(before, False), CLASS_REF)
        decided_first = rewrite(gold, after, self.split(after, True), CLASS_REF)

        assert decided_first == split_first
        assert "edit-check" not in by_key(decided_first)
        assert decided_first["excluded"][-1] == {
            "label": "Edit Check",
            "reason": "split into Desktop Edit Check; Paste Check",
        }
        assert [i["title"] for i in decided_first["individuals"][-2:]] == [
            "Desktop Edit Check",
            "Paste Check",
        ]


def test_written_back_on_a_real_gold_file_it_still_validates(tmp_path):
    """Each verdict on edit_check, written as write-gold writes it, passes validate."""
    document = "edit_check"
    shutil.copy(BENCHMARK_DIR / SCHEMA_BUNDLE, tmp_path / SCHEMA_BUNDLE)
    folder = tmp_path / document
    folder.mkdir()
    shutil.copy(BENCHMARK_DIR / document / "source.md", folder / "source.md")
    gold = json.loads((BENCHMARK_DIR / document / "gold.json").read_text(encoding="utf-8"))
    source = (folder / "source.md").read_text(encoding="utf-8")
    proposal = proposal_of(gold, document)
    ends = {k for r in gold["relationships"] for k in (r["source"], r["target"])}
    # A class edit on an element no relationship uses (one that does could leave a
    # relationship that is no type of the schema: validate refuses that, and write-gold
    # then leaves the file as it was)
    seq, retyped = next(
        (n, item)
        for n, item in enumerate(gold["individuals"], start=1)
        if item["key"] not in ends and item.get("acceptable_classes")
    )
    dropped_seq, dropped = next(
        (n, item)
        for n, item in enumerate(gold["individuals"], start=1)
        if item["key"] not in ends and n != seq
    )
    other_class = retyped["acceptable_classes"][0]
    quote = "Reference check"
    start = source.index(quote)
    proposal["operations"].append(
        {
            "id": "op-added",
            "seq": 999,
            "op": "create",
            "kind": "individual",
            "status": "applied",
            "added_by_reviewer": True,
            "fields": {"title": "A reviewer's element", "class_ids": ["id:product.feature"]},
            "evidence": [{"start": start, "end": start + len(quote), "quote": quote}],
        }
    )
    relationship_seq = next(o["seq"] for o in proposal["operations"] if o["kind"] == "relationship")
    decisions = [
        decide(
            proposal,
            seq,
            "applied",
            decision="applied_with_edits",
            applied_fields={"title": retyped["title"], "class_ids": [f"id:{other_class}"]},
            annotations={"tier": "supporting", "also_defensible": [f"id:{retyped['class']}"]},
        ),
        decide(proposal, 1, "applied"),
        decide(proposal, dropped_seq, "rejected", reason_code="mentioned_only"),
        decide(proposal, relationship_seq, "rejected"),
        decide(proposal, 999, "applied"),
    ]

    rewritten = rewrite(gold, proposal, decisions, CLASS_REF)
    (folder / "gold.json").write_text(gold_text(rewritten), encoding="utf-8")

    assert validate_gold(document, tmp_path) == []
    items = by_key(rewritten)
    assert items[retyped["key"]]["class"] == other_class
    assert retyped["class"] in items[retyped["key"]]["acceptable_classes"]
    assert dropped["key"] not in items
    assert len(rewritten["relationships"]) == len(gold["relationships"]) - 1
    assert rewritten["individuals"][-1]["key"] == "a-reviewer-s-element"


def test_a_class_is_read_by_the_reference_source_whatever_its_first_is():
    """A bundle import puts its own reference first; the gold's reference source names the type."""
    cls = {
        "identifier": "api_callback",
        "external_references": [
            {"source": "dr_spec", "identifier": "api_callback"},
            {"source": "documentation_robotics", "identifier": "api.callback"},
        ],
    }

    assert class_reference(cls, "documentation_robotics") == "api.callback"
    assert class_reference(
        {**cls, "external_references": cls["external_references"][:1]}, "documentation_robotics"
    ) == ("api_callback")


# ---------------------------------------------------------------- review follow-ups


def revert(proposal):
    """A revert's end state: what was undecided is rejected, and no decision is recorded."""
    for operation in proposal["operations"]:
        if operation["status"] in ("pending", "failed"):
            operation["status"] = "rejected"
            operation["reason"] = "proposal reverted"


class TestOnlyAPersonsDecisionIsAVerdict:
    def test_a_reverted_check_writes_nothing(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        revert(proposal)

        assert rewrite(gold, proposal, [], CLASS_REF) == gold

    def test_a_rejection_by_a_policy_or_a_bundle_is_not_a_verdict(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = [
            {**decide(proposal, 1, "rejected"), "decided_by": "policy"},
            {**decide(proposal, 2, "rejected"), "decided_by": "bundle"},
            {**decide(proposal, 3, "applied"), "decided_by": "unknown"},
        ]

        assert rewrite(gold, proposal, decisions, CLASS_REF) == gold

    def test_write_gold_refuses_a_reverted_proposal(self):
        proposal = {**proposal_of(gold_file(), "edit_check"), "status": "reverted"}
        proposal["client_metadata"]["origin"] = {"implementation_id": "gold_check"}

        assert "was reverted" in gold_check_problem(proposal, "edit_check", "tax-1")


class TestWhatWriteGoldRefuses:
    def proposal(self, **changes):
        proposal = {**proposal_of(gold_file(), "edit_check"), "status": "open", **changes}
        proposal["client_metadata"]["origin"] = {"implementation_id": "gold_check"}
        return proposal

    def test_a_gold_check_of_the_document_in_the_taxonomy_is_fine(self):
        assert gold_check_problem(self.proposal(), "edit_check", "tax-1") is None

    def test_another_taxonomy(self):
        problem = gold_check_problem(self.proposal(), "edit_check", "tax-2")
        assert "another taxonomy" in problem

    def test_another_document(self):
        problem = gold_check_problem(self.proposal(), "gitlab_architecture", "tax-1")
        assert "not gitlab_architecture" in problem

    def test_not_a_gold_check(self):
        proposal = self.proposal()
        proposal["client_metadata"]["origin"] = {"implementation_id": "single_call"}
        assert "not a gold check" in gold_check_problem(proposal, "edit_check", "tax-1")


class TestClassEditData:
    def test_values_the_new_class_does_not_define_are_dropped_and_noted(self):
        gold = gold_file()
        gold["individuals"][0]["data"] = {"status": "delivered", "owner": "Editing"}
        proposal = proposal_of(gold)
        edit = {"title": "Edit Check", "class_ids": ["id:product.feature"]}
        decision = decide(
            proposal, 1, "applied", decision="applied_with_edits", applied_fields=edit
        )
        attributes = {"product.feature": {"status"}, "product.softwarecapability": {"status"}}

        result = rewrite_gold(gold, proposal, [decision], CLASS_REF, attributes)

        item = by_key(result.gold)["edit-check"]
        assert item["data"] == {"status": "delivered"}
        assert result.notes == [
            "seq 1 'Edit Check': dropped data owner='Editing'; product.feature has no attribute"
            " owner"
        ]

    def test_no_value_left_drops_data(self):
        gold = gold_file()
        gold["individuals"][0]["data"] = {"status": "delivered"}
        proposal = proposal_of(gold)
        edit = {"title": "Edit Check", "class_ids": ["id:product.feature"]}
        decision = decide(
            proposal, 1, "applied", decision="applied_with_edits", applied_fields=edit
        )

        result = rewrite_gold(gold, proposal, [decision], CLASS_REF, {"product.feature": set()})

        assert "data" not in by_key(result.gold)["edit-check"]

    def test_a_second_class_is_noted_and_not_written(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        edit = {"title": "Editors", "class_ids": ["id:business.businessrole", "id:product.persona"]}
        decision = decide(
            proposal, 3, "applied", decision="applied_with_edits", applied_fields=edit
        )

        result = rewrite_gold(gold, proposal, [decision], CLASS_REF)

        assert by_key(result.gold)["editors"]["class"] == "business.businessrole"
        assert "only the first, business.businessrole, is written" in result.notes[0]

    def test_a_problem_names_the_operation_behind_it(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        edit = {"title": "Reference Check", "class_ids": ["id:product.persona"]}
        decision = decide(
            proposal, 2, "applied", decision="applied_with_edits", applied_fields=edit
        )
        result = rewrite_gold(gold, proposal, [decision], CLASS_REF)
        problems = [
            "reference-check realizes edit-check: not a relationship type of the schema",
            "duplicate title 'x'",
        ]

        named = _with_origins(problems, result.origins)

        assert named == [
            "reference-check realizes edit-check: not a relationship type of the schema"
            " (from seq 2 'Reference Check')",
            "duplicate title 'x'",
        ]
        assert result.origins["reference-check"] == "seq 2 'Reference Check'"


class TestSecondRun:
    def added_proposal(self, gold):
        proposal = proposal_of(gold)
        proposal["operations"].append(
            {
                "id": "op-added",
                "seq": 99,
                "op": "create",
                "kind": "individual",
                "status": "applied",
                "added_by_reviewer": True,
                "fields": {
                    "title": "Visual Editor",
                    "class_ids": ["id:application.applicationcomponent"],
                },
                "evidence": [{"start": 50, "end": 63, "quote": "visual editor"}],
            }
        )
        return proposal

    def test_writing_the_same_review_again_changes_nothing(self):
        gold = gold_file()
        proposal = self.added_proposal(gold)
        edit = {"title": "Edit check", "class_ids": ["id:product.feature"]}
        decisions = [
            decide(proposal, 1, "applied", decision="applied_with_edits", applied_fields=edit),
            decide(proposal, 3, "rejected", reason="Not an element"),
            decide(proposal, 99, "applied"),
        ]
        realizes = next(o["seq"] for o in proposal["operations"] if o["kind"] == "relationship")
        decisions.append(decide(proposal, realizes, "applied", annotations={"tier": "supporting"}))

        once = rewrite(gold, proposal, decisions, CLASS_REF)
        twice = rewrite(once, proposal, decisions, CLASS_REF)

        assert twice == once
        assert gold_text(twice) == gold_text(once)
        assert [i["key"] for i in once["individuals"]].count("visual-editor") == 1
        assert [e["label"] for e in once["excluded"]].count("Editors") == 1

    def test_an_excluded_label_is_not_added_twice(self):
        gold = gold_file()
        gold["excluded"].append({"label": "Editors", "reason": "Already out."})
        proposal = proposal_of(gold)

        result = rewrite(gold, proposal, [decide(proposal, 3, "rejected")], CLASS_REF)

        assert [e["label"] for e in result["excluded"]].count("Editors") == 1

    def test_a_file_this_proposal_wrote_is_recognised(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        written = rewrite(gold, proposal, [decide(proposal, 1, "applied")], CLASS_REF)

        assert written_by(written, "proposal-1")
        assert not written_by(gold, "proposal-1")
        assert not written_by(written, "another-proposal")


def test_an_applied_relationship_takes_its_tier_annotation():
    gold = gold_file()
    proposal = proposal_of(gold)
    uses = [o["seq"] for o in proposal["operations"] if o["kind"] == "relationship"][1]

    result = rewrite(
        gold, proposal, [decide(proposal, uses, "applied", annotations={"tier": "core"})], CLASS_REF
    )

    assert result["relationships"][1]["tier"] == "core"
    assert result["relationships"][1]["checked"] == CHECKED


class TestAcceptedAsAnotherGoldIndividual:
    """#2135: a gold element accepted as another gold individual merges into it."""

    def _decide_all(self, proposal, matched_seq=None, as_entity=None):
        decisions = []
        for operation in proposal["operations"]:
            if operation["kind"] != "individual":
                continue
            decisions.append(decide(proposal, operation["seq"], "applied"))
            if operation["seq"] == matched_seq:
                operation.update(result_entity_id=as_entity, matched=True)
            else:
                operation["result_entity_id"] = f"ent:{operation['ref']}"
        return decisions

    def _seq(self, proposal, ref):
        return next(o["seq"] for o in proposal["operations"] if o.get("ref") == ref)

    def test_its_names_become_aliases_and_its_relationships_move(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        # Reference Check was accepted as Editors, an element decided after it
        decisions = self._decide_all(
            proposal, self._seq(proposal, "reference-check"), "ent:editors"
        )
        for operation in proposal["operations"]:
            if operation["kind"] == "relationship":
                decisions.append(decide(proposal, operation["seq"], "applied"))

        result = rewrite_gold(gold, proposal, decisions, CLASS_REF)

        individuals = by_key(result.gold)
        assert "reference-check" not in individuals
        assert individuals["editors"]["aliases"] == ["Reference Check"]
        triples = [(r["source"], r["predicate"], r["target"]) for r in result.gold["relationships"]]
        assert triples == [("editors", "realizes", "edit-check"), ("editors", "uses", "edit-check")]
        assert all(r["checked"] == CHECKED for r in result.gold["relationships"])

    def test_a_relationship_whose_ends_merge_into_one_is_dropped_and_noted(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = self._decide_all(
            proposal, self._seq(proposal, "reference-check"), "ent:edit-check"
        )

        result = rewrite_gold(gold, proposal, decisions, CLASS_REF)

        assert by_key(result.gold)["edit-check"]["aliases"] == ["Edit check", "Reference Check"]
        assert [r["source"] for r in result.gold["relationships"]] == ["editors"]
        assert any("merged into one individual" in note for note in result.notes)

    def test_accepted_as_an_individual_found_by_its_gold_name(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = self._decide_all(proposal, self._seq(proposal, "editors"), "ent-landed")

        result = rewrite_gold(
            gold, proposal, decisions, CLASS_REF, gold_keys={"ent-landed": "reference-check"}
        )

        assert "editors" not in by_key(result.gold)
        assert by_key(result.gold)["reference-check"]["aliases"] == ["Editors"]

    @pytest.mark.parametrize("swap", [False, True])
    def test_a_chain_of_merges_ends_in_one_individual_in_any_order(self, swap):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = self._decide_all(proposal)
        ops = {o.get("ref"): o for o in proposal["operations"]}
        ops["reference-check"].update(result_entity_id="ent:editors", matched=True)
        ops["editors"].update(result_entity_id="ent:edit-check", matched=True)
        if swap:
            ops["reference-check"]["seq"], ops["editors"]["seq"] = (
                ops["editors"]["seq"],
                ops["reference-check"]["seq"],
            )

        # ent:editors is a dataset individual under Editors' gold name
        result = rewrite_gold(
            gold, proposal, decisions, CLASS_REF, gold_keys={"ent:editors": "editors"}
        )

        individuals = by_key(result.gold)
        assert set(individuals) == {"edit-check"}
        assert set(individuals["edit-check"]["aliases"]) >= {"Editors", "Reference Check"}

    def test_accepted_as_an_individual_that_is_no_gold_individual_keeps_its_verdict(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = self._decide_all(proposal, self._seq(proposal, "editors"), "ent-unknown")

        result = rewrite_gold(gold, proposal, decisions, CLASS_REF)

        assert by_key(result.gold)["editors"]["checked"] == CHECKED


class TestEditedRelationships:
    """A relationship accepted with another type or end replaces the gold one."""

    def _applied_ends(self, proposal):
        """Accept every individual, each creating an entity named after its key."""
        decisions = []
        for operation in proposal["operations"]:
            if operation["kind"] == "individual":
                decisions.append(decide(proposal, operation["seq"], "applied"))
                operation["result_entity_id"] = f"ent:{operation['ref']}"
        return decisions

    def test_another_predicate_and_end_replace_the_relationship(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = self._applied_ends(proposal)
        uses = [o["seq"] for o in proposal["operations"] if o["kind"] == "relationship"][1]
        operation = next(o for o in proposal["operations"] if o["seq"] == uses)
        # applied_fields are the proposed fields with the edit over them: the source stays a $ref.
        edit = {
            **operation["fields"],
            "property_definition_id": "prop-serves",
            "target_id": "ent:reference-check",
        }
        decisions.append(
            decide(proposal, uses, "applied", "applied_with_edits", applied_fields=edit)
        )

        result = rewrite(
            gold, proposal, decisions, CLASS_REF, property_predicate={"prop-serves": "serves"}
        )

        triples = [(r["source"], r["predicate"], r["target"]) for r in result["relationships"]]
        assert ("editors", "uses", "edit-check") not in triples
        assert ("editors", "serves", "reference-check") in triples
        replaced = next(r for r in result["relationships"] if r["predicate"] == "serves")
        assert replaced["checked"] == CHECKED
        assert replaced["evidence"] == gold["relationships"][1]["evidence"]

    def test_an_end_outside_the_gold_check_is_left_as_it_is_and_noted(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decisions = self._applied_ends(proposal)
        uses = [o["seq"] for o in proposal["operations"] if o["kind"] == "relationship"][1]
        decisions.append(
            decide(
                proposal,
                uses,
                "applied",
                "applied_with_edits",
                applied_fields={"target_id": "elsewhere"},
            )
        )

        result = rewrite_gold(
            gold, proposal, decisions, CLASS_REF, property_predicate={"prop-serves": "serves"}
        )

        assert result.gold["relationships"][1] == gold["relationships"][1]
        assert any("left as it is" in note for note in result.notes)


class _FakeApi:
    """Just enough of the API for check: the new proposal comes back as `status` says."""

    def __init__(self, status):
        self.status = status
        self.posted = []
        self.bodies = []

    def get(self, path, **query):
        if path == "/api/datasets":
            return []
        if path.endswith("/text"):
            return {"text": (BENCHMARK_DIR / "edit_check" / "source.md").read_text("utf-8")}
        raise AssertionError(path)

    def post(self, path, body, **query):
        self.posted.append((path, query))
        self.bodies.append((path, body))
        if path == "/api/datasets":
            return {"id": "dataset-1", **body}
        operations = [
            {**o, "id": f"op-{o['seq']}", "status": "pending"} for o in body["operations"]
        ]
        operations[0]["status"] = self.status
        return {"id": "proposal-1", "operations": operations}

    def upload(self, path, fields, file_name, data):
        return {"id": "source-1", "status": "ready"}


class _FakeSchema:
    taxonomy_id = "tax-1"
    class_id = _ClassIds()
    property_id = _AnyProperty()

    def __init__(self):
        gold = json.loads((BENCHMARK_DIR / "edit_check" / "gold.json").read_text("utf-8"))
        self.class_id = {i["class"]: class_id(i["class"]) for i in gold["individuals"]}


class TestCheckDocument:
    def test_all_pending_is_ready_to_review(self):
        api = _FakeApi("pending")

        proposal = check_document(api, _FakeSchema(), "edit_check")

        assert proposal["id"] == "proposal-1"
        assert [q for p, q in api.posted if p == "/api/proposals"] == [{"dry_run": "true"}, {}]
        # #1628: no approval policy may apply a gold check
        assert all(b["review_only"] is True for p, b in api.bodies if p == "/api/proposals")

    def test_an_operation_the_approval_policy_applied_stops_it(self):
        with pytest.raises(SystemExit, match="approval policy") as raised:
            check_document(_FakeApi("applied"), _FakeSchema(), "edit_check")

        message = str(raised.value)
        assert "seq 1 applied" in message and "Revert proposal proposal-1" in message


class TestSchemaChange:
    """#2131: a review that found the schema needs to change is kept with the gold."""

    LINK = {
        "claim_id": "claim-1",
        "claim_key": "decision:d-1#schema",
        "text": "Editors are a role, not an actor",
        "intended_class": "business.businessrole",
    }
    WRITTEN = {
        "text": "Editors are a role, not an actor",
        "claim_key": "decision:d-1#schema",
        "intended_class": "business.businessrole",
    }

    def test_an_applied_individual_keeps_it(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decision = decide(proposal, 3, "applied", annotations={"schema_change": self.LINK})

        item = by_key(rewrite(gold, proposal, [decision], CLASS_REF))["editors"]

        assert item["schema_change"] == self.WRITTEN
        assert item["class"] == "business.businessactor"

    def test_a_rejected_individual_is_excluded_with_it(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        decision = decide(
            proposal, 3, "rejected", reason="No fit", annotations={"schema_change": self.LINK}
        )

        rewritten = rewrite(gold, proposal, [decision], CLASS_REF)

        assert rewritten["excluded"][-1] == {
            "label": "Editors",
            "reason": "No fit",
            "schema_change": self.WRITTEN,
        }

    def test_an_applied_relationship_keeps_it(self):
        gold = gold_file()
        proposal = proposal_of(gold)
        uses = [o["seq"] for o in proposal["operations"] if o["kind"] == "relationship"][1]
        decision = decide(proposal, uses, "applied", annotations={"schema_change": self.LINK})

        result = rewrite(gold, proposal, [decision], CLASS_REF)

        assert result["relationships"][1]["schema_change"] == self.WRITTEN

    def test_a_review_without_one_leaves_an_earlier_one(self):
        gold = gold_file()
        gold["individuals"][2]["schema_change"] = self.WRITTEN
        proposal = proposal_of(gold)

        item = by_key(rewrite(gold, proposal, [decide(proposal, 3, "applied")], CLASS_REF))[
            "editors"
        ]

        assert item["schema_change"] == self.WRITTEN


def test_a_schema_change_is_validated_and_counted_apart(tmp_path):
    """#2131: validate checks a schema_change's shape; the score counts those items apart."""
    document = "edit_check"
    shutil.copy(BENCHMARK_DIR / SCHEMA_BUNDLE, tmp_path / SCHEMA_BUNDLE)
    folder = tmp_path / document
    folder.mkdir()
    shutil.copy(BENCHMARK_DIR / document / "source.md", folder / "source.md")
    gold = json.loads((BENCHMARK_DIR / document / "gold.json").read_text(encoding="utf-8"))
    first, second = gold["individuals"][:2]
    first["schema_change"] = {"text": "Needs a new class", "intended_class": "product.x"}
    second["schema_change"] = {"intended_class": "product.y"}
    (folder / "gold.json").write_text(gold_text(gold), encoding="utf-8")

    assert validate_gold(document, tmp_path) == [f"{second['key']}: schema_change needs text"]

    del second["schema_change"]
    (folder / "gold.json").write_text(gold_text(gold), encoding="utf-8")
    loaded = load_gold(document, tmp_path)
    found = Predicted(first["title"], ("nothing.at-all",))

    counts = score(loaded, [found]).counts

    assert (counts["schema_dependent"], counts["schema_dependent_found"]) == (1, 1)
    assert counts["schema_dependent_typed"] == 0
