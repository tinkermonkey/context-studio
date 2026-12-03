"""
FastAPI routes for reading mappings between taxonomies (#1754).

GET /api/mappings lists them (from or to one taxonomy with ?taxonomy_id=), and
GET /api/mappings/{id} shows one with its rules; see
`adapters.serialization.mapping_views`. GET /api/mappings/uses?entity_id= lists the rules that name entities, and
GET /api/mappings/{id}/check reports what is
wrong with one (#1753), with fixes to propose, and GET /api/mappings/{id}/choices
lists what each side offers a rule editor (#1874). Mappings change only through change
proposals (kinds mapping and mapping_rule, POST /api/proposals).
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from adapters.serialization.mapping_views import mapping_summary, mapping_view
from adapters.web.dependencies import get_mapping_service
from adapters.web.schemas.mappings import (
    MappingCheckResponse,
    MappingChoicesResponse,
    MappingListResponse,
    MappingResponse,
    MappingSummaryResponse,
    MappingUseResponse,
    MappingUsesResponse,
)
from domain.mapping.exceptions import MappingNotFoundError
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


def _uses(service: MappingService, entity_ids: list[str]) -> MappingUsesResponse:
    uses = [
        MappingUseResponse.from_domain(use)
        for entity_id in dict.fromkeys(entity_ids)
        for use in service.uses_of(entity_id)
    ]
    return MappingUsesResponse(uses=uses, total=len(uses))


@router.get("/uses", response_model=MappingUsesResponse)
async def mapping_uses(
    entity_id: list[str] = Query(
        ..., description="A class, predicate, relationship type or attribute (repeat for several)"
    ),
    service: MappingService = Depends(get_mapping_service),
) -> MappingUsesResponse:
    """The mapping rules, and mapping settings, that name any of these entities."""
    return await run_sync_in_executor(_uses, service, entity_id)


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


def _check(service: MappingService, mapping_id: str) -> MappingCheckResponse:
    try:
        return MappingCheckResponse.from_domain(service.check_mapping(mapping_id))
    except MappingNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mapping not found")


@router.get(
    "/{mapping_id}/check",
    response_model=MappingCheckResponse,
    responses={404: {"description": "No mapping with this id"}},
)
async def check_mapping(
    mapping_id: str,
    service: MappingService = Depends(get_mapping_service),
) -> MappingCheckResponse:
    """
    What is wrong with a mapping that proposals didn't catch (a first import, a direct
    write): rules naming something that is gone or in the wrong taxonomy, guard values the
    attribute no longer allows, and element rules an earlier unguarded rule for the same
    class makes unreachable (first match wins). Whether a rule ever fires on real models
    is not checked here: only an engine that runs the mapping can say.
    """
    return await run_sync_in_executor(_check, service, mapping_id)


def _choices(service: MappingService, mapping_id: str) -> MappingChoicesResponse:
    try:
        return MappingChoicesResponse.from_domain(service.choices(mapping_id))
    except MappingNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mapping not found")


@router.get(
    "/{mapping_id}/choices",
    response_model=MappingChoicesResponse,
    responses={404: {"description": "No mapping with this id"}},
)
async def get_mapping_choices(
    mapping_id: str,
    service: MappingService = Depends(get_mapping_service),
) -> MappingChoicesResponse:
    """
    What a rule of this mapping can name, for a rule editor's pickers: the classes,
    predicates, relationship types and attributes (with their owner and allowed values) of
    its source and of its target taxonomy. Rules change only through proposals on the
    source taxonomy (mapping_rule operations).
    """
    return await run_sync_in_executor(_choices, service, mapping_id)
