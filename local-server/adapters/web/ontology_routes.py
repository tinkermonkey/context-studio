"""
FastAPI routes for the Ontology bounded context.

This module implements all HTTP endpoints for CRUD operations on ontology entities:
- Taxonomies
- ConceptSchemes
- Classes
- Relationships
- PropertyDefinitions
- Individuals

Each endpoint is a thin adapter that:
1. Receives HTTP request + parsed Pydantic schema
2. Calls domain service with domain entities
3. Catches domain exceptions and maps to HTTP status codes
4. Returns response schema serialized as JSON

No business logic lives here—all validation and constraints are in the domain service.
Error handling translates domain exceptions to appropriate HTTP responses.
"""

from typing import Literal, Optional, cast

from fastapi import APIRouter, Depends, HTTPException, Query, status

from adapters.web.dependencies import get_ontology_service, get_proposal_service
from adapters.web.schemas.ontology import (
    AttributeDefinitionCreateRequest,
    AttributeDefinitionResponse,
    AttributeDefinitionUpdateRequest,
    ClassCountsResponse,
    ClassCreateRequest,
    ClassMoveRequest,
    ClassResponse,
    ClassUpdateRequest,
    ConceptSchemeCreateRequest,
    ConceptSchemeResponse,
    ConceptSchemeUpdateRequest,
    DataPropertyValueResponse,
    DatasetCreateRequest,
    DatasetDeletionResponse,
    DatasetResponse,
    IndividualClassListRequest,
    IndividualClassRequest,
    IndividualCreateRequest,
    IndividualResponse,
    IndividualUpdateRequest,
    ListResponse,
    PredicateResponse,
    PropertyDefinitionCreateRequest,
    PropertyDefinitionResponse,
    PropertyDefinitionUpdateRequest,
    PublishDiffStats,
    RelationshipCreateRequest,
    RelationshipResponse,
    SchemeCountsResponse,
    TaxonomyCreateRequest,
    TaxonomyPublishRequest,
    TaxonomyResponse,
    TaxonomyUpdateRequest,
)
from adapters.web.schemas.proposals import EntitySourceResponse
from domain.ontology.entities import Dataset, Taxonomy
from domain.ontology.exceptions import (
    CircularReferenceError,
    DuplicateEntityError,
    EntityInUseError,
    EntityNotFoundError,
    IdentifierConflictError,
    OntologyError,
)
from domain.ontology.services import OntologyService
from domain.ontology.value_objects import STRUCTURE_FIELDS
from domain.versioning.proposal_service import ProposalService
from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

router = APIRouter(prefix="/api", tags=["ontology"])

_logger = get_logger(__name__)


# ==================== Error Handler Utilities ====================


def _handle_domain_error(exc: Exception) -> tuple[int, str]:
    """
    Map domain exceptions to HTTP status codes and error messages.

    Args:
        exc: The domain exception

    Returns:
        Tuple of (status_code, error_message)
    """
    if isinstance(exc, EntityNotFoundError):
        return (status.HTTP_404_NOT_FOUND, str(exc))
    elif isinstance(exc, CircularReferenceError):
        return (status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    elif isinstance(exc, DuplicateEntityError):
        return (status.HTTP_409_CONFLICT, str(exc))
    elif isinstance(exc, IdentifierConflictError):
        return (status.HTTP_409_CONFLICT, str(exc))
    elif isinstance(exc, EntityInUseError):
        return (status.HTTP_409_CONFLICT, str(exc))
    elif isinstance(exc, OntologyError):
        return (status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))
    elif isinstance(exc, ValueError):
        return (status.HTTP_400_BAD_REQUEST, str(exc))
    else:
        # Log the original exception for unexpected errors
        _logger.error(f"Unexpected error in ontology endpoint: {exc}", exc_info=exc)
        return (status.HTTP_500_INTERNAL_SERVER_ERROR, "An unexpected error occurred")


# ==================== Taxonomy Endpoints ====================


@router.post("/taxonomies", response_model=TaxonomyResponse, status_code=status.HTTP_201_CREATED)
async def create_taxonomy(
    request: TaxonomyCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> TaxonomyResponse:
    """
    Create a new taxonomy.

    Args:
        request: TaxonomyCreateRequest with title and optional description
        service: OntologyService from dependency injection

    Returns:
        Created taxonomy as TaxonomyResponse

    Raises:
        HTTPException: 400 if title is empty, 409 if title already exists
    """
    try:
        taxonomy = await run_sync_in_executor(
            service.create_taxonomy,
            request.title,
            request.description,
            request.color,
            request.identifier,
            request.vision,
        )
        return TaxonomyResponse.model_validate(taxonomy)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# Maximum number of values accepted by an `ids` list filter.
MAX_ID_FILTER = 500


@router.get("/taxonomies", response_model=ListResponse[TaxonomyResponse])
async def list_taxonomies(
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    sort_by: Optional[str] = Query(
        None,
        pattern="^(title|created_at|last_modified)$",
        description="Field to sort by (title, created_at, last_modified)",
    ),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction"),
    q: Optional[str] = Query(None, description="Text search query on title"),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[TaxonomyResponse]:
    """
    Retrieve taxonomies with optional pagination, sorting, and text search.

    Args:
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        sort_by: Field to sort by (title, created_at, last_modified)
        sort_order: Sort direction (asc or desc, default asc)
        q: Text query for LIKE search on title
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing matching taxonomies
    """
    try:
        taxonomies = await run_sync_in_executor(
            service.list_taxonomies,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=q,
        )
        total = await run_sync_in_executor(service.count_taxonomies, query=q)
        return ListResponse(
            items=[TaxonomyResponse.model_validate(t) for t in taxonomies],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/taxonomies/{taxonomy_id}", response_model=TaxonomyResponse)
async def get_taxonomy(
    taxonomy_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> TaxonomyResponse:
    """
    Retrieve a taxonomy by ID.

    Args:
        taxonomy_id: The taxonomy ID
        service: OntologyService from dependency injection

    Returns:
        TaxonomyResponse

    Raises:
        HTTPException: 404 if taxonomy not found
    """
    try:
        taxonomy = await run_sync_in_executor(service.get_taxonomy, taxonomy_id)
        return TaxonomyResponse.model_validate(taxonomy)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/taxonomies/{taxonomy_id}/predicates", response_model=list[PredicateResponse])
async def list_taxonomy_predicates(
    taxonomy_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> list[PredicateResponse]:
    """
    The taxonomy's predicate catalog: the relation verbs its relationship types use.

    Raises:
        HTTPException: 404 if the taxonomy is not found
    """
    try:
        predicates = await run_sync_in_executor(service.list_predicates, taxonomy_id)
        return [PredicateResponse.model_validate(p) for p in predicates]
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/taxonomies/{taxonomy_id}/classes", response_model=list[ClassResponse])
async def list_taxonomy_classes(
    taxonomy_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> list[ClassResponse]:
    """
    Every class of the taxonomy, across its concept schemes, by title, in one request.

    Not paginated: a taxonomy's classes are its schema, a bounded set. Each class
    carries its scheme, description, derived flag and references; `embedding` is
    left out (null), since no reader of this list uses it and it dwarfs the rest.

    Raises:
        HTTPException: 404 if the taxonomy is not found
    """
    try:
        classes = await run_sync_in_executor(service.list_taxonomy_classes, taxonomy_id)
        return [
            ClassResponse.model_validate(c).model_copy(update={"embedding": None}) for c in classes
        ]
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/predicates", response_model=list[PredicateResponse])
async def list_predicates_by_ids(
    ids: list[str] = Query(
        ...,
        max_length=MAX_ID_FILTER,
        description=f"Predicate IDs (repeat the parameter; at most {MAX_ID_FILTER})",
    ),
    service: OntologyService = Depends(get_ontology_service),
) -> list[PredicateResponse]:
    """The predicates with these IDs, in any taxonomy; unknown IDs are left out."""

    def found() -> list[PredicateResponse]:
        predicates = []
        for predicate_id in dict.fromkeys(ids):
            try:
                predicates.append(
                    PredicateResponse.model_validate(service.get_predicate(predicate_id))
                )
            except EntityNotFoundError:
                continue
        return predicates

    return await run_sync_in_executor(found)


@router.put("/taxonomies/{taxonomy_id}", response_model=TaxonomyResponse)
async def update_taxonomy(
    taxonomy_id: str,
    request: TaxonomyUpdateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> TaxonomyResponse:
    """
    Update a taxonomy's title, summary (description), vision, and/or color, and
    whether it mirrors an external source (set by a person here; never an agent tool).

    Args:
        taxonomy_id: The taxonomy ID
        request: TaxonomyUpdateRequest with optional fields to update
        service: OntologyService from dependency injection

    Returns:
        Updated TaxonomyResponse

    Raises:
        HTTPException: 400 if invalid input, 404 if not found, 409 if title exists
    """

    def run() -> Taxonomy:
        taxonomy = service.update_taxonomy(
            taxonomy_id=taxonomy_id,
            title=request.title,
            description=request.description,
            color=request.color,
            vision=request.vision,
        )
        if request.mirrored is not None:
            taxonomy = service.set_taxonomy_mirrored(taxonomy_id, request.mirrored)
        return taxonomy

    try:
        taxonomy = await run_sync_in_executor(run)
        return TaxonomyResponse.model_validate(taxonomy)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/taxonomies/{taxonomy_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_taxonomy(
    taxonomy_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete a taxonomy.

    Args:
        taxonomy_id: The taxonomy ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found, 422 if it has concept schemes
    """
    try:
        await run_sync_in_executor(service.delete_taxonomy, taxonomy_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/taxonomies/{taxonomy_id}/scheme-counts", response_model=list[SchemeCountsResponse])
async def get_taxonomy_scheme_counts(
    taxonomy_id: str,
    dataset_id: Optional[str] = Query(
        None, description="Count only this dataset's individuals (all when omitted)"
    ),
    service: OntologyService = Depends(get_ontology_service),
) -> list[SchemeCountsResponse]:
    """
    Count the classes, individuals and property definitions of each scheme in a taxonomy.

    Args:
        taxonomy_id: The taxonomy ID
        service: OntologyService from dependency injection

    Returns:
        One entry per concept scheme in the taxonomy, ordered by scheme title

    Raises:
        HTTPException: 404 if the taxonomy is not found
    """
    try:
        counts = await run_sync_in_executor(service.get_scheme_counts, taxonomy_id, dataset_id)
        return [SchemeCountsResponse.model_validate(c) for c in counts]
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/taxonomies/{taxonomy_id}/publish-diff", response_model=PublishDiffStats)
async def get_publish_diff_stats(
    taxonomy_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> PublishDiffStats:
    """
    Get diff statistics for publishing a taxonomy.

    Args:
        taxonomy_id: The taxonomy ID
        service: OntologyService from dependency injection

    Returns:
        PublishDiffStats with counts of added, modified, and removed classes

    Raises:
        HTTPException: 404 if not found
    """
    try:
        stats = await run_sync_in_executor(service.get_publish_diff_stats, taxonomy_id)
        return PublishDiffStats(**stats)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.post("/taxonomies/{taxonomy_id}/publish", response_model=TaxonomyResponse)
async def publish_taxonomy(
    taxonomy_id: str,
    request: TaxonomyPublishRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> TaxonomyResponse:
    """
    Publish a taxonomy, transitioning status from draft to published.

    Args:
        taxonomy_id: The taxonomy ID
        request: TaxonomyPublishRequest with commit message
        service: OntologyService from dependency injection

    Returns:
        Updated TaxonomyResponse with status=published

    Raises:
        HTTPException: 404 if not found
    """
    try:
        taxonomy = await run_sync_in_executor(
            service.publish_taxonomy, taxonomy_id, request.commit_message
        )
        return TaxonomyResponse.model_validate(taxonomy)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== ConceptScheme Endpoints ====================


@router.post(
    "/taxonomies/{taxonomy_id}/schemes",
    response_model=ConceptSchemeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_concept_scheme(
    taxonomy_id: str,
    request: ConceptSchemeCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> ConceptSchemeResponse:
    """
    Create a new concept scheme within a taxonomy.

    Args:
        taxonomy_id: The parent taxonomy ID
        request: ConceptSchemeCreateRequest with title and optional description
        service: OntologyService from dependency injection

    Returns:
        Created ConceptSchemeResponse

    Raises:
        HTTPException: 400 if invalid, 404 if taxonomy not found, 409 if title exists
    """
    try:
        scheme = await run_sync_in_executor(
            service.create_scheme,
            taxonomy_id=taxonomy_id,
            title=request.title,
            description=request.description,
            color=None,
            identifier=request.identifier,
        )
        return ConceptSchemeResponse.model_validate(scheme)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/schemes", response_model=ListResponse[ConceptSchemeResponse])
async def list_concept_schemes(
    taxonomy_id: Optional[str] = Query(None, description="Optional taxonomy ID to filter by"),
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    sort_by: Optional[str] = Query(
        None,
        pattern="^(title|created_at|last_modified)$",
        description="Field to sort by (title, created_at, last_modified)",
    ),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction"),
    q: Optional[str] = Query(None, description="Text search query on title"),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[ConceptSchemeResponse]:
    """
    Retrieve concept schemes with optional filtering, pagination, sorting, and text search.

    Args:
        taxonomy_id: Optional taxonomy ID to filter by
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        sort_by: Field to sort by (title, created_at, last_modified)
        sort_order: Sort direction (asc or desc, default asc)
        q: Text query for LIKE search on title
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing matching concept schemes
    """
    try:
        schemes = await run_sync_in_executor(
            service.list_concept_schemes,
            taxonomy_id=taxonomy_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=q,
        )
        total = await run_sync_in_executor(
            service.count_concept_schemes, taxonomy_id=taxonomy_id, query=q
        )
        return ListResponse(
            items=[ConceptSchemeResponse.model_validate(s) for s in schemes],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/schemes/{scheme_id}/class-counts", response_model=list[ClassCountsResponse])
async def get_scheme_class_counts(
    scheme_id: str,
    dataset_id: Optional[str] = Query(
        None, description="Count only this dataset's individuals and relationships"
    ),
    service: OntologyService = Depends(get_ontology_service),
) -> list[ClassCountsResponse]:
    """
    Count the individuals, domain property definitions and outgoing relationships per class.

    Args:
        scheme_id: The concept scheme ID
        service: OntologyService from dependency injection

    Returns:
        One entry per class in the scheme, ordered by class title

    Raises:
        HTTPException: 404 if the scheme is not found
    """
    try:
        counts = await run_sync_in_executor(service.get_class_counts, scheme_id, dataset_id)
        return [ClassCountsResponse.model_validate(c) for c in counts]
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/schemes/{scheme_id}", response_model=ConceptSchemeResponse)
async def get_concept_scheme(
    scheme_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> ConceptSchemeResponse:
    """
    Retrieve a concept scheme by ID.

    Args:
        scheme_id: The concept scheme ID
        service: OntologyService from dependency injection

    Returns:
        ConceptSchemeResponse

    Raises:
        HTTPException: 404 if not found
    """
    try:
        scheme = service.get_concept_scheme(scheme_id)
        return ConceptSchemeResponse.model_validate(scheme)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.put("/schemes/{scheme_id}", response_model=ConceptSchemeResponse)
async def update_concept_scheme(
    scheme_id: str,
    request: ConceptSchemeUpdateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> ConceptSchemeResponse:
    """
    Update a concept scheme's title, description, color, and/or taxonomy assignment.

    Args:
        scheme_id: The concept scheme ID
        request: ConceptSchemeUpdateRequest with optional fields to update
        service: OntologyService from dependency injection

    Returns:
        Updated ConceptSchemeResponse

    Raises:
        HTTPException: 400 if invalid, 404 if not found, 409 if title exists
    """
    try:
        scheme = service.update_concept_scheme(
            concept_scheme_id=scheme_id,
            title=request.title,
            description=request.description,
            color=request.color,
            taxonomy_id=request.taxonomy_id,
        )
        return ConceptSchemeResponse.model_validate(scheme)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/schemes/{scheme_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_concept_scheme(
    scheme_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete a concept scheme.

    Args:
        scheme_id: The concept scheme ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found, 422 if it has classes
    """
    try:
        service.delete_scheme(scheme_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== Class Endpoints ====================


@router.post(
    "/schemes/{scheme_id}/classes",
    response_model=ClassResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_class(
    scheme_id: str,
    request: ClassCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> ClassResponse:
    """
    Create a new class within a concept scheme.

    Args:
        scheme_id: The parent concept scheme ID
        request: ClassCreateRequest with title and optional description/parent
        service: OntologyService from dependency injection

    Returns:
        Created ClassResponse

    Raises:
        HTTPException: 400 if invalid, 404 if scheme/parent not found, 409 if title exists
    """
    try:
        cls = service.create_class(
            concept_scheme_id=scheme_id,
            title=request.title,
            description=request.description,
            color=None,
            parent_class_id=request.parent_class_id,
            identifier=request.identifier,
            **request.definition_kwargs(),
        )
        return ClassResponse.model_validate(cls)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/classes", response_model=ListResponse[ClassResponse])
async def list_classes(
    concept_scheme_id: Optional[str] = Query(
        None, description="Optional concept scheme ID to filter by"
    ),
    parent_class_id: Optional[str] = Query(
        None, description="Optional parent class ID to filter by"
    ),
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    sort_by: Optional[str] = Query(
        None,
        pattern="^(title|created_at|last_modified)$",
        description="Field to sort by (title, created_at, last_modified)",
    ),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction"),
    q: Optional[str] = Query(
        None,
        max_length=200,
        description="Case-insensitive text search on title or identifier",
    ),
    ids: Optional[list[str]] = Query(
        None,
        max_length=MAX_ID_FILTER,
        description=f"Restrict results to these IDs (repeat the parameter; at most {MAX_ID_FILTER})",
    ),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[ClassResponse]:
    """
    Retrieve classes with optional filtering, sorting, text search and pagination.

    Args:
        concept_scheme_id: Optional concept scheme ID to filter by
        parent_class_id: Optional parent class ID to filter by
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        sort_by: Field to sort by (title, created_at, last_modified)
        sort_order: Sort direction (asc or desc, default asc)
        q: Case-insensitive text search on title or identifier
        ids: Restrict results to these class IDs
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing matching classes; total counts every match
    """
    try:
        classes = service.list_classes(
            concept_scheme_id=concept_scheme_id,
            parent_class_id=parent_class_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=cast(
                Literal["asc", "desc"], sort_order
            ),  # the Query pattern allows only these
            query=q,
            ids=ids,
        )
        total = service.count_classes(
            concept_scheme_id=concept_scheme_id,
            parent_class_id=parent_class_id,
            query=q,
            ids=ids,
        )
        return ListResponse(
            items=[ClassResponse.model_validate(c) for c in classes],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/classes/{class_id}", response_model=ClassResponse)
async def get_class(
    class_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> ClassResponse:
    """
    Retrieve a class by ID.

    Args:
        class_id: The class ID
        service: OntologyService from dependency injection

    Returns:
        ClassResponse

    Raises:
        HTTPException: 404 if not found
    """
    try:
        cls = service.get_class(class_id)
        return ClassResponse.model_validate(cls)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/classes/{class_id}/sources", response_model=list[EntitySourceResponse])
async def get_class_sources(
    class_id: str,
    service: OntologyService = Depends(get_ontology_service),
    proposals: ProposalService = Depends(get_proposal_service),
) -> list[EntitySourceResponse]:
    """
    The source passages a class was proposed from (its provenance), oldest
    first: one per passage of each applied proposal operation that created or
    changed it, written when it applied.

    Raises:
        HTTPException: 404 if the class does not exist
    """

    def run() -> list[EntitySourceResponse]:
        service.get_class(class_id)
        return [EntitySourceResponse.model_validate(s) for s in proposals.sources_of(class_id)]

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.put("/classes/{class_id}", response_model=ClassResponse)
async def update_class(
    class_id: str,
    request: ClassUpdateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> ClassResponse:
    """
    Update a class's title and/or description.

    Args:
        class_id: The class ID
        request: ClassUpdateRequest with optional fields to update
        service: OntologyService from dependency injection

    Returns:
        Updated ClassResponse

    Raises:
        HTTPException: 400 if invalid, 404 if not found, 409 if title exists
    """
    try:
        cls = service.update_class(
            class_id=class_id,
            title=request.title,
            description=request.description,
            color=request.color,
            **request.definition_kwargs(),
        )
        return ClassResponse.model_validate(cls)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.post("/classes/{class_id}/move", response_model=ClassResponse)
async def move_class(
    class_id: str,
    request: ClassMoveRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> ClassResponse:
    """
    Move a class to a different concept scheme.

    Args:
        class_id: The class ID
        request: ClassMoveRequest with target_scheme_id
        service: OntologyService from dependency injection

    Returns:
        Updated ClassResponse with new concept_scheme_id

    Raises:
        HTTPException: 400 if invalid, 404 if not found
    """
    try:
        # Use the service method to move the class to a different scheme
        cls = await run_sync_in_executor(
            service.move_class_to_scheme,
            class_id,
            request.target_scheme_id,
        )
        return ClassResponse.model_validate(cls)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/classes/{class_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_class(
    class_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete a class.

    Args:
        class_id: The class ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found, 422 if it has subclasses or individuals
    """
    try:
        service.delete_class(class_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== Relationship Endpoints ====================


@router.post(
    "/relationships",
    response_model=RelationshipResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_relationship(
    request: RelationshipCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> RelationshipResponse:
    """
    Create a new typed relationship between two entities.

    Args:
        request: RelationshipCreateRequest with source, target, and relationship_type
        service: OntologyService from dependency injection

    Returns:
        Created RelationshipResponse

    Raises:
        HTTPException: 400 if invalid (self-loop), 404 if entities not found, 409 if duplicate
    """
    try:
        if request.attributes:
            # Refused before the type is created: a new type allows no attributes.
            service.check_relationship_attributes(request.relationship_type, request.attributes)
        # Get or create the property definition based on relationship_type
        prop_def = service.get_or_create_property_definition_by_identifier(
            identifier=request.relationship_type,
            title=request.relationship_type.replace("_", " ").title(),
        )

        relationship = service.create_relationship(
            source_id=request.source_id,
            target_id=request.target_id,
            property_definition_id=prop_def.id,
            attributes=request.attributes,
        )
        return RelationshipResponse.model_validate(relationship)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/relationships", response_model=ListResponse[RelationshipResponse])
async def list_relationships(
    source_id: Optional[str] = Query(None, description="Optional source entity ID to filter by"),
    target_id: Optional[str] = Query(None, description="Optional target entity ID to filter by"),
    property_id: Optional[str] = Query(
        None, description="Optional property definition ID to filter by"
    ),
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    sort_by: Optional[str] = Query(
        None, pattern="^created_at$", description="Field to sort by (created_at)"
    ),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction"),
    q: Optional[str] = Query(
        None,
        max_length=200,
        description=(
            "Case-insensitive text search on the source title, target title, "
            "or property definition title/identifier"
        ),
    ),
    dataset_id: Optional[str] = Query(
        None, description="Optional dataset ID to filter by (the source individual's)"
    ),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[RelationshipResponse]:
    """
    Retrieve relationships with optional filtering, pagination, and sorting.

    Args:
        source_id: Optional source entity ID to filter by
        target_id: Optional target entity ID to filter by
        property_id: Optional property definition ID to filter by
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        sort_by: Field to sort by (created_at)
        sort_order: Sort direction (asc or desc, default asc)
        q: Text search on source/target title or property title/identifier
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing matching relationships
    """
    try:
        relationships = await run_sync_in_executor(
            service.list_relationships,
            source_id=source_id,
            target_id=target_id,
            property_id=property_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=q,
            dataset_id=dataset_id,
        )
        total = await run_sync_in_executor(
            service.count_relationships,
            source_id=source_id,
            target_id=target_id,
            property_id=property_id,
            query=q,
            dataset_id=dataset_id,
        )
        return ListResponse(
            items=[RelationshipResponse.model_validate(r) for r in relationships],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/relationships/{relationship_id}", response_model=RelationshipResponse)
async def get_relationship(
    relationship_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> RelationshipResponse:
    """
    Retrieve a relationship by ID.

    Args:
        relationship_id: The relationship ID
        service: OntologyService from dependency injection

    Returns:
        RelationshipResponse

    Raises:
        HTTPException: 404 if not found
    """
    try:
        relationship = service.get_relationship(relationship_id)
        return RelationshipResponse.model_validate(relationship)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/relationships/{relationship_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_relationship(
    relationship_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete a relationship.

    Args:
        relationship_id: The relationship ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found
    """
    try:
        service.delete_relationship(relationship_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/relationships/{relationship_id}/sources", response_model=list[EntitySourceResponse])
async def get_relationship_sources(
    relationship_id: str,
    service: OntologyService = Depends(get_ontology_service),
    proposals: ProposalService = Depends(get_proposal_service),
) -> list[EntitySourceResponse]:
    """
    The source passages a relationship was extracted from (its provenance),
    oldest first: one per passage of each applied proposal operation that
    created it, written when it applied.

    Raises:
        HTTPException: 404 if the relationship does not exist
    """

    def run() -> list[EntitySourceResponse]:
        service.get_relationship(relationship_id)
        return [
            EntitySourceResponse.model_validate(s) for s in proposals.sources_of(relationship_id)
        ]

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== PropertyDefinition Endpoints ====================


@router.post(
    "/properties",
    response_model=PropertyDefinitionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_property_definition(
    request: PropertyDefinitionCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> PropertyDefinitionResponse:
    """
    Create a new property definition (relationship type).

    Args:
        request: PropertyDefinitionCreateRequest with identifier and title
        service: OntologyService from dependency injection

    Returns:
        Created PropertyDefinitionResponse

    Raises:
        HTTPException: 400 if invalid, 409 if identifier or title exists
    """
    try:
        prop_def = service.create_property_definition(
            identifier=request.identifier,
            title=request.title,
            description=request.description,
            canonical_predicate=request.canonical_predicate,
            domain_class_id=request.domain_class_id,
            range_class_id=request.range_class_id,
            create_missing_predicate=True,
            min_per_source=request.min_per_source or 0,
            max_per_source=request.max_per_source,
            max_per_target=request.max_per_target,
            hierarchy=bool(request.hierarchy),
            symmetric=bool(request.symmetric),
        )
        return PropertyDefinitionResponse.model_validate(prop_def)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/properties", response_model=ListResponse[PropertyDefinitionResponse])
async def list_property_definitions(
    is_relevant: Optional[bool] = Query(
        None, description="Optional filter for relevant properties"
    ),
    domain_class_id: Optional[str] = Query(
        None, description="Only property definitions with this class as domain"
    ),
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    sort_by: Optional[str] = Query(
        None,
        pattern="^(title|created_at|last_modified)$",
        description="Field to sort by (title, created_at, last_modified)",
    ),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction"),
    q: Optional[str] = Query(
        None,
        max_length=200,
        description="Case-insensitive text search on title or identifier",
    ),
    ids: Optional[list[str]] = Query(
        None,
        max_length=MAX_ID_FILTER,
        description=f"Restrict results to these IDs (repeat the parameter; at most {MAX_ID_FILTER})",
    ),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[PropertyDefinitionResponse]:
    """
    Retrieve property definitions with optional filtering, pagination, sorting, and text search.

    Args:
        is_relevant: Optional filter for relevant properties
        domain_class_id: Optional domain class ID to filter by
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        sort_by: Field to sort by (title, created_at, last_modified)
        sort_order: Sort direction (asc or desc, default asc)
        q: Case-insensitive text search on title or identifier
        ids: Restrict results to these property definition IDs
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing property definitions
    """
    try:
        properties = await run_sync_in_executor(
            service.list_property_definitions,
            is_relevant=is_relevant,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=q,
            ids=ids,
            domain_class_id=domain_class_id,
        )
        total = await run_sync_in_executor(
            service.count_property_definitions,
            is_relevant=is_relevant,
            query=q,
            ids=ids,
            domain_class_id=domain_class_id,
        )
        return ListResponse(
            items=[PropertyDefinitionResponse.model_validate(p) for p in properties],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/properties/{property_id}", response_model=PropertyDefinitionResponse)
async def get_property_definition(
    property_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> PropertyDefinitionResponse:
    """
    Retrieve a property definition by ID.

    Args:
        property_id: The property definition ID
        service: OntologyService from dependency injection

    Returns:
        PropertyDefinitionResponse

    Raises:
        HTTPException: 404 if not found
    """
    try:
        prop_def = service.get_property_definition(property_id)
        return PropertyDefinitionResponse.model_validate(prop_def)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.put("/properties/{property_id}", response_model=PropertyDefinitionResponse)
async def update_property_definition(
    property_id: str,
    request: PropertyDefinitionUpdateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> PropertyDefinitionResponse:
    """
    Update a property definition's title, description, and/or is_relevant flag.

    Note: identifier cannot be changed after creation.

    Args:
        property_id: The property definition ID
        request: PropertyDefinitionUpdateRequest with optional fields to update
        service: OntologyService from dependency injection

    Returns:
        Updated PropertyDefinitionResponse

    Raises:
        HTTPException: 400 if invalid, 404 if not found
    """
    try:
        prop_def = service.update_property_definition(
            property_id=property_id,
            title=request.title,
            description=request.description,
            canonical_predicate=request.canonical_predicate,
            update_canonical_predicate="canonical_predicate" in request.model_fields_set,
            is_relevant=request.is_relevant,
            update_is_relevant="is_relevant" in request.model_fields_set,
            create_missing_predicate=True,
            structure={
                name: getattr(request, name)
                for name in STRUCTURE_FIELDS
                if name in request.model_fields_set
                and (getattr(request, name) is not None or name.startswith("max_"))
            },
        )
        return PropertyDefinitionResponse.model_validate(prop_def)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get(
    "/properties/{property_id}/attributes", response_model=list[AttributeDefinitionResponse]
)
async def list_edge_attributes(
    property_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> list[AttributeDefinitionResponse]:
    """
    The relationship type's edge attributes: the values its relationships may
    carry, each with a datatype, allowed values, required and a default.

    Raises:
        HTTPException: 404 if the relationship type is not found
    """
    try:
        await run_sync_in_executor(service.get_property_definition, property_id)
        attributes = await run_sync_in_executor(
            service.list_attribute_definitions, property_definition_id=property_id, limit=None
        )
        return [AttributeDefinitionResponse.model_validate(a) for a in attributes]
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/properties/{property_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_property_definition(
    property_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete a property definition.

    Args:
        property_id: The property definition ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found, 409 if property is in use by relationships
    """
    try:
        service.delete_property_definition(property_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== AttributeDefinition Endpoints ====================


@router.post(
    "/classes/{class_id}/attribute-definitions",
    response_model=AttributeDefinitionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_attribute_definition(
    class_id: str,
    request: AttributeDefinitionCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> AttributeDefinitionResponse:
    """
    Create a new attribute definition scoped to a class.

    Args:
        class_id: The ID of the parent class
        request: AttributeDefinitionCreateRequest with identifier, title, and datatype
        service: OntologyService from dependency injection

    Returns:
        Created AttributeDefinitionResponse

    Raises:
        HTTPException: 400 if invalid, 404 if class not found, 409 if identifier exists in class
    """
    try:
        attr_def = service.create_attribute_definition(
            class_id=class_id,
            identifier=request.identifier,
            title=request.title,
            datatype=request.datatype,
            description=request.description,
            is_required=request.is_required,
            allowed_values=request.allowed_values,
            default_value=request.default_value,
            sort_order=request.sort_order,
        )
        return AttributeDefinitionResponse.model_validate(attr_def)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get(
    "/classes/{class_id}/attribute-definitions",
    response_model=ListResponse[AttributeDefinitionResponse],
)
async def list_class_attribute_definitions(
    class_id: str,
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[AttributeDefinitionResponse]:
    """
    Retrieve attribute definitions for a class with pagination.

    Args:
        class_id: The ID of the class
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing attribute definitions for the class

    Raises:
        HTTPException: 404 if class not found
    """
    try:
        # First verify the class exists
        await run_sync_in_executor(service.get_class, class_id)

        attr_defs = await run_sync_in_executor(
            service.list_attribute_definitions,
            class_id=class_id,
            limit=limit,
            offset=offset,
        )
        total = await run_sync_in_executor(
            service.count_attribute_definitions,
            class_id=class_id,
        )
        return ListResponse(
            items=[AttributeDefinitionResponse.model_validate(a) for a in attr_defs],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get(
    "/attribute-definitions/{attribute_definition_id}",
    response_model=AttributeDefinitionResponse,
)
async def get_attribute_definition(
    attribute_definition_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> AttributeDefinitionResponse:
    """
    Retrieve an attribute definition by ID.

    Args:
        attribute_definition_id: The attribute definition ID
        service: OntologyService from dependency injection

    Returns:
        AttributeDefinitionResponse

    Raises:
        HTTPException: 404 if not found
    """
    try:
        attr_def = service.get_attribute_definition(attribute_definition_id)
        return AttributeDefinitionResponse.model_validate(attr_def)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.put(
    "/attribute-definitions/{attribute_definition_id}",
    response_model=AttributeDefinitionResponse,
)
async def update_attribute_definition(
    attribute_definition_id: str,
    request: AttributeDefinitionUpdateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> AttributeDefinitionResponse:
    """
    Update an attribute definition (partial update).

    Args:
        attribute_definition_id: The attribute definition ID
        request: AttributeDefinitionUpdateRequest with optional fields to update
        service: OntologyService from dependency injection

    Returns:
        Updated AttributeDefinitionResponse

    Raises:
        HTTPException: 400 if invalid, 404 if not found
    """
    try:
        attr_def = service.update_attribute_definition(
            attribute_definition_id=attribute_definition_id,
            title=request.title,
            description=request.description,
            datatype=request.datatype,
            is_required=request.is_required,
            allowed_values=request.allowed_values,
            default_value=request.default_value,
            sort_order=request.sort_order,
        )
        return AttributeDefinitionResponse.model_validate(attr_def)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete(
    "/attribute-definitions/{attribute_definition_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_attribute_definition(
    attribute_definition_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete an attribute definition.

    Args:
        attribute_definition_id: The attribute definition ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found
    """
    try:
        service.delete_attribute_definition(attribute_definition_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== Individual Endpoints ====================


@router.post(
    "/individuals",
    response_model=IndividualResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_individual(
    request: IndividualCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> IndividualResponse:
    """
    Create a new individual instance of one or more classes.

    Args:
        request: IndividualCreateRequest with class_ids and title
        service: OntologyService from dependency injection

    Returns:
        Created IndividualResponse

    Raises:
        HTTPException: 400 if invalid or invariant violated, 404 if class not found, 409 if title
        exists
    """
    try:
        individual = await run_sync_in_executor(
            service.create_individual,
            request.class_ids,
            request.title,
            request.description,
            dataset_id=request.dataset_id,
        )
        return IndividualResponse.model_validate(individual)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/individuals", response_model=ListResponse[IndividualResponse])
async def list_individuals(
    class_id: Optional[str] = Query(None, description="Optional class ID to filter by"),
    limit: int = Query(100, ge=1, le=5000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    sort_by: Optional[str] = Query(
        None,
        pattern="^(title|created_at|last_modified)$",
        description="Field to sort by (title, created_at, last_modified)",
    ),
    sort_order: str = Query("asc", pattern="^(asc|desc)$", description="Sort direction"),
    q: Optional[str] = Query(
        None,
        max_length=200,
        description="Case-insensitive text search on title or identifier",
    ),
    ids: Optional[list[str]] = Query(
        None,
        max_length=MAX_ID_FILTER,
        description=f"Restrict results to these IDs (repeat the parameter; at most {MAX_ID_FILTER})",
    ),
    dataset_id: Optional[str] = Query(None, description="Optional dataset ID to filter by"),
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[IndividualResponse]:
    """
    Retrieve individuals with optional filtering, sorting, text search and pagination.

    Args:
        class_id: Optional class ID to filter by (returns Individuals having this Class as a parent)
        limit: Maximum number of results (1-5000, default 100)
        offset: Number of results to skip (default 0)
        sort_by: Field to sort by (title, created_at, last_modified)
        sort_order: Sort direction (asc or desc, default asc)
        q: Case-insensitive text search on title or identifier
        ids: Restrict results to these individual IDs
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing matching individuals; total counts every match
    """
    try:
        individuals = await run_sync_in_executor(
            service.list_individuals,
            class_id=class_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=q,
            ids=ids,
            dataset_id=dataset_id,
        )
        total = await run_sync_in_executor(
            service.count_individuals,
            class_id=class_id,
            query=q,
            ids=ids,
            dataset_id=dataset_id,
        )
        return ListResponse(
            items=[IndividualResponse.model_validate(i) for i in individuals],
            total=total,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/individuals/{individual_id}", response_model=IndividualResponse)
async def get_individual(
    individual_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> IndividualResponse:
    """
    Retrieve an individual by ID.

    Args:
        individual_id: The individual ID
        service: OntologyService from dependency injection

    Returns:
        IndividualResponse

    Raises:
        HTTPException: 404 if not found
    """
    try:
        individual = await run_sync_in_executor(service.get_individual, individual_id)
        return IndividualResponse.model_validate(individual)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get("/individuals/{individual_id}/sources", response_model=list[EntitySourceResponse])
async def get_individual_sources(
    individual_id: str,
    service: OntologyService = Depends(get_ontology_service),
    proposals: ProposalService = Depends(get_proposal_service),
) -> list[EntitySourceResponse]:
    """
    The source passages an individual was extracted from (its provenance),
    oldest first: one per passage of each applied proposal operation that
    created or changed it, or chose it as a near match ("use existing").

    Raises:
        HTTPException: 404 if the individual does not exist
    """

    def run() -> list[EntitySourceResponse]:
        service.get_individual(individual_id)
        return [EntitySourceResponse.model_validate(s) for s in proposals.sources_of(individual_id)]

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.put("/individuals/{individual_id}", response_model=IndividualResponse)
async def update_individual(
    individual_id: str,
    request: IndividualUpdateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> IndividualResponse:
    """
    Update an individual's title, description and/or alternative labels.

    Note: class membership changes use dedicated endpoints; this endpoint is for data updates only.

    Args:
        individual_id: The individual ID
        request: IndividualUpdateRequest with optional fields to update
        service: OntologyService from dependency injection

    Returns:
        Updated IndividualResponse

    Raises:
        HTTPException: 400 if invalid, 404 if not found, 409 if title exists
    """
    try:
        individual = await run_sync_in_executor(
            service.update_individual,
            individual_id,
            request.title,
            request.description,
            alternative_labels=request.alternative_labels,
        )
        return IndividualResponse.model_validate(individual)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/individuals/{individual_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_individual(
    individual_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Delete an individual.

    Args:
        individual_id: The individual ID
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 404 if not found
    """
    try:
        await run_sync_in_executor(service.delete_individual, individual_id)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.post(
    "/individuals/{individual_id}/classes",
    response_model=IndividualResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_parent_class_to_individual(
    individual_id: str,
    request: IndividualClassRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> IndividualResponse:
    """
    Add a parent class to an individual (appended to the end of the class list).

    Args:
        individual_id: The individual ID
        request: IndividualClassRequest with class_id to add
        service: OntologyService from dependency injection

    Returns:
        Updated IndividualResponse

    Raises:
        HTTPException: 400 if class already a parent, 404 if individual or class not found
    """
    try:
        individual = await run_sync_in_executor(
            service.add_class_to_individual,
            individual_id,
            request.class_id,
        )
        return IndividualResponse.model_validate(individual)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete(
    "/individuals/{individual_id}/classes/{class_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_parent_class_from_individual(
    individual_id: str,
    class_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> None:
    """
    Remove a parent class from an individual.

    Args:
        individual_id: The individual ID
        class_id: The class ID to remove
        service: OntologyService from dependency injection

    Raises:
        HTTPException: 400 if class not a parent or is last parent, 404 if individual not found
    """
    try:
        await run_sync_in_executor(
            service.remove_class_from_individual,
            individual_id,
            class_id,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.put("/individuals/{individual_id}/classes", response_model=IndividualResponse)
async def reorder_individual_classes(
    individual_id: str,
    request: IndividualClassListRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> IndividualResponse:
    """
    Reorder or replace the full ordered class list for an individual.

    The order matters for property attribute inheritance: when two parent Classes
    declare a property with the same name but conflicting type/constraints, the
    first parent (by class membership order) wins.

    Args:
        individual_id: The individual ID
        request: IndividualClassListRequest with ordered class_ids (full replacement)
        service: OntologyService from dependency injection

    Returns:
        Updated IndividualResponse

    Raises:
        HTTPException: 404 if individual not found, 422 if class list is invalid
    """
    try:
        individual = await run_sync_in_executor(
            service.reorder_individual_classes,
            individual_id,
            request.class_ids,
        )
        return IndividualResponse.model_validate(individual)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.get(
    "/individuals/{individual_id}/inherited-properties",
    response_model=ListResponse[DataPropertyValueResponse],
)
async def get_individual_inherited_properties(
    individual_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> ListResponse[DataPropertyValueResponse]:
    """
    Get the deduplicated property attribute list for an individual.

    Returns the superset of data_properties declared on all parent Classes,
    with first-class-wins precedence on name collisions: when two parent Classes
    declare a property with the same name but conflicting type/constraints,
    the property from the first parent (by class membership order) wins.

    Args:
        individual_id: The individual ID
        service: OntologyService from dependency injection

    Returns:
        ListResponse containing deduplicated properties

    Raises:
        HTTPException: 404 if individual not found
    """
    try:
        properties = await run_sync_in_executor(
            service.get_individual_properties,
            individual_id,
        )
        return ListResponse(
            items=[DataPropertyValueResponse.model_validate(p) for p in properties],
            total=len(properties),
            limit=1000,
            offset=0,
        )
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


# ==================== Dataset Endpoints ====================


def _dataset_response(service: OntologyService, dataset: Dataset) -> DatasetResponse:
    return DatasetResponse(
        id=dataset.id,
        taxonomy_id=dataset.taxonomy_id,
        identifier=dataset.identifier,
        title=dataset.title,
        yields_to_schema=dataset.yields_to_schema,
        individual_count=service.count_individuals(dataset_id=dataset.id),
        relationship_count=service.count_relationships(dataset_id=dataset.id),
        created_at=dataset.created_at,
        last_modified=dataset.last_modified,
    )


@router.get("/datasets", response_model=list[DatasetResponse])
async def list_datasets(
    taxonomy_id: Optional[str] = Query(None, description="Optional taxonomy ID to filter by"),
    service: OntologyService = Depends(get_ontology_service),
) -> list[DatasetResponse]:
    """
    List datasets (named bodies of data over a taxonomy's schema), by title, with their size.

    Args:
        taxonomy_id: Optional taxonomy ID to filter by
        service: OntologyService from dependency injection

    Returns:
        The datasets, each with its individual and relationship counts
    """

    def run() -> list[DatasetResponse]:
        return [_dataset_response(service, d) for d in service.list_datasets(taxonomy_id)]

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.post("/datasets", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    request: DatasetCreateRequest,
    service: OntologyService = Depends(get_ontology_service),
) -> DatasetResponse:
    """
    Create a dataset over a taxonomy's schema. A direct action, not a proposal.

    Args:
        request: The taxonomy, identifier and title
        service: OntologyService from dependency injection

    Returns:
        The created dataset

    Raises:
        HTTPException: 404 if the taxonomy is not found, 409 if the taxonomy already has a
        dataset with this identifier, 400 if the identifier or title is invalid
    """

    def run() -> DatasetResponse:
        dataset = service.create_dataset(request.taxonomy_id, request.identifier, request.title)
        return _dataset_response(service, dataset)

    try:
        return await run_sync_in_executor(run)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)


@router.delete("/datasets/{dataset_id}", response_model=DatasetDeletionResponse)
async def delete_dataset(
    dataset_id: str,
    service: OntologyService = Depends(get_ontology_service),
) -> DatasetDeletionResponse:
    """
    Delete a dataset with its individuals and their relationships. A direct action, not a
    proposal: each individual and relationship removed is recorded as a change event.

    Args:
        dataset_id: The dataset to delete
        service: OntologyService from dependency injection

    Returns:
        What was removed

    Raises:
        HTTPException: 404 if the dataset is not found
    """
    try:
        deletion = await run_sync_in_executor(service.delete_dataset, dataset_id)
        return DatasetDeletionResponse.model_validate(deletion)
    except Exception as exc:
        status_code, message = _handle_domain_error(exc)
        raise HTTPException(status_code=status_code, detail=message)
