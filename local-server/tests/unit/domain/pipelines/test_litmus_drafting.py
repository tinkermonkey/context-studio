"""
Unit tests (#1996): confusable pairs from gold and embeddings, the drafting
prompt, and reading a draft.
"""

from datetime import datetime, timezone
from typing import Any

import pytest

from domain.extraction.exceptions import IncompleteLLMResponseError
from domain.extraction.llm_calls import TokenTally
from domain.litmus.drafting import free_identifier, pair_identifier, passage
from domain.litmus.entities import MAX_SNIPPET_CHARS
from domain.ontology.entities import Class
from domain.pipelines.litmus_drafting.drafting import draft_test, parse_draft, user_prompt
from domain.pipelines.litmus_drafting.pairs import (
    GoldPassage,
    PairSource,
    confusable_pairs,
    gold_index,
)
from domain.versioning.gold import DecisionKind, ProposalDecision
from domain.versioning.proposals import OperationKind, OperationType
from tests.fakes.fake_llm_provider import FakeLLMProvider

NOW = datetime(2026, 12, 4, tzinfo=timezone.utc)
_seq = iter(range(1, 10_000))


def _cls(id: str, title: str, embedding=None, scheme="s1", parent=None, **kwargs) -> Class:
    return Class(
        id=id,
        concept_scheme_id=scheme,
        taxonomy_id="t",
        title=title,
        parent_class_id=parent,
        embedding=embedding,
        **kwargs,
    )


def _decision(
    proposed: str,
    applied: str | None = None,
    quote: str | None = "a passage",
    decision: DecisionKind = DecisionKind.APPLIED,
    decided_by: str = "user",
    title: str = "Thing",
    comparison: dict[str, Any] | None = None,
    result_entity_id: str | None = None,
) -> ProposalDecision:
    seq = next(_seq)
    fields: dict[str, Any] = {"title": title, "class_ids": [proposed]}
    applied_fields = None
    if decision is not DecisionKind.REJECTED:
        applied_fields = {**fields, "class_ids": [applied or proposed]}
    return ProposalDecision(
        operation_id=f"op{seq}",
        proposal_id="p1",
        taxonomy_id="t",
        seq=seq,
        kind=OperationKind.INDIVIDUAL,
        op=OperationType.CREATE,
        decision=decision,
        decided_at=NOW,
        decided_by=decided_by,
        proposed={
            "fields": fields,
            "evidence": [{"quote": quote}] if quote else [],
        },
        applied_fields=applied_fields,
        comparison=comparison,
        result_entity_id=result_entity_id,
    )


# ------------------------------------------------------------------- gold


class TestGoldIndex:
    def test_kept_individuals_are_gold_for_their_class(self):
        gold = gold_index([_decision("risk", quote="Outage of the DC")])
        assert gold.passages("risk") == [
            GoldPassage(class_id="risk", title="Thing", snippet="Outage of the DC")
        ]
        assert not gold.confusions

    def test_a_retype_is_gold_for_the_applied_class_and_a_confusion(self):
        gold = gold_index(
            [
                _decision(
                    "risk", "assessment", quote="one", decision=DecisionKind.APPLIED_WITH_EDITS
                ),
                _decision(
                    "assessment", "risk", quote="two", decision=DecisionKind.APPLIED_WITH_EDITS
                ),
            ]
        )
        assert [p.retyped_from for p in gold.passages("assessment")] == ["risk"]
        assert gold.confusions == {("assessment", "risk"): 2}

    def test_retyped_passages_come_first(self):
        gold = gold_index(
            [
                _decision("risk", quote="kept"),
                _decision("goal", "risk", quote="moved", decision=DecisionKind.APPLIED_WITH_EDITS),
            ]
        )
        assert [p.snippet for p in gold.passages("risk")] == ["moved", "kept"]

    def test_rejected_unquoted_machine_decided_and_duplicate_passages_are_left_out(self):
        gold = gold_index(
            [
                _decision("risk", decision=DecisionKind.REJECTED),
                _decision("risk", quote=None),
                _decision("risk", decided_by="policy"),
                _decision("risk", quote="same"),
                _decision("risk", quote="same"),
            ]
        )
        assert [p.snippet for p in gold.passages("risk")] == ["same"]

    def test_a_duplicate_copy_closed_on_compare_is_gold_for_the_class_it_landed_as(self):
        landed = _decision("b", quote="the DC", result_entity_id="i1")
        duplicate = _decision(
            "a",
            quote="the DC",
            decision=DecisionKind.REJECTED,
            comparison={"verdict": "class_changed"},
            result_entity_id="i1",
        )

        gold = gold_index([landed, duplicate], landed_class={"i1": "b"}.get)

        assert "a" not in gold.by_class
        [only] = gold.passages("b")
        assert only.retyped_from == "a"
        assert gold.confusions == {("a", "b"): 1}

    def test_a_retype_whose_landed_class_is_unknown_is_left_out(self):
        duplicate = _decision(
            "a",
            decision=DecisionKind.REJECTED,
            comparison={"verdict": "class_changed"},
            result_entity_id="gone",
        )
        gold = gold_index([duplicate])
        assert not gold.by_class and not gold.confusions

    def test_copies_of_one_individual_are_gold_once_whatever_they_quote(self):
        gold = gold_index(
            [
                _decision("a", quote="one wording", result_entity_id="i1"),
                _decision("a", quote="another wording", result_entity_id="i1"),
            ]
        )
        assert [p.snippet for p in gold.passages("a")] == ["one wording"]

    def test_one_passage_is_gold_once_for_a_class_however_many_individuals_quote_it(self):
        gold = gold_index(
            [
                _decision("a", quote="same", result_entity_id="i1"),
                _decision("a", quote="same", result_entity_id="i2"),
            ]
        )
        assert len(gold.passages("a")) == 1

    def test_a_class_still_to_be_created_is_left_out(self):
        assert not gold_index([_decision("$new_class")]).by_class


def test_a_passage_is_cut_to_the_longest_snippet():
    text = passage(["x" * MAX_SNIPPET_CHARS, "y"])
    assert len(text) == MAX_SNIPPET_CHARS
    assert text.endswith("…")


# ------------------------------------------------------------------ pairs


class TestConfusablePairs:
    def test_gold_confusions_first_most_first_then_close_siblings_closest_first(self):
        a = _cls("a", "A", [1.0, 0.0])
        b = _cls("b", "B", [0.99, 0.14])
        c = _cls("c", "C", [0.9, 0.44])
        d = _cls("d", "D", [0.0, 1.0])
        gold = gold_index(
            [
                _decision("a", "d", quote="1", decision=DecisionKind.APPLIED_WITH_EDITS),
                _decision("b", "c", quote="2", decision=DecisionKind.APPLIED_WITH_EDITS),
                _decision("c", "b", quote="3", decision=DecisionKind.APPLIED_WITH_EDITS),
            ]
        )

        pairs = confusable_pairs([a, b, c, d], gold, min_similarity=0.85)

        assert [(p.key, p.source) for p in pairs] == [
            (("b", "c"), PairSource.GOLD_CONFUSION),
            (("a", "d"), PairSource.GOLD_CONFUSION),
            (("a", "b"), PairSource.CLOSE_SIBLINGS),
            (("a", "c"), PairSource.CLOSE_SIBLINGS),
        ]
        assert pairs[0].confusions == 2
        assert pairs[2].similarity is not None and pairs[2].similarity > pairs[3].similarity

    def test_only_siblings_are_compared(self):
        same = [1.0, 0.0]
        classes = [
            _cls("a", "A", same),
            _cls("b", "B", same, scheme="s2"),
            _cls("c", "C", same, parent="a"),
        ]
        assert confusable_pairs(classes, gold_index([]), 0.5) == []

    def test_derived_classes_and_classes_without_embeddings_are_left_out(self):
        same = [1.0, 0.0]
        classes = [
            _cls("a", "A", same),
            _cls("b", "B", same, derived=True),
            _cls("c", "C", None),
        ]
        gold = gold_index(
            [_decision("a", "b", quote="1", decision=DecisionKind.APPLIED_WITH_EDITS)]
        )
        assert confusable_pairs(classes, gold, 0.5) == []


# ---------------------------------------------------------------- drafting

A = _cls(
    "a",
    "Risk",
    description="Something that could go wrong.",
    distinguish_from=[{"class_id": "b", "when": "it rates a situation"}],
    evidence_signals=["names a harm"],
)
B = _cls("b", "Assessment", description="A judgement of a situation.")


def test_the_prompt_gives_both_classes_their_notes_and_the_shown_passages():
    prompt = user_prompt(A, B, [GoldPassage("a", "DC outage", "The DC may fail")], [])
    assert "## Class A: Risk" in prompt and "## Class B: Assessment" in prompt
    assert "Use Assessment instead when it rates a situation" in prompt
    assert "- names a harm" in prompt
    assert '- DC outage: "The DC may fail"' in prompt


class TestParseDraft:
    def test_a_yes_for_b_means_b(self):
        draft = parse_draft(
            '{"question": " Does it judge a situation? ", "yes_means": "B", "reason": "Judging."}',
            A,
            B,
        )
        assert draft.question == "Does it judge a situation?"
        assert (draft.yes_means, draft.no_means) == (B, A)

    @pytest.mark.parametrize(
        "content",
        [
            "not json",
            "[1]",
            '{"question": "No question mark", "yes_means": "A", "reason": "r"}',
            '{"question": "' + "x" * 600 + '?", "yes_means": "A", "reason": "r"}',
            '{"question": "Q?", "yes_means": "C", "reason": "r"}',
            '{"question": "Q?", "yes_means": "A", "reason": " "}',
        ],
    )
    def test_anything_else_is_asked_for_again(self, content):
        with pytest.raises(IncompleteLLMResponseError):
            parse_draft(content, A, B)


def test_draft_test_asks_for_json_and_counts_tokens():
    llm = FakeLLMProvider('{"question": "Q?", "yes_means": "A", "reason": "r"}')
    spent = TokenTally()

    draft = draft_test(llm, A, B, [], [], model="m", temperature=0.0, max_tokens=500, spent=spent)

    assert draft.yes_means is A
    assert llm.last_call_args is not None
    assert llm.last_call_args["response_format"] == "json"
    assert spent.usage()["tokens_in"] == 10


# ------------------------------------------------------------- identifiers


def test_identifiers_name_the_pair_and_take_a_free_suffix():
    base = pair_identifier(A, B)
    assert base == "risk_not_assessment"
    assert free_identifier(base, {base, f"{base}_2"}) == f"{base}_3"
