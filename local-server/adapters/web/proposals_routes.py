"""
FastAPI routes for change proposals: list, get, propose, apply, reject, revert,
the decisions export for DR reflection plans, the proposal document both ways
(`context-studio-proposal`, see `domain.versioning.proposal_document`), and each
taxonomy's gold (every recorded decision).

A proposal is a run: everything applied from it is tagged with its id, so
reverting it undoes them. Each route is a thin adapter over ProposalService;
service calls touch SQLite, so they run in the thread pool.
"""

from datetime import datetime
from typing import Any, Literal, Optional, Sequence

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from fastapi.responses import JSONResponse, StreamingResponse

from adapters.interchange.dr_decisions import decisions_for
from adapters.mcp.links import EntityLinks
from adapters.persistence.sqlite.transaction import TransactionAbortedError
from adapters.serialization.views import proposal_links_many, proposal_response
from adapters.web.dependencies import (
    get_approval_policy_service,
    get_mapping_repo,
    get_ontology_repo,
    get_proposal_service,
    get_review_why_service,
    get_ui_base_url,
)
from adapters.web.schemas.ontology import ListResponse
from adapters.web.schemas.proposals import (
    RuleFixesRequest,
    RuleFixesResponse,
    AddIndividualRequest,
    ApprovalPolicyRequest,
    ApprovalPolicyResponse,
    ChangeProposalAmendRequest,
    ChangeProposalApplyRequest,
    ChangeProposalCreateRequest,
    ChangeProposalLandedRequest,
    ChangeProposalRejectRequest,
    ChangeProposalReopenRequest,
    ChangeProposalResponse,
    ChangeProposalRevertConflictResponse,
    ChangeProposalRevertResponse,
    ChangeProposalValidationErrorResponse,
    ChangeProposalWithdrawRequest,
    DrDecisionResponse,
    GoldDecisionResponse,
    ProposedOperationRequest,
    RevertPreviewItem,
    RevertPreviewResponse,
    ReviewAnnotationRequest,
    ReviewWhyRequest,
    SplitIndividualRequest,
    proposal_summary,
)
from domain.chat.value_objects import EntityRef
from domain.mapping.ports import MappingRepository
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.ports import OntologyRepository
from domain.ontology.value_objects import SourceRevision
from domain.versioning.approval_policy import ApprovalPolicyService
from domain.versioning.exceptions import (
    ChangeProposalNotFoundError,
    ChangeProposalStateError,
    ProposalValidationError,
    RevertConflictError,
    RevertRefusedError,
)
from domain.versioning.gold import DecisionFilter, DecisionKind
from domain.versioning.proposal_document import (
    PROPOSAL_DOCUMENT_FORMAT,
    ProposalDocumentError,
    export_document,
    import_document,
)
from domain.versioning.proposal_service import ProposalService
from domain.versioning.review_why import ReviewWhyService
from domain.versioning.proposals import (
    InUseResolution,
    OperationDraft,
    OperationKind,
    OperationType,
    ProposalSource,
    ProposalStatus,
)
from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

router = APIRouter(prefix="/api", tags=["proposals"])

_logger = get_logger(__name__)

_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Change proposal not found"}}
_STATE_CONFLICT: dict[int | str, dict[str, Any]] = {
    409: {
        "description": (
            "The proposal is reverted or withdrawn, an operation is already applied,"
            " rejected or withdrawn, or (apply) it was amended since it was read"
        )
    }
}


def _annotation(annotation: Optional[ReviewAnnotationRequest]) -> Optional[dict[str, Any]]:
    """A review annotation as the service takes it: only what was given."""
    return annotation.model_dump(exclude_none=True) if annotation is not None else None


def _annotations(annotations: dict[str, ReviewAnnotationRequest]) -> dict[str, dict[str, Any]]:
    return {op_id: a.model_dump(exclude_none=True) for op_id, a in annotations.items()}


def _http_error(exc: Exception, unknown_ids_are_invalid: bool = False) -> HTTPException:
    """
    Map a domain exception to an HTTPException; anything unexpected is logged as a 500.

    Args:
        exc: The exception
        unknown_ids_are_invalid: The call checks its request's operation ids up
            front and raises ValueError for unknown ones (apply, reject): a 422
    """
    if isinstance(exc, HTTPException):
        return exc
    if isinstance(exc, ChangeProposalNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    if isinstance(exc, ProposalValidationError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": str(exc),
                "errors": [
                    {"seq": e.seq, "code": e.code, "message": e.message} for e in exc.errors
                ],
            },
        )
    if isinstance(exc, RevertConflictError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": str(exc),
                "blocking": [
                    {"kind": kind, "dependent_id": dependent, "referenced_id": referenced}
                    for kind, dependent, referenced in exc.blocking
                ],
            },
        )
    if isinstance(exc, RevertRefusedError):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"message": str(exc), "blocking": []}
        )
    if isinstance(exc, ChangeProposalStateError):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    if unknown_ids_are_invalid and isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc))
    if isinstance(exc, TransactionAbortedError):
        _logger.error(f"Proposal transaction rolled back: {exc}", exc_info=exc)
        return HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The change was rolled back; nothing was changed",
        )
    _logger.error(f"Unexpected error in proposals endpoint: {exc}", exc_info=exc)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="An unexpected error occurred"
    )


# ==================== Read ====================


@router.get("/proposals", response_model=ListResponse[ChangeProposalResponse])
async def list_proposals(
    taxonomy_id: Optional[str] = Query(None, description="Only proposals about this taxonomy"),
    status: Optional[ProposalStatus] = Query(None, description="open, done or reverted"),
    source: Optional[ProposalSource] = Query(None, description="Who or what proposed them"),
    landed: Optional[bool] = Query(
        None,
        description=(
            "Only proposals the client has (true) or hasn't (false) landed in the taxonomy's"
            " source. false lists only proposals with something to land: at least one applied"
            " operation, not a re-import (source bundle) and not about a dataset, whatever"
            " their status (so landed=false with dataset_id is always empty); with"
            " status=done it lists what is still to land"
        ),
    ),
    implementation_id: Optional[str] = Query(
        None,
        description="Only proposals a run of this pipeline implementation made (their "
        'origin\'s implementation_id), e.g. "gold_check" for benchmark gold checks',
    ),
    dataset_id: Optional[str] = Query(
        None, description="Only proposals whose operations are in this dataset"
    ),
    source_id: Optional[str] = Query(
        None, description="Only proposals extracted from this source (client_metadata.source_id)"
    ),
    pipeline_type: Optional[str] = Query(
        None,
        description="Only proposals a run of this pipeline type made (their origin's "
        'pipeline_type), e.g. "individual_extraction"',
    ),
    q: Optional[str] = Query(
        None,
        description=(
            "Search text: every word is in the title or rationale (case-insensitive), or, when"
            " the text looks like an id (4 or more hex characters), the proposal's id starts"
            " with it, e.g. the 8-character short id"
        ),
    ),
    fields: Literal["full", "summary"] = Query(
        "full",
        description="summary: each proposal without its operations, with their counts only",
    ),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    service: ProposalService = Depends(get_proposal_service),
) -> ListResponse[ChangeProposalResponse]:
    """
    List proposals, newest first. In full each operation has its stale flag; the
    summary form leaves the operations out and keeps their counts.
    """
    filters: dict[str, Any] = dict(
        taxonomy_id=taxonomy_id,
        status=status,
        source=source,
        landed=landed,
        implementation_id=implementation_id,
        dataset_id=dataset_id,
        source_id=source_id,
        pipeline_type=pipeline_type,
        query=q,
    )

    def run() -> ListResponse[ChangeProposalResponse]:
        summary = fields == "summary"
        proposals = service.list_proposals(
            **filters, limit=limit, offset=offset, with_operations=not summary
        )
        if summary:
            tallies = service.operation_tallies([p.id for p in proposals])
            # With their links, so the list can say "reversal open" (#1668)
            links = proposal_links_many(service, [p.id for p in proposals])
            items = [proposal_summary(p, tallies.get(p.id, []), links[p.id]) for p in proposals]
        else:
            # A list needs no type usage: only the review page's picks read it.
            items = [proposal_response(service, p, with_usage=False) for p in proposals]
        return ListResponse(
            items=items,
            total=service.count_proposals(**filters),
            limit=limit,
            offset=offset,
        )

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.get("/proposals/{proposal_id}", response_model=ChangeProposalResponse, responses=_NOT_FOUND)
async def get_proposal(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """A proposal; each pending or failed operation says whether it is stale."""
    try:
        return await run_sync_in_executor(
            lambda: proposal_response(service, service.get(proposal_id))
        )
    except Exception as exc:
        raise _http_error(exc) from exc


@router.get(
    "/proposals/{proposal_id}/decisions",
    response_model=None,
    responses={
        200: {
            "model": list[DrDecisionResponse],
            "description": "The decisions, one per operation in seq order",
        },
        **_NOT_FOUND,
        409: {
            "description": (
                "The proposal was reverted, so none of its decisions stand, or an edited "
                "operation's applied fields carry no DR relationship id"
            )
        },
    },
)
async def get_proposal_decisions(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
) -> JSONResponse:
    """
    The decisions on a DR reflection-plan proposal, for DR's
    `proposal-import.ts --decisions`: the same JSON as
    `scripts/export_dr_decisions.py` writes, joined to DR's plan by seq.
    """

    def run() -> list[dict]:
        proposal = service.get(proposal_id)
        return decisions_for(proposal, service.decisions_of(proposal.id))

    try:
        decisions = await run_sync_in_executor(run)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        raise _http_error(exc) from exc
    return JSONResponse(content=decisions)


@router.get(
    "/proposals/{proposal_id}/document",
    response_model=None,
    responses={
        200: {
            "description": (
                f"The proposal as a {PROPOSAL_DOCUMENT_FORMAT} document: its operations by"
                " identifier, each with its decision"
            )
        },
        **_NOT_FOUND,
        409: {"description": "The proposal's taxonomy is gone or has no identifier"},
    },
)
async def get_proposal_document(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
    repo: OntologyRepository = Depends(get_ontology_repo),
    mappings: MappingRepository = Depends(get_mapping_repo),
) -> JSONResponse:
    """
    Any proposal as a proposal document (`context-studio-proposal`, version 1):
    the same JSON `scripts/export_proposal_document.py` writes. Each operation
    names its target and the entities its fields point at by identifier, and
    carries its decision: status, reason, the reviewer's edits, what an applied
    create made, decided_at and decided_by. Operations of a kind the document
    doesn't carry are listed under `skipped`.
    """

    def run() -> dict[str, Any]:
        proposal = service.get(proposal_id)
        return export_document(proposal, repo, service.decisions_of(proposal.id), mappings)

    try:
        document = await run_sync_in_executor(run)
    except ProposalDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except Exception as exc:
        raise _http_error(exc) from exc
    return JSONResponse(content=document)


@router.post(
    "/proposals/document",
    response_model=ChangeProposalResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "model": ChangeProposalResponse,
            "description": "A dry run: the proposal as it would be stored, nothing stored",
        },
        422: {
            "model": ChangeProposalValidationErrorResponse,
            "description": (
                "The document is malformed, names what the taxonomy doesn't hold, or its"
                " operations are invalid; detail.errors lists every problem, and nothing"
                " was stored"
            ),
        },
    },
)
async def import_proposal_document(
    response: Response,
    document: dict[str, Any] = Body(
        ...,
        description=(
            f"A {PROPOSAL_DOCUMENT_FORMAT} document (version 1): taxonomy, title, rationale,"
            " base_revision and operations, by identifier"
        ),
    ),
    source: ProposalSource = Query(
        ProposalSource.USER, description="Who made it; bundle is refused"
    ),
    dry_run: bool = Query(False, description="Validate only (200); store and apply nothing"),
    service: ProposalService = Depends(get_proposal_service),
    repo: OntologyRepository = Depends(get_ontology_repo),
    mappings: MappingRepository = Depends(get_mapping_repo),
) -> ChangeProposalResponse:
    """
    Propose a proposal document's operations as one change proposal on the
    taxonomy it names, as `scripts/import_proposal_document.py` does. An
    exported document's decisions are ignored: it proposes its operations afresh.
    """
    if source is ProposalSource.BUNDLE:
        message = "bundle proposals come from the bundle import route"
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": message,
                "errors": [{"seq": None, "code": "invalid_source", "message": message}],
            },
        )

    def run() -> ChangeProposalResponse:
        proposal = import_document(
            document, service, repo, source, dry_run=dry_run, mappings=mappings
        )
        return proposal_response(service, proposal, dry_run=dry_run)

    if dry_run:
        response.status_code = status.HTTP_200_OK
    try:
        return await run_sync_in_executor(run)
    except ProposalDocumentError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": str(exc),
                "errors": [
                    {"seq": None, "code": "invalid_document", "message": problem}
                    for problem in exc.problems
                ],
            },
        ) from exc
    except Exception as exc:
        raise _http_error(exc) from exc


# ==================== Propose ====================


@router.post(
    "/proposals",
    response_model=ChangeProposalResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "model": ChangeProposalResponse,
            "description": "A dry run: the proposal as it would be stored, nothing stored",
        },
        422: {
            "model": ChangeProposalValidationErrorResponse,
            "description": (
                "The proposal is invalid; detail.errors lists every problem by "
                "operation seq, and nothing was stored"
            ),
        },
    },
)
async def create_proposal(
    request: ChangeProposalCreateRequest,
    response: Response,
    dry_run: bool = Query(
        False,
        description="Validate only (200): return the computed scopes, "
        "stale flags, blockers, replacement checks and which operations are eligible to "
        "auto-apply; store and apply nothing",
    ),
    service: ProposalService = Depends(get_proposal_service),
    ui_base_url: Optional[str] = Depends(get_ui_base_url),
) -> ChangeProposalResponse:
    """
    Propose changes to a taxonomy; every operation starts pending.

    The proposal is validated as a whole against the current graph. If any
    operation is invalid nothing is stored and the 422 lists each problem with
    its operation's seq and a stable code. Source "bundle" is refused (code
    invalid_source): bundle proposals come from the bundle import route, and
    are exempt from the approval policy's min_probability.
    """
    if request.source is ProposalSource.BUNDLE:
        message = "bundle proposals come from the bundle import route"
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail={
                "message": message,
                "errors": [{"seq": None, "code": "invalid_source", "message": message}],
            },
        )
    drafts = _drafts(request.operations)

    try:
        revision = request.source_revision.to_domain() if request.source_revision else None
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc

    def run() -> ChangeProposalResponse:
        proposal = service.propose(
            request.taxonomy_id,
            request.title,
            drafts,
            request.source,
            rationale=request.rationale,
            source_detail=request.source_detail,
            dry_run=dry_run,
            source_revision=revision,
            client_metadata=request.client_metadata,
            dataset_id=request.dataset_id,
            review_only=request.review_only,
            supersedes=request.supersedes,
        )
        created = proposal_response(service, proposal, dry_run=dry_run)
        if not dry_run:
            created.review_url = EntityLinks(ui_base_url).url(
                EntityRef(id=proposal.id, kind="proposal", title=proposal.title)
            )
        return created

    if dry_run:
        response.status_code = status.HTTP_200_OK
    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


def _drafts(operations: Sequence[ProposedOperationRequest]) -> list[OperationDraft]:
    """Request operations as the drafts ProposalService validates."""
    return [
        OperationDraft(
            seq=o.seq,  # a create request has filled in a left-out seq
            op=o.op,
            kind=o.kind,
            target_id=o.target_id,
            ref=o.ref,
            fields=o.fields,
            rationale=o.rationale,
            notes=o.notes,
            evidence=o.evidence,
            probability=o.probability,
            claimed_scope=o.scope,
            replacement=o.replacement,
            alternatives=[a.model_dump() for a in o.alternatives],
            resolves_claim_ids=o.resolves_claim_ids,
        )
        for o in operations
    ]


@router.post(
    "/proposals/rule-fixes",
    response_model=RuleFixesResponse,
    responses={
        404: {"description": "No proposal with the blocked_proposal_id or into_proposal_id"},
        409: {"description": "The open proposal on the taxonomy can't take the fixes"},
        422: {
            "model": ChangeProposalValidationErrorResponse,
            "description": (
                "An operation is not an update or delete of a mapping or mapping rule, the "
                "blocked proposal is on the same taxonomy, into_proposal_id is not open there, "
                "several proposals are open and the request doesn't say which "
                "(rule_fix_choose_proposal), or a fix is invalid; nothing changed"
            ),
        },
    },
)
async def propose_rule_fixes(
    request: RuleFixesRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> RuleFixesResponse:
    """
    Propose fixes to the mapping rules of a taxonomy that block a change on another
    (#1866): a mapping use's suggested_fixes[].operation, sent as it is. They join the
    open proposal into_proposal_id names, or the taxonomy's one open proposal; with none
    open (or new_proposal) they are proposed as a new proposal whose rationale names the
    blocked proposal (or blocked_change). With several open the request must say which. Nothing stores the link:
    reading the blocked proposal then shows this one as fixed_elsewhere on each rule it
    fixes, the proposal that must land first.
    """
    drafts = [
        OperationDraft(
            seq=i,
            op=o.op,
            kind=o.kind,
            target_id=o.target_id,
            fields=o.fields,
            rationale=o.rationale,
        )
        for i, o in enumerate(request.operations)
    ]

    def run() -> RuleFixesResponse:
        proposal, created = service.propose_rule_fixes(
            request.taxonomy_id,
            drafts,
            blocked_proposal_id=request.blocked_proposal_id,
            blocked_change=request.blocked_change,
            into_proposal_id=request.into_proposal_id,
            new_proposal=request.new_proposal,
        )
        return RuleFixesResponse(created=created, proposal=proposal_response(service, proposal))

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post(
    "/proposals/{proposal_id}/amend",
    response_model=ChangeProposalResponse,
    responses={
        **_NOT_FOUND,
        409: {"description": "The proposal is not open"},
        422: {
            "description": (
                "The amendment is invalid (an unknown or decided seq, an invalid operation, "
                "a blank title); "
                "detail.errors lists every problem by seq, and nothing changed"
            ),
        },
    },
)
async def amend_proposal(
    proposal_id: str,
    request: ChangeProposalAmendRequest,
    dry_run: bool = Query(
        False, description="Validate only: return the amended proposal, change nothing"
    ),
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Change an open proposal in place, as its proposer: replace pending or failed
    operations by seq, add operations, remove pending ones (#1624). A replaced
    operation goes back to pending and keeps what it replaced in amendments;
    a removed one is withdrawn. The approval policy runs over what changed.
    title and rationale restate the proposal's own (#2077).
    """

    def run() -> ChangeProposalResponse:
        proposal = service.amend(
            proposal_id,
            replace=_drafts(request.replace),
            add=_drafts(request.add),
            remove=request.remove,
            dry_run=dry_run,
            title=request.title,
            rationale=request.rationale,
        )
        return proposal_response(service, proposal, dry_run=dry_run)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post(
    "/proposals/{proposal_id}/withdraw",
    response_model=ChangeProposalResponse,
    responses={
        **_NOT_FOUND,
        409: {
            "description": (
                "The proposal is not open, or what it applied can't be rolled back "
                "(detail.blocking, as for revert)"
            )
        },
    },
)
async def withdraw_proposal(
    proposal_id: str,
    request: ChangeProposalWithdrawRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Withdraw an open proposal, as its proposer (#1624): what it applied is
    rolled back, its undecided operations are withdrawn, and it ends withdrawn.
    With superseded_by, the proposal that replaces it is linked to it.
    """

    def run() -> ChangeProposalResponse:
        proposal = service.withdraw(
            proposal_id, superseded_by=request.superseded_by, note=request.note
        )
        return proposal_response(service, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post(
    "/proposals/{proposal_id}/operations",
    response_model=ChangeProposalResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_NOT_FOUND,
        409: {
            "description": (
                "The proposal is reverted, landed or superseded by a newer extraction "
                "of its source, or is not an extraction of individuals from a source"
            )
        },
        422: {
            "model": ChangeProposalValidationErrorResponse,
            "description": (
                "The title, a class or the passage is invalid, or an individual of "
                "one of the classes already has the title in the dataset "
                "(duplicate_title); detail.errors, by the seq it would have had. "
                "Nothing was added"
            ),
        },
    },
)
async def add_individual(
    proposal_id: str,
    request: AddIndividualRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Add an individual the extraction missed, as the reviewer found it in the
    proposal's source, and apply it.

    The proposal must be an extraction from a source with a dataset, neither
    reverted, landed, nor superseded by a newer extraction of its source; a
    done one reopens until the added operation applies.
    The operation gets the next seq, is marked added_by_reviewer, has the passage
    as its evidence (its quote must be the source's text at [start, end)), and
    is checked as a proposed individual create is, its classes being classes
    of the proposal's taxonomy that are not derived, none of which already has
    an individual of its title in the dataset. It is applied at once,
    into the proposal's dataset: its passage is recorded as the individual's
    provenance and its decision is applied, flagged added, with review_ms. If
    the apply still fails (an unforeseen failure) the operation stays, failed,
    like any.
    """

    def run() -> ChangeProposalResponse:
        proposal = service.add_individual(
            proposal_id,
            request.title,
            request.class_ids,
            request.passage.model_dump(),
            review_ms=request.review_ms,
            annotation=_annotation(request.annotation),
        )
        return proposal_response(service, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc, unknown_ids_are_invalid=True) from exc


@router.post(
    "/proposals/{proposal_id}/split",
    response_model=ChangeProposalResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_NOT_FOUND,
        409: {
            "description": (
                "The proposal is reverted, landed or superseded by a newer extraction "
                "of its source, or is not an extraction of individuals from a source, "
                "or the operation is already decided"
            )
        },
        422: {
            "model": ChangeProposalValidationErrorResponse,
            "description": (
                "The operation is not in the proposal or is not an individual create, the "
                "parts are blank or repeated, carry names a relationship or part that "
                "isn't there, or a part is invalid as an added individual is "
                "(duplicate_title: detail.errors, by the seq it would have had). Nothing "
                "changed"
            ),
        },
    },
)
async def split_individual(
    proposal_id: str,
    request: SplitIndividualRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Split an individual create that names several things into one individual
    per part (#1679).

    Each part becomes an individual create with the next seq, the part's title
    and the element's classes and evidence, marked added_by_reviewer and
    split_from the element, and is applied at once, as an added element is.
    The element is rejected with reason_code split, its decision carrying
    review_ms. Each undecided relationship create naming the element by $ref is
    carried over to the parts carry gives it (every part by default) as pending
    copies split_from it, and is itself rejected with reason_code split, with
    no decision. Reopening the element undoes the split.
    """

    def run() -> ChangeProposalResponse:
        proposal = service.split(
            proposal_id,
            request.operation_id,
            request.parts,
            carry=request.carry,
            review_ms=request.review_ms,
        )
        return proposal_response(service, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc, unknown_ids_are_invalid=True) from exc


@router.post(
    "/proposals/{proposal_id}/why",
    response_model=ChangeProposalResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_NOT_FOUND,
        422: {
            "description": (
                "The operation is not an individual create of the proposal with an existing "
                "class, class_id is missing, the same class or in another taxonomy, or is "
                "given without should_be class, or the reason is blank; nothing changed"
            ),
        },
    },
)
async def propose_review_why(
    proposal_id: str,
    request: ReviewWhyRequest,
    service: ReviewWhyService = Depends(get_review_why_service),
    proposals: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Capture a reviewer's why on an extracted individual as a new proposal on its
    class's taxonomy (#1995), for a person to decide (the approval policy never
    applies it at once). It gives each litmus test between the class it was
    proposed as and the one it should have been (with no other class, each test
    on the proposed class) an example: the individual's evidence, the answer the
    test's polarities call for, the reviewer's line as its reason, origin
    reviewer. When no test can take one, it drafts a test that tells the two
    apart, with that example, or adds the example to an open why proposal
    already drafting that test (that proposal is returned). The individual's
    own decision is untouched.
    """

    def run() -> ChangeProposalResponse:
        proposal = service.propose_why(
            proposal_id,
            request.operation_id,
            request.should_be,
            request.reason,
            class_id=request.class_id,
        )
        return proposal_response(proposals, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc, unknown_ids_are_invalid=True) from exc


# ==================== Decide ====================


@router.post(
    "/proposals/{proposal_id}/apply",
    response_model=ChangeProposalResponse,
    responses={
        **_NOT_FOUND,
        409: {"description": "The proposal is reverted, or an operation is already decided"},
        422: {
            "description": (
                "An operation id is not in the proposal, or an edit is misplaced "
                "(not in operation_ids, not a property update/delete or individual create, "
                "empty, uses a $ref, or an individual create's sets more than a non-empty title "
                "and class_ids), or review_ms names an operation not in operation_ids, "
                "or a resolution is (not in operation_ids, not a property delete or update, "
                "an edited delete, a move without replacement_property_id, or a move to a type the "
                "proposal deletes); nothing was applied"
            )
        },
    },
)
async def apply_proposal(
    proposal_id: str,
    request: ChangeProposalApplyRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Apply the chosen operations in seq order under the proposal's run. A chosen
    mapping-rule fix whose seq comes after the change it unblocks
    (mapping_in_use) runs just ahead of that change.

    Each operation records its own outcome; one that fails (e.g. "target_changed")
    does not undo the others. Pass a stale operation in force_stale to apply it
    anyway (edited ones too).

    edits corrects property-definition updates and deletes before they apply:
    each replaces the operation's proposed fields, applied as an update. A field
    problem, or a breach of the taxonomy's rules (for dr_spec: both classes are
    DR spec classes, the predicate is in its predicate catalog, and no other
    relationship type or operation has the triple), fails only that operation
    with "invalid_edit: ..."; it stays open, to apply again with a corrected
    edit or reject. For dr_spec the identifier and DR external reference follow
    from the triple. What was applied is returned as the operation's
    applied_fields. (An unedited property create between DR spec classes that
    gives no DR external reference is created with the one its triple names;
    it has no applied_fields.)

    resolutions lets a relationship-type delete apply although relationships
    still use the type (its blockers list them): "move" gives each the
    replacement type instead (all must fit its domain and range, inheritance-
    aware, and allow their attributes, or nothing moves), "delete" deletes them
    too. The relationships and the type change in one transaction tagged with
    the proposal's run, so Revert restores them together; a failure fails only
    that operation ("unresolvable: ..." for a misfit) and changes nothing.
    Without a resolution such a delete fails as in use. A property update that
    retargets a type relationships use (another domain and range pair) needs
    one the same way (its blockers list them); a retarget of an unused type
    needs none. What was moved or deleted is returned as the operation's
    resolution.

    A property update that reverses the type (domain and range swapped) swaps
    the ends of every relationship using it in place (each keeps its id), and
    a rename keeps them, in one transaction with the update; Revert undoes both.

    edits also corrects an individual create's title and/or class_ids: the
    individual is created with the proposed fields overridden by the edit
    (recorded as applied_fields, decided applied_with_edits). A class that
    doesn't exist or isn't in the proposal's taxonomy, or proposed
    data_properties the edited classes don't define, fails only that operation
    with "invalid_edit: ...".

    edits also corrects a relationship create's type and ends: any of
    property_definition_id, source_id and target_id (ids of existing entities,
    not "$ref"s) replaces the proposed one (recorded as applied_fields, decided
    applied_with_edits). An end that doesn't exist or is in another dataset
    fails only that operation with "invalid_edit: ..."; ends that don't fit
    the type's domain and range with "domain_range_mismatch: ...".

    review_ms records, in each applied operation's decision, the milliseconds
    the reviewer spent on it.

    chosen_alternatives records, in each applied operation's decision, the
    alternative the reviewer chose over the proposal's pick (gold's
    chosen_alternative), e.g. a reflection's answers when accepted with an edit.
    For an individual create with near matches, {"kind": "existing",
    "entity_id"} applies it as that existing individual: nothing is created,
    and relationships that name it by "$ref" point at the existing one. The
    individual may be one of its possible_duplicates (found since it was
    proposed) as well as a near match. An individual create is still created
    when it has possible duplicates nobody chose; the response shows them on
    its operation, and a create that fails on an exact title clash lists the
    clashing individual there (matched_by title, same_class).
    """

    def run() -> ChangeProposalResponse:
        resolutions = {
            op_id: InUseResolution(
                strategy=r.strategy,
                replacement_property_id=r.replacement_property_id,
                relationship_ids=list(r.relationship_ids),
            )
            for op_id, r in request.resolutions.items()
        }
        proposal = service.apply(
            proposal_id,
            request.operation_ids,
            request.force_stale,
            request.edits,
            resolutions,
            chosen_alternatives=request.chosen_alternatives,
            review_ms=request.review_ms,
            annotations=_annotations(request.annotations),
            amended_at=request.amended_at,
        )
        return proposal_response(service, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc, unknown_ids_are_invalid=True) from exc


@router.post(
    "/proposals/{proposal_id}/reject",
    response_model=ChangeProposalResponse,
    responses={
        **_NOT_FOUND,
        **_STATE_CONFLICT,
        422: {
            "description": (
                "An operation id is not in the proposal, the reason_code is "
                "unknown, or review_ms names an operation not being rejected"
            )
        },
    },
)
async def reject_proposal(
    proposal_id: str,
    request: ChangeProposalRejectRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Reject operations, or without operation_ids every pending or failed one.

    The note and reason_code are stored on each operation and its decision;
    review_ms records the milliseconds the reviewer spent on each in its decision.
    """

    def run() -> ChangeProposalResponse:
        operation_ids = request.operation_ids
        if operation_ids is None:
            operation_ids = [o.id for o in service.get(proposal_id).pending]
        proposal = service.reject(
            proposal_id,
            operation_ids,
            request.note,
            reason_code=request.reason_code,
            review_ms=request.review_ms,
            annotations=_annotations(request.annotations),
        )
        return proposal_response(service, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc, unknown_ids_are_invalid=True) from exc


@router.post(
    "/proposals/{proposal_id}/reopen",
    response_model=ChangeProposalResponse,
    responses={
        **_NOT_FOUND,
        409: {
            "model": ChangeProposalRevertConflictResponse,
            "description": (
                "Refused, nothing changed: the proposal is reverted or landed, an "
                "operation is not decided, an applied operation of another kind uses "
                "one, or something outside the proposal uses an entity it created "
                "(detail.blocking lists them)"
            ),
        },
        422: {
            "description": (
                "An operation id is not in the proposal, or is not an individual or "
                "relationship create"
            )
        },
    },
)
async def reopen_operations(
    proposal_id: str,
    request: ChangeProposalReopenRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Reopen decided individual and relationship creates, to decide them again.

    Each goes back to pending: what its apply did is undone (the entity it
    created is deleted, under the proposal's run, so a later revert skips it),
    its decisions are superseded so the next one is the one that counts, and
    its source passages are removed. Applied relationships of the proposal
    that use a reopened individual are reopened with it. A rejected operation
    changed nothing, so only its decision is superseded. In one transaction:
    a refusal changes nothing.
    """

    def run() -> ChangeProposalResponse:
        proposal = service.reopen(proposal_id, request.operation_ids)
        return proposal_response(service, proposal)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc, unknown_ids_are_invalid=True) from exc


@router.post(
    "/proposals/{proposal_id}/revert",
    response_model=ChangeProposalRevertResponse,
    responses={
        **_NOT_FOUND,
        409: {
            "model": ChangeProposalRevertConflictResponse,
            "description": (
                "Refused, nothing changed: entities outside the proposal depend on ones "
                "it created (detail.blocking lists them), or an event can't be undone "
                "(blocking is empty)"
            ),
        },
    },
)
async def revert_proposal(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalRevertResponse:
    """
    Undo everything applied from the proposal and mark it reverted.

    Pending and failed operations are rejected, in the same transaction. A
    refused revert is a 409 and changes nothing: entities made outside the
    proposal depend on ones it created (detail.blocking names them), or an event
    can't be undone. Any other error (including an aborted transaction) is a
    logged 500; the revert's transaction is rolled back.
    """

    def run() -> ChangeProposalRevertResponse:
        try:
            result = service.revert(proposal_id)
        except ChangeProposalStateError as exc:
            # Landed on a mirrored taxonomy: no entity blocks it, the source does.
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"message": str(exc), "blocking": []},
            ) from exc
        return ChangeProposalRevertResponse(
            events_reverted=result.events_reverted,
            classes_deleted=result.classes_deleted,
            individuals_deleted=result.individuals_deleted,
            relationships_deleted=result.relationships_deleted,
            properties_deleted=result.properties_deleted,
            taxonomies_deleted=result.taxonomies_deleted,
            concept_schemes_deleted=result.concept_schemes_deleted,
            entities_restored=result.entities_restored,
            proposal=proposal_response(service, service.get(proposal_id)),
        )

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post(
    "/proposals/{proposal_id}/reversal",
    response_model=ChangeProposalResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        **_NOT_FOUND,
        409: {
            "description": (
                "It has not landed (revert it in place instead), is already reversed, has an "
                "open reversal, has changes a proposal can't undo, or has nothing left to undo"
            )
        },
    },
)
async def propose_reversal(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Propose the reversal of a landed proposal: a new proposal, built from its
    run's change events, that undoes them (a create is deleted, an update set
    back, a move moved back, a delete restored with the entity's old id).

    A landed proposal can't be reverted in place, because its client's source
    would bring the change back. The reversal is decided like any proposal; the
    approval policy never applies it. Once it lands, the original is reversed.
    """

    def run() -> ChangeProposalResponse:
        return proposal_response(service, service.propose_reversal(proposal_id))

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.get(
    "/proposals/{proposal_id}/revert/preview",
    response_model=RevertPreviewResponse,
    responses={**_NOT_FOUND},
)
async def preview_revert(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
) -> RevertPreviewResponse:
    """
    List the fields an in-place revert of the proposal would overwrite.

    These are fields edited after the proposal applied them: their current value
    differs from the one the proposal's newest update set. Read-only; empty when
    no field it updated was edited since (or nothing was applied). Entities the
    proposal created are not checked: the revert deletes them whole.
    """

    def run() -> RevertPreviewResponse:
        return RevertPreviewResponse(
            overwritten=[
                RevertPreviewItem(
                    entity_id=edit.entity_id,
                    entity_type=edit.entity_type,
                    label=edit.label,
                    field=edit.field,
                    applied_value=edit.applied_value,
                    current_value=edit.current_value,
                )
                for edit in service.preview_revert(proposal_id)
            ]
        )

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


# ==================== Landing ====================


@router.put(
    "/proposals/{proposal_id}/landed",
    response_model=ChangeProposalResponse,
    responses={
        **_NOT_FOUND,
        409: {"description": "The proposal is open or reverted: only a done one can land"},
    },
)
async def mark_proposal_landed(
    proposal_id: str,
    request: ChangeProposalLandedRequest,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """
    Record that the client landed this decided proposal in the taxonomy's
    source (its landing script calls this after writing the change). The same
    revision again changes nothing; another one replaces the landing.
    """
    revision = SourceRevision(
        repo=request.repo, commit=request.commit, spec_version=request.spec_version
    )

    def run() -> ChangeProposalResponse:
        return proposal_response(service, service.mark_landed(proposal_id, revision))

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.delete(
    "/proposals/{proposal_id}/landed",
    response_model=ChangeProposalResponse,
    responses=_NOT_FOUND,
)
async def clear_proposal_landed(
    proposal_id: str,
    service: ProposalService = Depends(get_proposal_service),
) -> ChangeProposalResponse:
    """Forget that the proposal landed, to correct a wrong mark."""

    def run() -> ChangeProposalResponse:
        return proposal_response(service, service.clear_landing(proposal_id))

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _http_error(exc) from exc


# ==================== Gold ====================


def _gold_filter(
    taxonomy_id: str,
    proposal_id: Optional[str] = Query(None, description="Only this proposal's operations"),
    kind: Optional[OperationKind] = Query(None, description="Only operations on this kind"),
    op: Optional[OperationType] = Query(
        None, description="Only this operation: create, update, move or delete"
    ),
    decision: Optional[DecisionKind] = Query(
        None, description="Only applied, rejected or applied_with_edits"
    ),
    decided_by: Optional[str] = Query(
        None, description="Only decisions by user, policy, an agent source or unknown"
    ),
    decided_from: Optional[datetime] = Query(None, description="Decided at or after"),
    decided_to: Optional[datetime] = Query(None, description="Decided before"),
    include_superseded: bool = Query(False, description="Also decisions a revert superseded"),
) -> DecisionFilter:
    """The gold routes' filters."""
    return DecisionFilter(
        taxonomy_id=taxonomy_id,
        proposal_id=proposal_id,
        kind=kind,
        op=op,
        decision=decision,
        decided_by=decided_by,
        decided_from=decided_from,
        decided_to=decided_to,
        include_superseded=include_superseded,
    )


@router.get(
    "/taxonomies/{taxonomy_id}/gold",
    response_model=ListResponse[GoldDecisionResponse],
    responses={404: {"description": "Taxonomy not found"}},
)
async def list_gold(
    filters: DecisionFilter = Depends(_gold_filter),
    limit: int = Query(50, ge=1, le=500, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    service: ProposalService = Depends(get_proposal_service),
) -> ListResponse[GoldDecisionResponse]:
    """
    The taxonomy's gold: every reviewer or policy decision on its proposals'
    operations, oldest first. Applied decisions a revert superseded are left out
    unless include_superseded (a revert leaves rejections standing).
    """

    def run() -> ListResponse[GoldDecisionResponse]:
        decisions = service.list_decisions(filters, limit, offset)
        return ListResponse(
            items=[GoldDecisionResponse.from_domain(d) for d in decisions],
            total=service.count_decisions(filters),
            limit=limit,
            offset=offset,
        )

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        raise _policy_error(exc) from exc


@router.get(
    "/taxonomies/{taxonomy_id}/gold/export",
    response_class=StreamingResponse,
    responses={
        200: {
            "content": {"application/x-ndjson": {"schema": {"type": "string"}}},
            "description": "Every matching decision, one GoldDecisionResponse JSON object per line",
        },
        404: {"description": "Taxonomy not found"},
    },
)
async def export_gold(
    filters: DecisionFilter = Depends(_gold_filter),
    service: ProposalService = Depends(get_proposal_service),
) -> StreamingResponse:
    """The taxonomy's gold as JSONL: the list route's decisions and filters, all of them."""

    def run() -> list[str]:
        return [
            GoldDecisionResponse.from_domain(d).model_dump_json() + "\n"
            for d in service.list_decisions(filters)
        ]

    try:
        lines = await run_sync_in_executor(run)
    except Exception as exc:
        raise _policy_error(exc) from exc
    return StreamingResponse(
        iter(lines),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f'attachment; filename="gold-{filters.taxonomy_id}.jsonl"'},
    )


# ==================== Approval policy ====================
# Set by a person only: never exposed as an agent (chat or MCP) tool.

_TAXONOMY_NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Taxonomy not found"}}


def _policy_error(exc: Exception) -> HTTPException:
    """A missing taxonomy is a 404; anything else is logged as a 500."""
    if isinstance(exc, EntityNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return _http_error(exc)


@router.get(
    "/taxonomies/{taxonomy_id}/approval-policy",
    response_model=ApprovalPolicyResponse,
    response_model_exclude_none=True,
    responses=_TAXONOMY_NOT_FOUND,
)
async def get_approval_policy(
    taxonomy_id: str,
    service: ApprovalPolicyService = Depends(get_approval_policy_service),
) -> ApprovalPolicyResponse:
    """
    The taxonomy's approval policy; empty (nothing auto-applies) if none is set.

    A rule naming a class matches entities typed by it or any subclass of it:
    individuals, attributes, the class itself, class creates under it (by the
    proposed parent) and relationships (by the source's and target's classes).
    """
    try:
        policy = await run_sync_in_executor(service.get, taxonomy_id)
    except Exception as exc:
        raise _policy_error(exc) from exc
    return ApprovalPolicyResponse.from_domain(policy)


@router.put(
    "/taxonomies/{taxonomy_id}/approval-policy",
    response_model=ApprovalPolicyResponse,
    response_model_exclude_none=True,
    responses=_TAXONOMY_NOT_FOUND,
)
async def set_approval_policy(
    taxonomy_id: str,
    request: ApprovalPolicyRequest,
    service: ApprovalPolicyService = Depends(get_approval_policy_service),
) -> ApprovalPolicyResponse:
    """
    Replace the taxonomy's approval policy.

    Operations proposed afterwards apply as soon as they are proposed, under the
    proposal's run, when they reach min_probability and matching rules cover
    every class their entity will have (a rule matches when every key it sets
    does; one without a class covers any, and one naming a class covers its
    subclasses, class creates under it and relationships between entities of
    it; see ApprovalPolicyResponse). Never auto-applied: breaking
    operations, deletes, taxonomy creates, changes to the taxonomy's vision,
    property-definition changes, and anything that touches or points at an
    entity outside this taxonomy.
    """
    try:
        policy = await run_sync_in_executor(service.set, taxonomy_id, request.to_rules())
    except ValueError as exc:  # rules the domain refuses
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except Exception as exc:
        raise _policy_error(exc) from exc
    return ApprovalPolicyResponse.from_domain(policy)
