"""Pydantic schemas for reading litmus tests (#1993)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class LitmusAttachmentResponse(BaseModel):
    """One node a litmus test sits on."""

    id: str = Field(..., description="The attachment's id")
    entity_kind: str = Field(..., description="class, predicate, individual or relationship")
    entity_id: str = Field(..., description="The node")
    polarity: str = Field(
        ..., description="toward (a yes pulls toward the node) or away (a yes pushes away)"
    )
    found: bool = Field(..., description="False when the node no longer exists")
    title: Optional[str] = Field(default=None, description="The node's title (None if gone)")
    identifier: Optional[str] = Field(
        default=None, description="Its identifier, for a class or predicate"
    )


class LitmusExampleResponse(BaseModel):
    """A passage and the answer the test should give on it."""

    id: str
    snippet: str
    expected_answer: bool = Field(..., description="True for yes, False for no")
    reason: str = Field(..., description="Why that is the answer")
    origin: str = Field(..., description="gold, reviewer or draft")


class LitmusTestSummaryResponse(BaseModel):
    """A litmus test with its attachments and how many examples it has."""

    id: str
    taxonomy_id: str
    identifier: str = Field(..., description="Its name, unique in the taxonomy")
    question: str = Field(..., description="The yes/no question a decision model answers")
    state: str = Field(..., description="draft, kept or retired")
    measured_agreement: Optional[float] = Field(
        default=None,
        description="How often the decision model gave the examples' answers, 0 to 1 (None:"
        " never measured)",
    )
    measured_examples: Optional[int] = Field(
        default=None, description="How many examples that was measured on"
    )
    created_at: datetime
    last_modified: datetime
    attachments: list[LitmusAttachmentResponse]
    example_count: int


class LitmusTestResponse(LitmusTestSummaryResponse):
    """A litmus test with its attachments and examples."""

    examples: list[LitmusExampleResponse]


class LitmusTestListResponse(BaseModel):
    """Litmus tests, by identifier."""

    items: list[LitmusTestSummaryResponse]
    total: int
