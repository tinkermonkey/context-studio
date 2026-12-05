"""Pydantic schemas for the review value of each extraction pipeline (#1616)."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from adapters.web.schemas.proposals import ProposalOriginResponse


class RejectionReasonCount(BaseModel):
    """How many rejected individuals gave one reason."""

    reason_code: str = Field(
        ...,
        description="The rejection reason code (see RejectionReason), or 'none' for a rejection "
        "that gave no code",
    )
    count: int


class ReviewValueFigures(BaseModel):
    """What reviews of one pipeline origin, or of all of them, came to."""

    reviews: int = Field(..., description="Proposals a person decided at least one individual of")
    proposed: int = Field(
        ..., description="Proposed individuals decided: kept + class_changed + rejected"
    )
    kept: int = Field(..., description="Applied with the classes proposed (or matched)")
    class_changed: int = Field(..., description="Applied with other classes")
    rejected: int = Field(..., description="Rejected as not an element")
    added: int = Field(..., description="Added by the reviewer: missed, or split out")
    kept_share: Optional[float] = Field(
        None, description="kept / proposed; null when nothing proposed was decided"
    )
    class_changed_share: Optional[float] = Field(None, description="class_changed / proposed")
    rejected_share: Optional[float] = Field(None, description="rejected / proposed")
    added_per_review: Optional[float] = Field(None, description="added / reviews")
    minutes_per_kept_element: Optional[float] = Field(
        None,
        description="Review minutes per individual kept, class changed or added, over the "
        "reviews that recorded time; null when none did",
    )
    timed_reviews: int = Field(..., description="Reviews that recorded time")
    cost_per_review_usd: Optional[float] = Field(
        None,
        description="What a run cost on average (every attempt), over the runs that recorded a "
        "cost; null when none did",
    )
    costed_runs: int = Field(..., description="Runs that recorded a cost")
    reasons: list[RejectionReasonCount] = Field(
        default_factory=list, description="Rejection reasons, the most given first"
    )


class ReviewValueRow(BaseModel):
    """The review value of one pipeline origin: an implementation at one configuration version."""

    origin: ProposalOriginResponse
    figures: ReviewValueFigures
    baseline: bool = Field(
        False,
        description=(
            "The from-scratch reviews' row (origin implementation from_scratch): elements a"
            " person added with no pipeline, the baseline every pipeline is measured against"
        ),
    )


class ReviewValueResponse(BaseModel):
    """
    The review value of each extraction pipeline and version, from people's
    decisions on individual extraction proposals. Totals only: no element is
    listed, so holdout benchmark documents count in aggregate only.
    """

    days: Optional[int] = Field(None, description="The period in days; null for all time")
    decided_from: Optional[datetime] = Field(
        None, description="Decisions taken from this time on are counted; null for all time"
    )
    total: ReviewValueFigures = Field(
        ..., description="Over every pipeline's reviews; the from-scratch baseline is left out"
    )
    rows: list[ReviewValueRow] = Field(
        default_factory=list,
        description="One row per origin: the from-scratch baseline first, then the most reviewed",
    )
