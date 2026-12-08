"""
FastAPI routes for a taxonomy's claims (#1518): atomic statements split from
reviewer and maintainer notes, with a decision model's triage and a person's
verdict. Claims change nothing in the taxonomy.

- GET    /api/taxonomies/{taxonomy_id}/claims          List, with filters (those needing attention unless state says)
- POST   /api/taxonomies/{taxonomy_id}/claims          Add or replace by key
- GET    /api/taxonomies/{taxonomy_id}/claims/export   JSONL: every claim, with state, verdict history, supersession
- GET    /api/claims/{claim_id}                        One claim
- GET    /api/claims/{claim_id}/categories             The categories its verdict may take
- PUT    /api/claims/{claim_id}/verdict                Record a person's verdict
- POST   /api/claims/{claim_id}/agree                  Agree with a claim split from your own reason
- DELETE /api/claims/{claim_id}/verdict                Clear it
"""

from typing import Any, Callable, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from adapters.web.dependencies import get_claim_service, get_claim_triage_categories
from adapters.web.schemas.claims import (
    ClaimCategoriesResponse,
    ClaimResponse,
    ClaimsSubmitRequest,
    ClaimVerdictRequest,
)
from adapters.web.schemas.ontology import ListResponse
from domain.ontology.exceptions import EntityNotFoundError
from domain.pipelines.claim_triage.categories import ClaimTriageCategories
from domain.versioning.claims import (
    ClaimFilter,
    ClaimService,
    ClaimStateFilter,
    NoteSource,
    Validity,
)
from domain.versioning.gold import DECIDED_BY_USER
from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["claims"])


_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Taxonomy or claim not found"}}


def _http_error(exc: Exception) -> HTTPException:
    """404 for a missing taxonomy or claim, 422 for an invalid claim, else 500."""
    if isinstance(exc, EntityNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    logger.exception("Claims request failed")
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


def _claim_filter(default_state: ClaimStateFilter) -> Callable[..., ClaimFilter]:
    """The filters of a claims route: the claims in default_state unless `state` asks for others."""

    def build(
        taxonomy_id: str,
        subject_id: Optional[str] = Query(None, description="Only claims about this entity"),
        note_ref: Optional[str] = Query(None, description="Only claims from this note"),
        triaged: Optional[bool] = Query(
            None, description="Only triaged (true) or untriaged (false)"
        ),
        has_verdict: Optional[bool] = Query(
            None, description="Only with (true) or without a verdict"
        ),
        validity: Optional[Validity] = Query(None, description="Only claims triaged as this"),
        proposal_id: Optional[str] = Query(
            None,
            description="Only claims split from a note of this proposal: its operations' notes, "
            "its decisions' reasons and its advocates' opinions",
        ),
        note_source: Optional[NoteSource] = Query(
            None, description="Only claims from notes of this source (maintainer, reviewer, agent)"
        ),
        state: ClaimStateFilter = Query(
            default_state,
            description="Which claims: those in one state (open, triaged, judged, resolved, "
            "not_a_defect, superseded), needs_attention (open, triaged and judged) or all "
            "(superseded ones included)",
        ),
    ) -> ClaimFilter:
        return ClaimFilter(
            taxonomy_id=taxonomy_id,
            subject_id=subject_id,
            note_ref=note_ref,
            triaged=triaged,
            has_verdict=has_verdict,
            validity=validity,
            states=state.states(),
            proposal_id=proposal_id,
            note_sources=(note_source,) if note_source else None,
        )

    return build


@router.get(
    "/taxonomies/{taxonomy_id}/claims",
    response_model=ListResponse[ClaimResponse],
    responses=_NOT_FOUND,
)
async def list_claims(
    filters: ClaimFilter = Depends(_claim_filter(ClaimStateFilter.NEEDS_ATTENTION)),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    service: ClaimService = Depends(get_claim_service),
) -> ListResponse[ClaimResponse]:
    """
    The taxonomy's claims still needing attention (open, triaged and judged), oldest
    first; pass state for one state, or all.
    """

    def run() -> ListResponse[ClaimResponse]:
        return ListResponse(
            items=[
                ClaimResponse.from_domain(c) for c in service.list_claims(filters, limit, offset)
            ],
            total=service.count_claims(filters),
            limit=limit,
            offset=offset,
        )

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post(
    "/taxonomies/{taxonomy_id}/claims",
    response_model=list[ClaimResponse],
    responses={**_NOT_FOUND, 422: {"description": "Invalid claims"}},
)
async def submit_claims(
    taxonomy_id: str,
    request: ClaimsSubmitRequest,
    service: ClaimService = Depends(get_claim_service),
) -> list[ClaimResponse]:
    """
    Add claims, or replace those whose key the taxonomy already has. A replaced
    claim keeps its triage and verdict only if its text is unchanged; if it changed,
    a claim that was triaged or judged is kept as superseded and the new text is a
    new claim. Affected ids that match no entity move to unresolved_refs.
    """

    def run() -> list[ClaimResponse]:
        claims = [c.to_domain(taxonomy_id) for c in request.claims]
        return [ClaimResponse.from_domain(c) for c in service.submit(taxonomy_id, claims)]

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.get(
    "/taxonomies/{taxonomy_id}/claims/export",
    response_class=StreamingResponse,
    responses={
        200: {
            "content": {"application/x-ndjson": {"schema": {"type": "string"}}},
            "description": (
                "Every matching claim (all states unless state is given), one "
                "ClaimResponse JSON object per line"
            ),
        },
        **_NOT_FOUND,
    },
)
async def export_claims(
    filters: ClaimFilter = Depends(_claim_filter(ClaimStateFilter.ALL)),
    service: ClaimService = Depends(get_claim_service),
) -> StreamingResponse:
    """
    The taxonomy's claims as JSONL, with the list route's filters but every claim unless
    state says otherwise, superseded ones included. Each line carries the claim's state,
    its verdict history, what superseded it and the operation that resolved it.
    """

    def run() -> list[str]:
        return [
            ClaimResponse.from_domain(c).model_dump_json() + "\n"
            for c in service.list_claims(filters)
        ]

    try:
        lines = await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc
    return StreamingResponse(
        iter(lines),
        media_type="application/x-ndjson",
        headers={
            "Content-Disposition": f'attachment; filename="claims-{filters.taxonomy_id}.jsonl"'
        },
    )


@router.get("/claims/{claim_id}", response_model=ClaimResponse, responses=_NOT_FOUND)
async def get_claim(
    claim_id: str, service: ClaimService = Depends(get_claim_service)
) -> ClaimResponse:
    """One claim, with its triage and verdict."""
    try:
        return ClaimResponse.from_domain(await run_sync_in_executor(service.get, claim_id))
    except Exception as exc:
        raise _http_error(exc) from exc


@router.get(
    "/claims/{claim_id}/categories", response_model=ClaimCategoriesResponse, responses=_NOT_FOUND
)
async def get_claim_categories(
    claim_id: str, categories: ClaimTriageCategories = Depends(get_claim_triage_categories)
) -> ClaimCategoriesResponse:
    """
    The categories a claim's verdict may take: every category its triage run was
    configured with; for a claim no run triaged, those of the run behind the
    taxonomy's most recently triaged claim; else the default configuration's.
    """
    try:
        return ClaimCategoriesResponse(
            categories=await run_sync_in_executor(categories.for_claim, claim_id)
        )
    except Exception as exc:
        raise _http_error(exc) from exc


@router.put("/claims/{claim_id}/verdict", response_model=ClaimResponse, responses=_NOT_FOUND)
async def set_claim_verdict(
    claim_id: str,
    request: ClaimVerdictRequest,
    service: ClaimService = Depends(get_claim_service),
) -> ClaimResponse:
    """
    Record a person's verdict on a claim: benchmark gold. It replaces any earlier
    one, which stays in the claim's verdict history. A verdict given through the API
    is a person's (adjudicated_by "user").
    """
    try:
        claim = await run_sync_in_executor(
            service.set_verdict, claim_id, request.to_domain(DECIDED_BY_USER)
        )
        return ClaimResponse.from_domain(claim)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post(
    "/claims/{claim_id}/agree",
    response_model=ClaimResponse,
    responses={
        **_NOT_FOUND,
        422: {"description": "The claim is not from your own decision reason, or is not triaged"},
    },
)
async def agree_with_claim(
    claim_id: str, service: ClaimService = Depends(get_claim_service)
) -> ClaimResponse:
    """
    Agree with a claim split from your own decision reason, as written: records
    your verdict as the claim's triage read it (its validity, category, severity
    and fix scope, the reason as the rationale), replacing any earlier one.
    Refused for a claim from any other note, and for one not yet triaged.
    """
    try:
        claim = await run_sync_in_executor(service.agree_with_reason, claim_id, DECIDED_BY_USER)
        return ClaimResponse.from_domain(claim)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.delete("/claims/{claim_id}/verdict", response_model=ClaimResponse, responses=_NOT_FOUND)
async def clear_claim_verdict(
    claim_id: str, service: ClaimService = Depends(get_claim_service)
) -> ClaimResponse:
    """Clear a claim's verdict. It stays in the claim's history, with who cleared it."""
    try:
        return ClaimResponse.from_domain(
            await run_sync_in_executor(service.clear_verdict, claim_id, DECIDED_BY_USER)
        )
    except Exception as exc:
        raise _http_error(exc) from exc
