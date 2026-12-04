"""
FastAPI routes for reading litmus tests (#1993).

GET /api/litmus-tests lists a taxonomy's tests (?taxonomy_id=) or those attached
to an entity (?entity_id=), and GET /api/litmus-tests/{id} shows one with its
attachments and examples; see `adapters.serialization.litmus_views`. Tests
change only through change proposals (kinds litmus_test, litmus_attachment and
litmus_example, POST /api/proposals).
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from adapters.serialization.litmus_views import litmus_test_view
from adapters.web.dependencies import get_litmus_service
from adapters.web.schemas.litmus import (
    LitmusTestListResponse,
    LitmusTestResponse,
    LitmusTestSummaryResponse,
)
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
