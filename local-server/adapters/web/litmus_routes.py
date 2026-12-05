"""
FastAPI routes for reading litmus tests (#1993).

GET /api/litmus-tests lists a taxonomy's tests (?taxonomy_id=) or those attached
to an entity (?entity_id=), and GET /api/litmus-tests/{id} shows one with its
attachments and examples; see `adapters.serialization.litmus_views`. Tests
change only through change proposals (kinds litmus_test, litmus_attachment and
litmus_example, POST /api/proposals).

POST /api/litmus-tests/{id}/measure (#1994) measures a test against its
examples with a decision model and records the agreement, the count and the
state the keep rule gives: the only way a test becomes kept.
"""

from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status

from adapters.serialization.litmus_views import litmus_test_view
from adapters.web.dependencies import get_litmus_measurement, get_litmus_service
from adapters.web.schemas.litmus import (
    LitmusExampleAnswerResponse,
    LitmusKeepRuleResponse,
    LitmusMeasurementResponse,
    LitmusTestListResponse,
    LitmusTestResponse,
    LitmusTestSummaryResponse,
    MeasureLitmusTestRequest,
)
from domain.decision.exceptions import (
    DecisionModelError,
    DecisionModelNotConfiguredError,
    DecisionModelUnavailableError,
    UnknownDecisionModelError,
)
from domain.litmus.exceptions import InvalidLitmusError, LitmusNotFoundError
from domain.litmus.measurement import LitmusMeasurement, Measurement
from domain.litmus.services import LitmusService
from utils.async_executor import run_sync_in_executor

router = APIRouter(prefix="/api/litmus-tests", tags=["litmus-tests"])


def _list(
    service: LitmusService, taxonomy_id: Optional[str], entity_id: Optional[str]
) -> LitmusTestListResponse:
    items = [
        LitmusTestSummaryResponse.model_validate(litmus_test_view(service, t, with_examples=False))
        for t in service.list_tests(taxonomy_id, entity_id)
    ]
    return LitmusTestListResponse(items=items, total=len(items))


@router.get("", response_model=LitmusTestListResponse)
async def list_litmus_tests(
    taxonomy_id: Optional[str] = Query(None, description="Only this taxonomy's tests"),
    entity_id: Optional[str] = Query(None, description="Only the tests attached to this entity"),
    service: LitmusService = Depends(get_litmus_service),
) -> LitmusTestListResponse:
    """Litmus tests, by identifier: every one, a taxonomy's, or those attached to an entity."""
    return await run_sync_in_executor(_list, service, taxonomy_id, entity_id)


def _get(service: LitmusService, test_id: str) -> LitmusTestResponse:
    test = service.get_test(test_id)
    if test is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Litmus test not found")
    return LitmusTestResponse.model_validate(litmus_test_view(service, test))


@router.get(
    "/{test_id}",
    response_model=LitmusTestResponse,
    responses={404: {"description": "No litmus test with this id"}},
)
async def get_litmus_test(
    test_id: str,
    service: LitmusService = Depends(get_litmus_service),
) -> LitmusTestResponse:
    """A litmus test with its attachments (each node named) and its examples."""
    return await run_sync_in_executor(_get, service, test_id)


def _measurement_response(
    service: LitmusService, measured: Measurement
) -> LitmusMeasurementResponse:
    view = litmus_test_view(service, measured.test, with_examples=False)
    return LitmusMeasurementResponse(
        test=LitmusTestSummaryResponse.model_validate(view),
        decision_model=measured.decision_model,
        agreement=measured.agreement,
        examples=measured.examples,
        keep_rule=LitmusKeepRuleResponse(
            min_agreement=measured.keep_rule.min_agreement,
            min_examples=measured.keep_rule.min_examples,
        ),
        answers=[
            LitmusExampleAnswerResponse(
                example_id=a.example_id,
                snippet=a.snippet,
                expected_answer=a.expected_answer,
                p_yes=a.p_yes,
                answer=a.answer,
                agrees=a.agrees,
            )
            for a in measured.answers
        ],
        cost_usd=measured.cost_usd,
    )


@router.post(
    "/{test_id}/measure",
    response_model=LitmusMeasurementResponse,
    responses={
        404: {"description": "No litmus test with this id"},
        422: {
            "description": (
                "The test has no examples, no decision model has that name,"
                " or its question changed while it was being measured"
            )
        },
        502: {"description": "The decision model answered with an error or unusably"},
        503: {"description": "The decision model is not configured or can't be reached"},
    },
)
async def measure_litmus_test(
    test_id: str,
    request: MeasureLitmusTestRequest = Body(default_factory=MeasureLitmusTestRequest),
    measurement: LitmusMeasurement = Depends(get_litmus_measurement),
    service: LitmusService = Depends(get_litmus_service),
) -> LitmusMeasurementResponse:
    """
    Measure a litmus test against its examples with a decision model: record
    how often it gave each example's expected answer and on how many, and make
    the test kept when that meets the keep rule, else a draft (a retired test
    stays retired). Answers with each example's answer. Retypes nothing.
    """
    try:
        measured = await measurement.measure(test_id, request.decision_model)
    except LitmusNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except (InvalidLitmusError, UnknownDecisionModelError) as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    except (DecisionModelNotConfiguredError, DecisionModelUnavailableError) as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except DecisionModelError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    return await run_sync_in_executor(_measurement_response, service, measured)
