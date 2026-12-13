"""
FastAPI routes for advocates, taxonomy panels and advocates' opinions (#1780).

An advocate is a reusable persona that speaks for one constituent of a
taxonomy; each taxonomy has a panel of them. Their opinions on a change
proposal are advice only: asking them changes nothing in the taxonomy.

- GET    /api/advocates                         List (retired ones with ?include_retired=true)
- POST   /api/advocates                         Create
- GET    /api/advocates/{advocate_id}           One advocate
- PATCH  /api/advocates/{advocate_id}           Edit its persona (bumps its version)
- DELETE /api/advocates/{advocate_id}           Retire it and take it off every panel
- GET    /api/taxonomies/{taxonomy_id}/advocates  The taxonomy's panel
- PUT    /api/taxonomies/{taxonomy_id}/advocates  Replace the panel
- POST   /api/proposals/{proposal_id}/opinions/runs  Start an advocate_review run
- GET    /api/proposals/{proposal_id}/opinions   The opinions, by operation, stale ones marked
"""

from typing import Any, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, status

from adapters.web.dependencies import (
    get_advocate_service,
    get_opinion_service,
    get_proposal_service,
)
from adapters.web.schemas.advocates import (
    AdvocateCreateRequest,
    AdvocateListResponse,
    AdvocateResponse,
    AdvocateUpdateRequest,
    AskAdvocatesRequest,
    OperationOpinionsResponse,
    OpinionResponse,
    PanelRequest,
    PanelResponse,
    ProposalOpinionsResponse,
)
from adapters.web.schemas.pipelines import PipelineRunResponse
from domain.advocacy.entities import Advocate
from domain.advocacy.exceptions import (
    AdvocacyError,
    AdvocateEditConflictError,
    AdvocateNotFoundError,
    AdvocateRetiredError,
    DuplicateAdvocateError,
    OperationNotInProposalError,
)
from domain.advocacy.opinions import AssessedOpinion, OpinionService
from domain.advocacy.services import AdvocateService
from domain.ontology.exceptions import EntityNotFoundError
from domain.pipelines.entities import PipelineType
from domain.versioning.exceptions import ChangeProposalNotFoundError
from domain.versioning.proposal_service import ProposalService
from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["advocates"])

_ADVOCATE_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "No such advocate"}}
_CONFLICT: dict[int | str, dict[str, Any]] = {
    409: {"description": "Name taken, advocate retired, or edited meanwhile"}
}


def _http_error(exc: Exception) -> HTTPException:
    """
    404 for a missing advocate, taxonomy, proposal or operation; 409 for a taken
    name, a retired advocate or a concurrent edit; 422 for an invalid value.
    """
    if isinstance(
        exc,
        (
            AdvocateNotFoundError,
            EntityNotFoundError,
            ChangeProposalNotFoundError,
            OperationNotInProposalError,
        ),
    ):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, (DuplicateAdvocateError, AdvocateRetiredError, AdvocateEditConflictError)):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    logger.exception("Advocates request failed")
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc))


def _responses(service: AdvocateService, advocates: list[Advocate]) -> list[AdvocateResponse]:
    """The advocates with their hit rates, which one query reads for all of them."""
    hit_rates = service.hit_rates()
    return [AdvocateResponse.from_domain(a, hit_rates.get(a.id)) for a in advocates]


# ------------------------------------------------------------------ advocates


@router.get("/advocates", response_model=AdvocateListResponse)
async def list_advocates(
    include_retired: bool = Query(False, description="Include retired advocates"),
    service: AdvocateService = Depends(get_advocate_service),
) -> AdvocateListResponse:
    """The workspace's advocates, by name."""
    advocates = await run_sync_in_executor(service.list_advocates, include_retired)
    items = await run_sync_in_executor(_responses, service, advocates)
    return AdvocateListResponse(items=items, total=len(items))


@router.post(
    "/advocates",
    response_model=AdvocateResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Another advocate has the name"}},
)
async def create_advocate(
    request: AdvocateCreateRequest,
    service: AdvocateService = Depends(get_advocate_service),
) -> AdvocateResponse:
    """Define an advocate, at version 1. It sits on no panel until one seats it."""
    try:
        advocate = await run_sync_in_executor(
            service.create,
            request.name,
            request.constituent,
            request.perspective,
            request.configuration_ref,
            request.stated_bar,
        )
    except Exception as exc:
        raise _http_error(exc) from exc
    return (await run_sync_in_executor(_responses, service, [advocate]))[0]


@router.get(
    "/advocates/{advocate_id}", response_model=AdvocateResponse, responses=_ADVOCATE_NOT_FOUND
)
async def get_advocate(
    advocate_id: str, service: AdvocateService = Depends(get_advocate_service)
) -> AdvocateResponse:
    """One advocate, retired or not."""
    advocate = await run_sync_in_executor(service.get, advocate_id)
    if advocate is None:
        raise _http_error(AdvocateNotFoundError(advocate_id))
    return (await run_sync_in_executor(_responses, service, [advocate]))[0]


@router.patch(
    "/advocates/{advocate_id}",
    response_model=AdvocateResponse,
    responses={**_ADVOCATE_NOT_FOUND, **_CONFLICT},
)
async def update_advocate(
    advocate_id: str,
    request: AdvocateUpdateRequest,
    service: AdvocateService = Depends(get_advocate_service),
) -> AdvocateResponse:
    """
    Edit an advocate's persona: only the fields sent change, configuration_ref
    sent as null goes back to the type's default, and stated_bar sent as null
    (or empty) takes its bar away. A change bumps its version and
    digest, so its earlier opinions read as stale; an edit that changes nothing
    stores nothing. A retired advocate can't be edited (409).
    """
    try:
        advocate = await run_sync_in_executor(
            lambda: service.update(
                advocate_id,
                name=request.name,
                constituent=request.constituent,
                perspective=request.perspective,
                configuration_ref=request.configuration_ref,
                clear_configuration_ref=request.clears_configuration_ref,
                stated_bar=request.stated_bar,
                clear_stated_bar=request.clears_stated_bar,
            )
        )
    except Exception as exc:
        raise _http_error(exc) from exc
    return (await run_sync_in_executor(_responses, service, [advocate]))[0]


@router.delete(
    "/advocates/{advocate_id}", response_model=AdvocateResponse, responses=_ADVOCATE_NOT_FOUND
)
async def retire_advocate(
    advocate_id: str, service: AdvocateService = Depends(get_advocate_service)
) -> AdvocateResponse:
    """
    Retire an advocate: it leaves every panel and can't be edited or seated again.
    Its opinions are kept. Retiring a retired advocate changes nothing.
    """
    try:
        advocate = await run_sync_in_executor(service.retire, advocate_id)
    except Exception as exc:
        raise _http_error(exc) from exc
    return (await run_sync_in_executor(_responses, service, [advocate]))[0]


# --------------------------------------------------------------------- panels


@router.get(
    "/taxonomies/{taxonomy_id}/advocates",
    response_model=PanelResponse,
    responses={404: {"description": "No such taxonomy"}},
)
async def get_panel(
    taxonomy_id: str, service: AdvocateService = Depends(get_advocate_service)
) -> PanelResponse:
    """The advocates on a taxonomy's panel, by name."""
    try:
        panel = await run_sync_in_executor(service.get_panel, taxonomy_id)
    except Exception as exc:
        raise _http_error(exc) from exc
    return PanelResponse(
        taxonomy_id=taxonomy_id, advocates=await run_sync_in_executor(_responses, service, panel)
    )


@router.put(
    "/taxonomies/{taxonomy_id}/advocates",
    response_model=PanelResponse,
    responses={
        404: {"description": "No such taxonomy"},
        409: {"description": "An advocate is retired"},
        422: {"description": "An advocate doesn't exist"},
    },
)
async def set_panel(
    taxonomy_id: str,
    request: PanelRequest,
    service: AdvocateService = Depends(get_advocate_service),
) -> PanelResponse:
    """Replace a taxonomy's panel. An empty list clears it."""
    try:
        panel = await run_sync_in_executor(service.set_panel, taxonomy_id, request.advocate_ids)
    except AdvocateNotFoundError as exc:
        # An advocate named in the body, not the resource the path names
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except Exception as exc:
        raise _http_error(exc) from exc
    return PanelResponse(
        taxonomy_id=taxonomy_id, advocates=await run_sync_in_executor(_responses, service, panel)
    )


# ------------------------------------------------------------------- opinions


def _check_who_is_asked(
    proposals: ProposalService,
    advocates: AdvocateService,
    proposal_id: str,
    advocate_ids: Optional[list[str]],
) -> None:
    """
    Refuse a run that could only fail before anything is stored: no such
    proposal (404), or nobody to ask (422: the run would refuse the same).
    The run checks the rest.
    """
    proposal = proposals.get(proposal_id)
    try:
        advocates.advocates_to_ask(proposal.taxonomy_id, advocate_ids)
    except AdvocacyError as exc:
        # Advocates named in the body or the panel, not the resource the path names
        raise ValueError(str(exc)) from exc


@router.post(
    "/proposals/{proposal_id}/opinions/runs",
    response_model=PipelineRunResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        404: {"description": "No such proposal"},
        422: {"description": "Nobody to ask: the panel is empty, or an advocate is unknown"},
        503: {"description": "Background pipeline runs are not available"},
    },
)
async def ask_advocates(
    proposal_id: str,
    http_request: Request,
    request: Optional[AskAdvocatesRequest] = Body(default=None),
    proposals: ProposalService = Depends(get_proposal_service),
    advocates: AdvocateService = Depends(get_advocate_service),
) -> PipelineRunResponse:
    """
    Ask advocates for their opinions on a proposal: starts an advocate_review run
    in the background and returns it, pending (202). The taxonomy's panel is asked
    unless advocate_ids names others; the proposal's pending operations unless seqs
    names others. Follow the run at GET /api/pipelines/runs/{id}; its opinions
    appear at GET /api/proposals/{proposal_id}/opinions as each advocate answers.
    """
    asked = request or AskAdvocatesRequest()
    executor = getattr(http_request.app.state, "run_executor", None)
    if executor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background pipeline runs are not available",
        )
    try:
        await run_sync_in_executor(
            _check_who_is_asked, proposals, advocates, proposal_id, asked.advocate_ids
        )
    except Exception as exc:
        raise _http_error(exc) from exc
    input_data: dict[str, Any] = {"proposal_id": proposal_id}
    if asked.advocate_ids is not None:
        input_data["advocate_ids"] = list(dict.fromkeys(asked.advocate_ids))
    if asked.seqs is not None:
        input_data["seqs"] = list(dict.fromkeys(asked.seqs))
    if asked.claims is not None:
        input_data["claims"] = asked.claims
    try:
        run = await run_sync_in_executor(
            executor.submit, PipelineType.ADVOCATE_REVIEW, None, None, input_data
        )
    except Exception as exc:
        raise _http_error(exc) from exc
    logger.info("Advocate review run %s started on proposal %s", run.id, proposal_id)
    return PipelineRunResponse.from_domain(run)


def _proposal_opinions(
    opinions: OpinionService,
    advocates: AdvocateService,
    proposal_id: str,
    seq: Optional[int],
) -> ProposalOpinionsResponse:
    assessed = opinions.opinions(proposal_id, seq)
    names: dict[str, Optional[str]] = {}
    for item in assessed:
        advocate_id = item.opinion.advocate_id
        if advocate_id not in names:
            advocate = advocates.get(advocate_id)
            names[advocate_id] = advocate.name if advocate else None

    def response(item: AssessedOpinion) -> OpinionResponse:
        return OpinionResponse.from_domain(item, names[item.opinion.advocate_id])

    whole = [response(a) for a in assessed if a.opinion.operation_id is None]
    by_operation: dict[str, OperationOpinionsResponse] = {}
    for item in assessed:
        operation_id, op_seq = item.opinion.operation_id, item.opinion.seq
        if operation_id is None or op_seq is None:
            continue
        group = by_operation.setdefault(
            operation_id,
            OperationOpinionsResponse(operation_id=operation_id, seq=op_seq, opinions=[]),
        )
        group.opinions.append(response(item))
    return ProposalOpinionsResponse(
        proposal_id=proposal_id,
        proposal=whole,
        operations=sorted(by_operation.values(), key=lambda g: g.seq),
        total=len(assessed),
        stale=sum(1 for a in assessed if a.stale),
    )


@router.get(
    "/proposals/{proposal_id}/opinions",
    response_model=ProposalOpinionsResponse,
    responses={404: {"description": "No such proposal, or no such operation"}},
)
async def list_proposal_opinions(
    proposal_id: str,
    seq: Optional[int] = Query(None, description="Only the opinions on this operation"),
    opinions: OpinionService = Depends(get_opinion_service),
    advocates: AdvocateService = Depends(get_advocate_service),
) -> ProposalOpinionsResponse:
    """
    The advocates' opinions on a proposal: those on the whole proposal, and those on
    each operation by seq, oldest first. Each says whether it is stale (its operation
    was amended or withdrawn, the proposal changed, or its advocate was edited since)
    and why. Stale opinions are kept and shown, not dropped. With seq, only that
    operation's.
    """
    try:
        return await run_sync_in_executor(_proposal_opinions, opinions, advocates, proposal_id, seq)
    except Exception as exc:
        raise _http_error(exc) from exc
