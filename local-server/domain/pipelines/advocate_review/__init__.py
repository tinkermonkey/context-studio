"""Advocate review pipeline: advocates' opinions on a change proposal (#1779)."""

from domain.pipelines.advocate_review.advice import Advice, AdviceItem, advise
from domain.pipelines.advocate_review.bootstrap import register_advocate_review
from domain.pipelines.advocate_review.briefing import Briefing, BriefingBuilder
from domain.pipelines.advocate_review.orchestrator import (
    AdvocateReviewOrchestrator,
    AdvocateReviewState,
)

__all__ = [
    "Advice",
    "AdviceItem",
    "AdvocateReviewOrchestrator",
    "AdvocateReviewState",
    "Briefing",
    "BriefingBuilder",
    "advise",
    "register_advocate_review",
]
