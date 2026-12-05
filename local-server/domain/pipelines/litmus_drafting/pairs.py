"""
Confusable pairs and their gold passages (#1996).

Gold is people's decisions on extracted individuals (domain.versioning.gold):
each one a person kept, retyped or added carries its class and the passages it
was found in. Two classes are confusable when

- gold says they were mixed up: a person applied an individual proposed as one
  with the other (ranked by how often), or
- they are siblings (the same concept scheme and parent class) whose
  embeddings are close (ranked by cosine similarity).

Nothing here calls a model or stores anything.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field, replace
from enum import Enum
from itertools import combinations
from typing import Callable, Iterable, Sequence

from domain.litmus.drafting import evidence_quotes, passage
from domain.ontology.entities import Class
from domain.pipelines.review_value import ElementVerdict, element_verdict
from domain.versioning.gold import DECIDED_BY_USER, ProposalDecision

# The verdicts whose individual is gold for its class
_GOLD_VERDICTS = frozenset(
    {ElementVerdict.KEPT, ElementVerdict.CLASS_CHANGED, ElementVerdict.ADDED}
)


class PairSource(str, Enum):
    """Why two classes are thought confusable."""

    # A person retyped an individual from one to the other
    GOLD_CONFUSION = "gold_confusion"
    # Siblings whose embeddings are close
    CLOSE_SIBLINGS = "close_siblings"


@dataclass(frozen=True)
class GoldPassage:
    """
    One individual of gold: the class a person gave it and its passage.

    Attributes:
        class_id: The class it was applied with
        title: The individual's title
        snippet: Its evidence quotes, joined
        retyped_from: The class it was proposed as, when a person changed it
    """

    class_id: str
    title: str
    snippet: str
    retyped_from: str | None = None


@dataclass(frozen=True)
class ConfusablePair:
    """
    Two classes of one taxonomy, a before b by id.

    Attributes:
        confusions: Individuals a person retyped from one to the other (either way)
        similarity: Cosine similarity of their embeddings (siblings only)
    """

    a: Class
    b: Class
    source: PairSource
    confusions: int = 0
    similarity: float | None = None

    @property
    def key(self) -> tuple[str, str]:
        return (self.a.id, self.b.id)


@dataclass
class GoldIndex:
    """A taxonomy's gold passages by class, and the confusions they record."""

    by_class: dict[str, list[GoldPassage]] = field(default_factory=dict)
    confusions: Counter[tuple[str, str]] = field(default_factory=Counter)

    def passages(self, class_id: str) -> list[GoldPassage]:
        """The class's passages, those retyped into it first."""
        found = self.by_class.get(class_id, [])
        return sorted(found, key=lambda p: p.retyped_from is None)


def gold_index(
    decisions: Iterable[ProposalDecision],
    landed_class: Callable[[str], str | None] = lambda _individual_id: None,
) -> GoldIndex:
    """
    The gold passages of decisions on individual creates: each individual a
    person kept, retyped or added, with evidence quotes, under the first class
    it landed with; and each retype as a confusion of its two classes.

    The class it landed with is the one it was applied with, else (a copy
    closed as a duplicate of another pipeline's on the Compare page, or one
    matched to an existing individual) the first class of the individual it
    landed as (landed_class), else, when a person kept it as proposed, the one
    proposed. A retype whose landed class is unknown is left out, never filed
    under the class the person changed. So is a class an earlier operation of
    its proposal was to create ($ref). An individual, and a passage, is gold
    once per class, however many copies of it were decided (the first; a
    retyped copy marks it retyped).
    """
    index = GoldIndex()
    found: dict[tuple[str, str], int] = {}
    for decision in decisions:
        if decision.decided_by != DECIDED_BY_USER:
            continue
        verdict = element_verdict(decision)
        if verdict not in _GOLD_VERDICTS:
            continue
        fields = decision.proposed.get("fields") or {}
        proposed = _first_class(fields.get("class_ids"))
        applied = _first_class((decision.applied_fields or {}).get("class_ids"))
        if applied is None and decision.result_entity_id:
            applied = landed_class(decision.result_entity_id)
        if applied is None and verdict is not ElementVerdict.CLASS_CHANGED:
            applied = proposed
        quotes = evidence_quotes(decision.proposed.get("evidence"))
        if applied is None or not quotes:
            continue
        snippet = passage(quotes)
        retyped = (
            proposed
            if verdict is ElementVerdict.CLASS_CHANGED and proposed and proposed != applied
            else None
        )
        title = fields.get("title") if isinstance(fields.get("title"), str) else None
        gold = GoldPassage(
            class_id=applied,
            title=title or "the element",
            snippet=snippet,
            retyped_from=retyped,
        )
        passages = index.by_class.setdefault(applied, [])
        keys = [(applied, snippet)]
        if decision.result_entity_id:
            keys.append((applied, decision.result_entity_id))
        known = next((found[k] for k in keys if k in found), None)
        if known is not None:
            # Another copy of an individual, or the same passage, this class already has
            at = known
            if retyped is not None and passages[at].retyped_from is None:
                passages[at] = replace(passages[at], retyped_from=retyped)
                index.confusions[_ordered(retyped, applied)] += 1
            continue
        for k in keys:
            found[k] = len(passages)
        passages.append(gold)
        if retyped is not None:
            index.confusions[_ordered(retyped, applied)] += 1
    return index


def confusable_pairs(
    classes: Sequence[Class], gold: GoldIndex, min_similarity: float
) -> list[ConfusablePair]:
    """
    Every confusable pair of the classes: gold confusions (most first), then
    close siblings not already among them (closest first). Derived classes,
    which extraction never targets, are left out.
    """
    by_id = {c.id: c for c in classes if not c.derived}
    pairs: list[ConfusablePair] = []
    seen: set[tuple[str, str]] = set()
    for (a_id, b_id), count in sorted(gold.confusions.items(), key=lambda kv: (-kv[1], kv[0])):
        if a_id in by_id and b_id in by_id:
            pairs.append(ConfusablePair(by_id[a_id], by_id[b_id], PairSource.GOLD_CONFUSION, count))
            seen.add((a_id, b_id))
    siblings: dict[tuple[str, str | None], list[Class]] = {}
    for cls in by_id.values():
        if cls.embedding:
            siblings.setdefault((cls.concept_scheme_id, cls.parent_class_id), []).append(cls)
    close: list[ConfusablePair] = []
    for group in siblings.values():
        for one, other in combinations(sorted(group, key=lambda c: c.id), 2):
            similarity = _cosine(one.embedding or [], other.embedding or [])
            if similarity >= min_similarity and (one.id, other.id) not in seen:
                close.append(
                    ConfusablePair(
                        one, other, PairSource.CLOSE_SIBLINGS, similarity=round(similarity, 4)
                    )
                )
    close.sort(key=lambda p: (-(p.similarity or 0.0), p.key))
    return pairs + close


def _first_class(class_ids: object) -> str | None:
    if isinstance(class_ids, list) and class_ids:
        first = class_ids[0]
        if isinstance(first, str) and first and not first.startswith("$"):
            return first
    return None


def _ordered(one: str, other: str) -> tuple[str, str]:
    return (one, other) if one < other else (other, one)


def _cosine(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b) or not a:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0
