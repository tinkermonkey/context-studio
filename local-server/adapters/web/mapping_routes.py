"""
FastAPI routes for reading mappings between taxonomies (#1754).

GET /api/mappings lists them (from or to one taxonomy with ?taxonomy_id=), and
GET /api/mappings/{id} shows one with its rules; see
`adapters.serialization.mapping_views`. Mappings change only through change
proposals (kinds mapping and mapping_rule, POST /api/proposals).
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from adapters.serialization.mapping_views import mapping_summary, mapping_view
from adapters.web.dependencies import get_mapping_service
from adapters.web.schemas.mappings import (
    MappingListResponse,
    MappingResponse,
    MappingSummaryResponse,
)
from domain.mapping.services import MappingService
from domain.mapping.value_objects import RuleKind
from utils.async_executor import run_sync_in_executor

router = APIRouter(prefix="/api/mappings", tags=["mappings"])


def _list(service: MappingService, taxonomy_id: Optional[str]) -> MappingListResponse:
    items = [
        MappingSummaryResponse.model_validate(mapping_summary(service, m))
        for m in service.list_mappings(taxonomy_id)
    ]
    return MappingListResponse(items=items, total=len(items))


def _get(service: MappingService, mapping_id: str, kind: Optional[RuleKind]) -> MappingResponse:
    mapping = service.get_mapping(mapping_id)
    if mapping is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mapping not found")
    return MappingResponse.model_validate(
        mapping_view(service, mapping, kind.value if kind else None)
    )


@router.get("", response_model=MappingListResponse)
async def list_mappings(
    taxonomy_id: Optional[str] = Query(None, description="Only mappings from or to it"),
    service: MappingService = Depends(get_mapping_service),
) -> MappingListResponse:
    """Every mapping, or those from or to one taxonomy."""
    return await run_sync_in_executor(_list, service, taxonomy_id)


@router.get(
    "/{mapping_id}",
    response_model=MappingResponse,
    responses={404: {"description": "No mapping with this id"}},
)
async def get_mapping(
    mapping_id: str,
    kind: Optional[RuleKind] = Query(None, description="Only the rules of this kind"),
    service: MappingService = Depends(get_mapping_service),
) -> MappingResponse:
    """A mapping with its settings and rules, each entity named by id and title."""
    return await run_sync_in_executor(_get, service, mapping_id, kind)
