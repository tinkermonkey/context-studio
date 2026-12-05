"""Value objects of the litmus context."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class LitmusState(str, Enum):
    """
    Where a litmus test stands. A new test is a draft; it becomes kept only by
    being measured reliable against its examples (#1994), never by a proposal.
    A retired test stays in the library but is no longer asked.
    """

    DRAFT = "draft"
    KEPT = "kept"
    RETIRED = "retired"


class AttachedKind(str, Enum):
    """The kinds of node a litmus test can sit on."""

    CLASS = "class"
    PREDICATE = "predicate"
    INDIVIDUAL = "individual"
    RELATIONSHIP = "relationship"


class Polarity(str, Enum):
    """What a yes to the test does for the node it is attached to."""

    # A yes pulls toward this node
    TOWARD = "toward"
    # A yes pushes away from this node
    AWAY = "away"


class ExampleOrigin(str, Enum):
    """Where a litmus test's example came from."""

    # A gold decision (a reviewed extraction)
    GOLD = "gold"
    # A reviewer's why, captured in review
    REVIEWER = "reviewer"
    # Drafted (by an LLM or a person) and not yet checked against gold
    DRAFT = "draft"


@dataclass(frozen=True)
class KeepRule:
    """
    When a measured test is kept: agreement of at least min_agreement on at
    least min_examples examples (from config.json's litmus section).
    """

    min_agreement: float = 0.85
    min_examples: int = 10

    def state_for(self, agreement: float, examples: int, current: LitmusState) -> LitmusState:
        """The state a test measured at `agreement` on `examples` examples takes."""
        if current is LitmusState.RETIRED:
            return LitmusState.RETIRED
        if examples >= self.min_examples and agreement >= self.min_agreement:
            return LitmusState.KEPT
        return LitmusState.DRAFT
