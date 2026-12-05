"""
FastAPI route for the review value of each extraction pipeline (#1616): what
people kept, changed, rejected and added when they reviewed its proposals, how
long that took per element kept, and what its runs cost.
"""

from dataclasses import asdict
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query

from adapters.web.dependencies import get_review_value_service
from adapters.web.schemas.proposals import ProposalOriginResponse
from adapters.web.schemas.review_value import (
    RejectionReasonCount,
    ReviewValueFigures,
    ReviewValueResponse,
    ReviewValueRow,
)
from domain.pipelines.review_value import ReviewValue, ReviewValueService
from utils.async_executor import run_sync_in_executor

router = APIRouter(prefix="/api", tags=["proposals"])

# The longest period a client may ask for, in days (about ten years)
MAX_DAYS = 3660


def _figures(value: ReviewValue) -> ReviewValueFigures:
    return ReviewValueFigures(
        reviews=value.reviews,
        proposed=value.proposed,
        kept=value.kept,
        class_changed=value.class_changed,
        rejected=value.rejected,
        added=value.added,
        kept_share=value.share(value.kept),
        class_changed_share=value.share(value.class_changed),
        rejected_share=value.share(value.rejected),
        added_per_review=value.added_per_review,
        minutes_per_kept_element=value.minutes_per_kept_element,
        timed_reviews=value.timed_reviews,
        cost_per_review_usd=value.cost_per_review_usd,
        costed_runs=value.costed_runs,
        reasons=[RejectionReasonCount(reason_code=c, count=n) for c, n in value.reasons.items()],
    )


@router.get("/review-value", response_model=ReviewValueResponse)
async def get_review_value(
    days: Optional[int] = Query(
        None,
        ge=1,
        le=MAX_DAYS,
        description="Count the decisions of the last this many days; omit for all time",
    ),
    service: ReviewValueService = Depends(get_review_value_service),
) -> ReviewValueResponse:
    """
    The review value of each extraction pipeline and version: people's
    decisions on individual extraction proposals, grouped by the pipeline
    origin that proposed them.
    """
    report = await run_sync_in_executor(service.report, days, datetime.now(timezone.utc))
    return ReviewValueResponse(
        days=days,
        decided_from=report.decided_from,
        total=_figures(report.total),
        rows=[
            ReviewValueRow(
                origin=ProposalOriginResponse(**asdict(row.origin)),
                figures=_figures(row.value),
                baseline=row.baseline,
            )
            for row in report.by_origin
        ],
    )
