"""
Entities of the litmus context: a LitmusTest, where it is attached, and its examples.

A test belongs to one taxonomy and is named by an identifier unique there. Its
attachments and examples belong to it and go with it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from domain.litmus.value_objects import AttachedKind, ExampleOrigin, LitmusState, Polarity
from domain.ontology.snapshots import register_snapshot_type
from domain.ontology.value_objects import validate_identifier

# The longest question, snippet and reason kept (a test is one question, an
# example a short passage)
MAX_QUESTION_CHARS = 500
MAX_SNIPPET_CHARS = 4000
MAX_REASON_CHARS = 1000


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _text(value: str | None, name: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"A litmus {name} must not be empty")
    value = value.strip()
    if len(value) > limit:
        raise ValueError(f"A litmus {name} is at most {limit} characters")
    return value


@dataclass
class LitmusTest:
    """
    A polarizing yes/no question that separates near-neighbours.

    Attributes:
        id: Unique id
        taxonomy_id: The taxonomy whose library it is in
        identifier: Its name in the taxonomy (e.g. "part-of-the-modeled-application")
        question: The yes/no question a decision model answers against a passage
        state: draft, kept or retired
        measured_agreement: How often the decision model gave each example's
            expected answer, 0 to 1, when last measured (None: never measured)
        measured_examples: How many examples that was measured on
        created_at: When it was created
        last_modified: When it last changed
    """

    id: str
    taxonomy_id: str
    identifier: str
    question: str
    state: LitmusState = LitmusState.DRAFT
    measured_agreement: float | None = None
    measured_examples: int | None = None
    created_at: datetime = field(default_factory=_now)
    last_modified: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.identifier = validate_identifier(self.identifier)
        self.question = _text(self.question, "question", MAX_QUESTION_CHARS)
        self.state = LitmusState(self.state)
        if self.measured_agreement is not None and not 0 <= self.measured_agreement <= 1:
            raise ValueError("A litmus test's measured agreement is from 0 to 1")
        if self.measured_examples is not None and self.measured_examples < 0:
            raise ValueError("A litmus test's measured example count can't be negative")


@dataclass
class LitmusAttachment:
    """
    One node a test sits on, and what a yes does for it.

    Attributes:
        id: Unique id
        test_id: The test
        entity_kind: What the node is: a class, predicate, individual or relationship
        entity_id: The node
        polarity: toward (a yes pulls toward it) or away (a yes pushes away)
        created_at: When it was created
        last_modified: When it last changed
    """

    id: str
    test_id: str
    entity_kind: AttachedKind
    entity_id: str
    polarity: Polarity
    created_at: datetime = field(default_factory=_now)
    last_modified: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.entity_kind = AttachedKind(self.entity_kind)
        self.polarity = Polarity(self.polarity)
        if not isinstance(self.entity_id, str) or not self.entity_id.strip():
            raise ValueError("A litmus attachment names its entity")


@dataclass
class LitmusExample:
    """
    A short passage with the answer the test should give on it.

    Attributes:
        id: Unique id
        test_id: The test
        snippet: The passage
        expected_answer: True for yes, False for no
        reason: One line on why that is the answer
        origin: gold, reviewer or draft
        created_at: When it was created
        last_modified: When it last changed
    """

    id: str
    test_id: str
    snippet: str
    expected_answer: bool
    reason: str
    origin: ExampleOrigin = ExampleOrigin.DRAFT
    created_at: datetime = field(default_factory=_now)
    last_modified: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.snippet = _text(self.snippet, "example snippet", MAX_SNIPPET_CHARS)
        self.reason = _text(self.reason, "example reason", MAX_REASON_CHARS)
        if not isinstance(self.expected_answer, bool):
            raise ValueError("A litmus example's expected answer is true (yes) or false (no)")
        self.origin = ExampleOrigin(self.origin)


# Tests, attachments and examples change, are recorded and revert as ontology entities do
register_snapshot_type("litmus_test", LitmusTest, {"state": LitmusState})
register_snapshot_type(
    "litmus_attachment",
    LitmusAttachment,
    {"entity_kind": AttachedKind, "polarity": Polarity},
)
register_snapshot_type("litmus_example", LitmusExample, {"origin": ExampleOrigin})
