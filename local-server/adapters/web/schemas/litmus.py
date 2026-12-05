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


class MeasureLitmusTestRequest(BaseModel):
    """Which decision model measures the test."""

    decision_model: Optional[str] = Field(
        default=None,
        description="A configured decision-model instance; left out, litmus.decision_model"
        " from config.json, else the default decision model",
    )


class LitmusExampleAnswerResponse(BaseModel):
    """What the decision model said about one example."""

    example_id: str
    snippet: str = Field(..., description="The example's passage")
    expected_answer: bool = Field(..., description="The answer the example expects")
    p_yes: Optional[float] = Field(
        default=None, description="The probability of yes (None when the model gave none)"
    )
    answer: Optional[bool] = Field(
        default=None, description="p_yes of 0.5 or more (None when the model gave no p_yes)"
    )
    agrees: bool = Field(..., description="The answer is the expected one")


class LitmusKeepRuleResponse(BaseModel):
    """When a measured test is kept (config.json's litmus section)."""

    min_agreement: float = Field(..., description="Least agreement, 0 to 1")
    min_examples: int = Field(..., description="Fewest examples")


class LitmusMeasurementResponse(BaseModel):
    """A measured litmus test, with each example's answer (#1994)."""

    test: LitmusTestSummaryResponse = Field(
        ..., description="The test as recorded: agreement, count and the state the keep rule gave"
    )
    decision_model: str = Field(..., description="The decision-model instance that answered")
    agreement: float = Field(..., description="Share of examples answered as expected, 0 to 1")
    examples: int = Field(..., description="How many examples were asked")
    keep_rule: LitmusKeepRuleResponse
    answers: list[LitmusExampleAnswerResponse]
    cost_usd: Optional[float] = Field(
        default=None, description="What the calls cost (None when the model has no price)"
    )
