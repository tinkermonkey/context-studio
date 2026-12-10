"""
FastAPI route for importing a Context Studio bundle as a change proposal.

POST /api/v1/interchange/bundles takes a bundle (JSON body), plans it against
the workspace and proposes the plan (source=bundle) for review. The taxonomy's
approval policy applies what it allows; `apply=true` applies every other
non-breaking operation too; `dry_run=true` plans and validates without storing
anything; `review_only=true` keeps the approval policy off the proposal, so a person
decides every operation (422 together with `apply=true`); `summary=true` answers
with the proposal's id, status, review_only and one line per operation instead of
the proposal itself, so a large plan answers compactly. A bundle that matches the
workspace proposes nothing. An import reads bundle versions 0 to 3. A bundle's version
changes only for a breaking change, and a new optional key is read when it is there and left
alone when it is absent; domain/interchange/bundle.py says what each version added.

An import supersedes only what it replaces (#2088): the undecided operations of the
taxonomy's earlier open proposals from the same bundle source that the new plan repeats
(an operation on the same entity) are rejected, and the rest stay open for their
reviewer. A bundle that matches the workspace rejects every undecided operation of the same
source and dataset. `supersedes` names the proposals and operations, on a dry run as
what it would reject; a proposal with nothing left to decide ends withdrawn.
"""

from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError

from adapters.serialization.views import proposal_response
from adapters.web.dependencies import get_bundle_import_service, get_proposal_service
from adapters.web.proposals_routes import _http_error
from adapters.web.schemas.bundles import (
    BundleImportResponse,
    BundleKindCounts,
    BundleProposalSummary,
    BundleSuperseded,
    BundleSupersededOperation,
)
from domain.interchange.bundle import BundleError
from domain.ontology.exceptions import (
    DuplicateEntityError,
    IdentifierConflictError,
    OntologyError,
)
from domain.versioning.bundle_import import BundleImportResult, BundleImportService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import ChangeProposal, ProposedOperation
from utils.async_executor import run_sync_in_executor

router = APIRouter(prefix="/api/v1/interchange", tags=["interchange"])


def _operation_line(operation: ProposedOperation) -> str:
    """`create class cat`: the operation, the kind and what it names."""
    fields = {**(operation.base or {}), **operation.fields}
    named = fields.get("identifier") or operation.target_id or operation.ref
    kind = getattr(operation.kind, "value", operation.kind)
    op = getattr(operation.op, "value", operation.op)
    return f"{op} {kind} {named}" if named else f"{op} {kind}"


def _proposal_summary(proposal: ChangeProposal) -> BundleProposalSummary:
    return BundleProposalSummary(
        id=proposal.id,
        status=getattr(proposal.status, "value", proposal.status),
        review_only=proposal.review_only,
        operations=[_operation_line(o) for o in proposal.operations],
    )


def _superseded(result: BundleImportResult) -> list[BundleSuperseded]:
    return [
        BundleSuperseded(
            proposal_id=s.proposal.id,
            title=s.proposal.title,
            operations=[
                BundleSupersededOperation(id=o.id, summary=_operation_line(o)) for o in s.operations
            ],
            closes_all=s.closes_all,
        )
        for s in result.supersedes
    ]


def _response(
    service: ProposalService, result: BundleImportResult, summary: bool = False
) -> BundleImportResponse:
    plan, proposal = result.plan, result.proposal
    return BundleImportResponse(
        source=plan.source,
        taxonomy_id=plan.taxonomy_id,
        taxonomy_created=result.taxonomy_created,
        dry_run=result.dry_run,
        operation_count=len(plan.operations),
        counts={
            kind: BundleKindCounts(
                created=c.created, updated=c.updated, deleted=c.deleted, unchanged=c.unchanged
            )
            for kind, c in plan.counts.items()
        },
        deletes=plan.deletes,
        supersedes=_superseded(result),
        proposal=(
            proposal_response(service, proposal, dry_run=result.dry_run)
            if proposal is not None and not summary
            else None
        ),
        proposal_summary=(
            _proposal_summary(proposal) if proposal is not None and summary else None
        ),
    )


@router.post(
    "/bundles",
    response_model=BundleImportResponse,
    responses={
        409: {"description": "The workspace changed while importing; import again"},
        422: {
            "description": (
                "The bundle is malformed, conflicts with the workspace, or its plan"
                " does not validate; nothing is stored"
            )
        },
    },
)
async def import_bundle(
    bundle: dict[str, Any] = Body(
        ...,
        description="A context-studio-bundle document (v3; v0 to v2 still import)",
    ),
    apply: bool = Query(False, description="Also apply every non-breaking operation"),
    dry_run: bool = Query(False, description="Plan and validate only; store nothing"),
    review_only: bool = Query(
        False,
        description="Keep the approval policy off the proposal: a person decides every"
        " operation. Not with `apply=true` (422)",
    ),
    summary: bool = Query(
        False,
        description="Answer with the counts, operation count, deletes and `proposal_summary`"
        " (the proposal's id, status, review_only and one line per operation) in place of"
        " the full proposal",
    ),
    file_name: str | None = Query(
        None, max_length=255, description="The file the bundle came from, for the rationale"
    ),
    dataset: str | None = Query(
        None,
        max_length=255,
        description="The dataset (identifier or id) to import the data into; defaults to the "
        "one the bundle's `dataset` names, else the taxonomy's only dataset",
    ),
    importer: BundleImportService = Depends(get_bundle_import_service),
    proposals: ProposalService = Depends(get_proposal_service),
) -> BundleImportResponse:
    """Plan a bundle and propose it; see the module docstring."""
    try:
        result = await run_sync_in_executor(
            importer.import_bundle,
            bundle,
            apply=apply,
            dry_run=dry_run,
            file_name=file_name,
            dataset=dataset,
            review_only=review_only,
        )
        return await run_sync_in_executor(_response, proposals, result, summary)
    except (IntegrityError, IdentifierConflictError, DuplicateEntityError) as exc:
        # Another import (or edit) wrote the same entity meanwhile: retry the import.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"The workspace changed while importing; import again. ({exc})",
        ) from exc
    except (BundleError, OntologyError, ValueError) as exc:
        # The bundle is malformed or conflicts with the workspace (a taxonomy title, say).
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)
        ) from exc
    except Exception as exc:
        # Proposal validation errors (422 with every error), state conflicts, the rest.
        raise _http_error(exc) from exc
