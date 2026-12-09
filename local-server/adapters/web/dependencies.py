"""
FastAPI dependency injection wiring.

Dependency functions extract services from the FastAPI app state and inject them
into route handlers. This pattern keeps services accessible while maintaining clean
separation between layers.

Database session management:
- get_local_db_session(): Creates and closes a per-request session for local.db
- get_operations_db_session(): Creates and closes a per-request session for operations.db

Service dependencies:
- get_ontology_service()
- get_graph_service()
- get_extraction_service()
- get_reference_sources()
- etc.

Usage in route handlers:

    @router.post("/classes")
    async def create_class(
        request: ClassCreateRequest,
        service: OntologyService = Depends(get_ontology_service),
    ) -> ClassResponse:
        # service is now injected from app.state
        pass
"""

from collections.abc import AsyncGenerator
from typing import Optional, cast

from fastapi import HTTPException, Request, status
from sqlalchemy.orm import Session

from adapters.mcp.server import McpConnection, is_loopback_host
from adapters.persistence.sqlite.connection import DatabaseManager
from config import url_origin
from domain.admin.demo_dataset_service import LoadDemoDataset
from domain.admin.services import AdminService
from domain.advocacy.opinions import OpinionService
from domain.advocacy.services import AdvocateService
from domain.chat.services import ChatService
from domain.decision.ports import DecisionModels
from domain.extraction.ports import ReferenceSource
from domain.extraction.services import ExtractionService
from domain.extraction.sources import SourceService
from domain.graph.services import GraphAnalysisService
from domain.interchange.ports import BatchRunRepository
from domain.litmus.measurement import LitmusMeasurement
from domain.litmus.services import LitmusService
from domain.mapping.ports import MappingRepository
from domain.mapping.services import MappingService
from domain.ontology.ports import OntologyRepository
from domain.ontology.services import OntologyService
from domain.pipelines.claim_triage.categories import ClaimTriageCategories
from domain.pipelines.proposal_comparison import ProposalComparisonService
from domain.pipelines.from_scratch import FromScratchReviewService
from domain.pipelines.review_value import ReviewValueService
from domain.versioning.approval_policy import ApprovalPolicyService
from domain.versioning.bundle_import import BundleImportService
from domain.versioning.claims import ClaimService
from domain.versioning.drift import DriftImportService
from domain.versioning.proposal_service import ProposalService
from domain.versioning.review_why import ReviewWhyService
from domain.versioning.services import VersioningService
from utils.async_executor import run_sync_in_executor


async def get_ontology_service(request: Request) -> OntologyService:
    """
    Extract the OntologyService from app state.

    Args:
        request: FastAPI request object

    Returns:
        The OntologyService instance from app.state

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "ontology_service", None)
    if service is None:
        raise RuntimeError("OntologyService not initialized in app.state")
    return service


async def get_graph_service(request: Request) -> GraphAnalysisService:
    """
    Extract the GraphAnalysisService from app state.

    Args:
        request: FastAPI request object

    Returns:
        The GraphAnalysisService instance from app.state

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "graph_service", None)
    if service is None:
        raise RuntimeError("GraphAnalysisService not initialized in app.state")
    return service


async def get_chat_service(request: Request) -> ChatService:
    """
    Extract the ChatService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "chat_service", None)
    if service is None:
        raise RuntimeError("ChatService not initialized in app.state")
    return service


async def get_extraction_service(request: Request) -> ExtractionService:
    """
    Extract the ExtractionService from app state.

    Args:
        request: FastAPI request object

    Returns:
        The ExtractionService instance from app.state

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "extraction_service", None)
    if service is None:
        raise RuntimeError("ExtractionService not initialized in app.state")
    return service


async def get_reference_sources(request: Request) -> list[ReferenceSource]:
    """
    Extract the list of reference sources from app state.

    Args:
        request: FastAPI request object

    Returns:
        The list of ReferenceSource instances from app.state

    Raises:
        RuntimeError: If reference sources are not initialized in app.state
    """
    sources = getattr(request.app.state, "reference_sources", None)
    if sources is None:
        raise RuntimeError("Reference sources not initialized in app.state")
    return sources


async def get_local_db_session(request: Request) -> AsyncGenerator[Session, None]:
    """
    Create and manage a per-request SQLAlchemy session for local.db.

    This dependency ensures each request gets its own isolated database session.
    The session is automatically closed when the request completes, preventing
    cross-request state leakage and data corruption.

    Args:
        request: FastAPI request object

    Returns:
        A new SQLAlchemy Session instance for local.db

    Raises:
        RuntimeError: If DatabaseManager is not initialized in app.state
    """
    db_manager = cast(DatabaseManager | None, getattr(request.app.state, "db_manager", None))
    if db_manager is None:
        raise RuntimeError("DatabaseManager not initialized in app.state")

    session = db_manager.get_local_session()
    try:
        yield session
    finally:
        # Close session asynchronously to avoid blocking the event loop
        await run_sync_in_executor(session.close)


async def get_operations_db_session(request: Request) -> AsyncGenerator[Session, None]:
    """
    Create and manage a per-request SQLAlchemy session for operations.db.

    This dependency ensures each request gets its own isolated database session.
    The session is automatically closed when the request completes, preventing
    cross-request state leakage and data corruption.

    Args:
        request: FastAPI request object

    Returns:
        A new SQLAlchemy Session instance for operations.db

    Raises:
        RuntimeError: If DatabaseManager is not initialized in app.state
    """
    db_manager = cast(DatabaseManager | None, getattr(request.app.state, "db_manager", None))
    if db_manager is None:
        raise RuntimeError("DatabaseManager not initialized in app.state")

    session = db_manager.get_operations_session()
    try:
        yield session
    finally:
        # Close session asynchronously to avoid blocking the event loop
        await run_sync_in_executor(session.close)


async def get_versioning_service(request: Request) -> VersioningService:
    """
    Extract the VersioningService from app state.

    Args:
        request: FastAPI request object

    Returns:
        The VersioningService instance from app.state

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "versioning_service", None)
    if service is None:
        raise RuntimeError("VersioningService not initialized in app.state")
    return service


async def get_ui_base_url(request: Request) -> Optional[str]:
    """The UI's base URL (server.ui_base_url), or None when links are off."""
    return getattr(request.app.state, "ui_base_url", None)


async def get_proposal_service(request: Request) -> ProposalService:
    """
    Extract the ProposalService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "proposal_service", None)
    if service is None:
        raise RuntimeError("ProposalService not initialized in app.state")
    return service


async def get_proposal_comparison_service(request: Request) -> ProposalComparisonService:
    """
    Extract the ProposalComparisonService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "proposal_comparison_service", None)
    if service is None:
        raise RuntimeError("ProposalComparisonService not initialized in app.state")
    return service


async def get_from_scratch_review_service(request: Request) -> FromScratchReviewService:
    """
    Extract the FromScratchReviewService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "from_scratch_review_service", None)
    if service is None:
        raise RuntimeError("FromScratchReviewService not initialized in app.state")
    return service


async def get_review_value_service(request: Request) -> ReviewValueService:
    """
    Extract the ReviewValueService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "review_value_service", None)
    if service is None:
        raise RuntimeError("ReviewValueService not initialized in app.state")
    return service


async def get_decision_models(request: Request) -> DecisionModels:
    """
    Extract the configured decision-model instances from app state.

    Raises:
        RuntimeError: If they are not initialized in app.state
    """
    decision_models = getattr(request.app.state, "decision_models", None)
    if decision_models is None:
        raise RuntimeError("Decision models not initialized in app.state")
    return decision_models


async def get_bundle_import_service(request: Request) -> BundleImportService:
    """
    Extract the BundleImportService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "bundle_import_service", None)
    if service is None:
        raise RuntimeError("BundleImportService not initialized in app.state")
    return service


async def get_drift_import_service(request: Request) -> DriftImportService:
    """
    Extract the DriftImportService (the DR spec re-import) from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "drift_import_service", None)
    if service is None:
        raise RuntimeError("DriftImportService not initialized in app.state")
    return service


async def get_approval_policy_service(request: Request) -> ApprovalPolicyService:
    """
    Extract the ApprovalPolicyService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "approval_policy_service", None)
    if service is None:
        raise RuntimeError("ApprovalPolicyService not initialized in app.state")
    return service


async def get_load_demo_dataset(request: Request) -> LoadDemoDataset:
    """
    Extract the LoadDemoDataset use case from app state.

    Args:
        request: FastAPI request object

    Returns:
        The LoadDemoDataset instance from app.state

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "load_demo_dataset", None)
    if service is None:
        raise RuntimeError("LoadDemoDataset not initialized in app.state")
    return service


async def get_admin_service(request: Request) -> AdminService:
    """
    Extract the AdminService from app state.

    Args:
        request: FastAPI request object

    Returns:
        The AdminService instance from app.state

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "admin_service", None)
    if service is None:
        raise RuntimeError("AdminService not initialized in app.state")
    return service


async def get_ontology_repo(request: Request) -> OntologyRepository:
    """
    Extract the OntologyRepository from app state.

    Args:
        request: FastAPI request object

    Returns:
        The OntologyRepository instance from app.state

    Raises:
        RuntimeError: If repository is not initialized in app.state
    """
    repo = getattr(request.app.state, "ontology_repo", None)
    if repo is None:
        raise RuntimeError("OntologyRepository not initialized in app.state")
    return repo


async def get_interchange_repo(request: Request) -> BatchRunRepository:
    """
    Extract the BatchRunRepository from app state.

    Args:
        request: FastAPI request object

    Returns:
        The BatchRunRepository instance from app.state (concrete: SQLiteInterchangeRepository)

    Raises:
        RuntimeError: If repository is not initialized in app.state
    """
    repo = getattr(request.app.state, "interchange_repo", None)
    if repo is None:
        raise RuntimeError("InterchangeRepository not initialized in app.state")
    return repo


async def get_mcp_connection(request: Request) -> McpConnection:
    """
    Extract the MCP connection details from app state, for local callers only.

    The response carries the MCP bearer token, so it is served only:
    - while the MCP server runs (so only on a loopback host),
    - to a loopback client, under a loopback Host header (refusing
      DNS-rebinding pages that resolve their own name to 127.0.0.1),
    - with no Origin header (same-origin and CLI callers) or an Origin that is
      the app's own UI. This repeats the app-wide RequestGuard checks on
      purpose, so the token never depends on middleware wiring alone.

    Raises:
        HTTPException 403: If the MCP server is not running or the caller is not local
    """
    connection: McpConnection | None = getattr(request.app.state, "mcp_connection", None)
    client_host = request.client.host if request.client else ""
    origin = request.headers.get("origin")
    if (
        connection is None
        or not is_loopback_host(client_host)
        or not is_loopback_host(request.url.hostname or "")
        or (origin is not None and url_origin(origin) not in connection.ui_origins)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="MCP connection details are only available to local clients.",
        )
    return connection


async def get_claim_service(request: Request) -> ClaimService:
    """
    Extract the ClaimService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "claim_service", None)
    if service is None:
        raise RuntimeError("ClaimService not initialized in app.state")
    return service


async def get_claim_triage_categories(request: Request) -> ClaimTriageCategories:
    """
    Extract ClaimTriageCategories from app state.

    Raises:
        RuntimeError: If it is not initialized in app.state
    """
    categories = getattr(request.app.state, "claim_triage_categories", None)
    if categories is None:
        raise RuntimeError("ClaimTriageCategories not initialized in app.state")
    return categories


async def get_source_service(request: Request) -> SourceService:
    """
    Extract the SourceService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "source_service", None)
    if service is None:
        raise RuntimeError("SourceService not initialized in app.state")
    return service


async def get_mapping_repo(request: Request) -> MappingRepository:
    """
    Extract the MappingRepository from app state.

    Raises:
        RuntimeError: If it is not initialized in app.state
    """
    repo = getattr(request.app.state, "mapping_repo", None)
    if repo is None:
        raise RuntimeError("MappingRepository not initialized in app.state")
    return repo


async def get_litmus_service(request: Request) -> LitmusService:
    """
    Extract the LitmusService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "litmus_service", None)
    if service is None:
        raise RuntimeError("LitmusService not initialized in app.state")
    return service


async def get_litmus_measurement(request: Request) -> LitmusMeasurement:
    """
    Extract the LitmusMeasurement from app state.

    Raises:
        RuntimeError: If it is not initialized in app.state
    """
    measurement = getattr(request.app.state, "litmus_measurement", None)
    if measurement is None:
        raise RuntimeError("LitmusMeasurement not initialized in app.state")
    return measurement


async def get_mapping_service(request: Request) -> MappingService:
    """
    Extract the MappingService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "mapping_service", None)
    if service is None:
        raise RuntimeError("MappingService not initialized in app.state")
    return service


async def get_advocate_service(request: Request) -> AdvocateService:
    """
    Extract the AdvocateService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "advocate_service", None)
    if service is None:
        raise RuntimeError("AdvocateService not initialized in app.state")
    return service


async def get_opinion_service(request: Request) -> OpinionService:
    """
    Extract the OpinionService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "opinion_service", None)
    if service is None:
        raise RuntimeError("OpinionService not initialized in app.state")
    return service


async def get_review_why_service(request: Request) -> ReviewWhyService:
    """
    Extract the ReviewWhyService from app state.

    Raises:
        RuntimeError: If service is not initialized in app.state
    """
    service = getattr(request.app.state, "review_why_service", None)
    if service is None:
        raise RuntimeError("ReviewWhyService not initialized in app.state")
    return service
