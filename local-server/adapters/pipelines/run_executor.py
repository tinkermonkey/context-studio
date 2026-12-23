"""
In-process background executor for pipeline runs.

Long pipeline runs (refinement passes over hundreds of entities) do not fit in
an HTTP request. A run submitted here is stored PENDING with its input; worker
threads claim pending runs one at a time, execute them through the
orchestrator factory and record status, progress and errors on the run.

Each worker is a thread with its own event loop, so a pipeline that does
synchronous work (NLP, embeddings) never blocks the API's event loop. Runs
left RUNNING when the server stopped are marked INTERRUPTED at startup; the
batch resume endpoint re-queues them.
"""

from __future__ import annotations

import asyncio
import threading
import time
from typing import Any, Callable

from opentelemetry.instrumentation.utils import suppress_instrumentation

from adapters.factories.orchestrator_factory import (
    build_orchestrator_services,
    build_run_specific_data,
    create_selected_run,
    failed_run_llm_metadata,
    run_llm_metadata,
)
from adapters.persistence.sqlite.batch_repo import BatchRepository
from adapters.persistence.sqlite.pipeline_run_repo import PipelineRepository
from domain.pipelines.entities import PipelineRun, PipelineRunStatus, PipelineType
from domain.pipelines.ports import LLMProvider
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.selection import PipelineResolver
from utils.logger import get_logger

_logger = get_logger(__name__)

# The pipeline type whose input `text` is stored once, as the run's source_text
_TEXT_IN_SOURCE_TEXT = PipelineType.INDIVIDUAL_EXTRACTION


class UnknownPipelineError(LookupError):
    """
    What a stored run was pinned to (implementation, configuration version) is
    gone: the configuration was edited or deleted after the run was queued.
    """


class BackgroundRunExecutor:
    """
    Runs pending pipeline runs on background worker threads.

    Args:
        runs: Pipeline run repository (also the orchestrators' status writer)
        batches: Batch repository, for batch timestamps and aggregate status
        implementations: Registered pipeline implementations
        configurations: Registered pipeline configurations
        llm_provider: LLM provider handed to orchestrators
        app_state: Holder of the wired adapters orchestrators draw on (app.state)
        workers: Number of worker threads (runs executed at once)
        poll_seconds: How often an idle worker looks for runs submitted elsewhere
    """

    def __init__(
        self,
        runs: PipelineRepository,
        batches: BatchRepository,
        implementations: PipelineImplementationRegistry,
        configurations: PipelineConfigurationRegistry,
        llm_provider: LLMProvider,
        app_state: Any,
        workers: int = 1,
        poll_seconds: float = 2.0,
    ) -> None:
        self._runs = runs
        self._batches = batches
        self._implementations = implementations
        self._configurations = configurations
        self._resolver = PipelineResolver(implementations, configurations)
        self._llm_provider = llm_provider
        self._app_state = app_state
        self._workers = max(1, workers)
        self._poll_seconds = poll_seconds
        self._wake = threading.Event()
        self._stopping = threading.Event()
        self._threads: list[threading.Thread] = []
        self._active: dict[str, tuple[asyncio.AbstractEventLoop, asyncio.Task]] = {}
        self._lock = threading.Lock()

    @property
    def resolver(self) -> PipelineResolver:
        """What this executor's runs are selected with: its registries' resolver."""
        return self._resolver

    # ==================== Lifecycle ====================

    def start(self) -> None:
        """Mark runs left RUNNING as INTERRUPTED, then start the workers."""
        for batch_id in self._runs.mark_running_interrupted():
            _logger.warning("Pipeline runs in batch %s were interrupted by a restart", batch_id)
            self._refresh_batch(batch_id)
        self._stopping.clear()
        for index in range(self._workers):
            thread = threading.Thread(
                target=self._worker, name=f"pipeline-run-worker-{index}", daemon=True
            )
            thread.start()
            self._threads.append(thread)
        _logger.info("Background run executor started with %d worker(s)", self._workers)

    def stop(self, timeout: float = 5.0) -> bool:
        """
        Stop the workers; a run still executing is marked INTERRUPTED.

        Returns:
            True if every worker stopped within the timeout
        """
        self._stopping.set()
        self._wake.set()
        with self._lock:
            for loop, task in self._active.values():
                loop.call_soon_threadsafe(task.cancel)
        deadline = time.monotonic() + timeout
        for thread in self._threads:
            thread.join(max(0.0, deadline - time.monotonic()))
        alive = [t.name for t in self._threads if t.is_alive()]
        self._threads = []
        if alive:
            # Daemon threads end with the process; the next start marks their
            # runs interrupted
            _logger.warning(
                "Pipeline run workers still busy at shutdown (%s); their runs will be"
                " marked interrupted on the next start",
                ", ".join(alive),
            )
        return not alive

    # ==================== Submitting and cancelling ====================

    def submit(
        self,
        pipeline_type: PipelineType,
        implementation_id: str | None,
        configuration_ref: str | None,
        input_data: dict[str, Any],
        specific_data: dict[str, Any] | None = None,
    ) -> PipelineRun:
        """
        Store a PENDING run with its input for a worker to execute.

        Args:
            pipeline_type: The pipeline type
            implementation_id: The implementation; the type's default when None
            configuration_ref: One of the implementation's configurations (its
                latest version is pinned); its default when None
            input_data: The pipeline's input
            specific_data: Type-specific run fields; built from the input by
                build_run_specific_data when omitted

        Returns:
            The PENDING run

        Raises:
            PipelineSelectionError: The implementation or configuration is not
                registered, the configuration is another implementation's or
                is disabled (see domain/pipelines/selection.py)
            PipelineStorageError: The run could not be stored
        """
        selection = self._resolver.resolve(pipeline_type, implementation_id, configuration_ref)
        implementation_id = selection.implementation_id
        config_version = selection.configuration
        if specific_data is None:
            specific_data = build_run_specific_data(pipeline_type, input_data)
        # Stored with the model, temperature and output limit it was accepted
        # with: it executes with those, whatever happens to the configuration
        # before a worker (or a re-queue after a restart) gets to it
        input_data = selection.run_input(input_data)

        if pipeline_type == _TEXT_IN_SOURCE_TEXT:
            # The text is kept once, as the run's source_text; restored when claimed
            input_data = {k: v for k, v in input_data.items() if k != "text"}
        batch = self._batches.create()
        run = self._runs.create(
            batch_run_id=batch.id,
            pipeline_type=pipeline_type,
            implementation_id=implementation_id,
            configuration_ref=config_version.config_ref,
            configuration_slug=config_version.config_ref,
            configuration_version=config_version.version,
            specific_data=specific_data or None,
            input_data=input_data,
        )
        self._configurations.mark_version_referenced(
            pipeline_type, implementation_id, config_version.config_ref, config_version.version
        )
        self._batches.update_started_at(batch.id)
        self.wake()
        return run

    def wake(self) -> None:
        """Tell idle workers there is a pending run to claim."""
        self._wake.set()

    def cancel(self, run_id: str) -> bool:
        """
        Cancel a run: a PENDING run at once, a RUNNING one at its next await.

        Holds the lock workers claim under, so a run is either still pending
        (cancelled here) or already registered as executing (its task cancelled).

        Returns:
            True if the run was cancelled or its cancellation requested; False if
            it is not pending and not executing in this process
        """
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return False
            cancelled_pending = self._runs.cancel_if_pending(run_id)
            active = None if cancelled_pending else self._active.get(run_id)
            if active is not None:
                loop, task = active
                if task.done():
                    return False
                loop.call_soon_threadsafe(task.cancel)
                return True
        if cancelled_pending:
            self._refresh_batch(run.batch_run_id, finished=True)
        return cancelled_pending

    def requeue(self, run_id: str, input_updates: dict[str, Any]) -> bool:
        """
        Put a cancelled, failed or interrupted run back in the queue, progress reset.

        Args:
            run_id: The run
            input_updates: Values to set in its stored input, such as who re-queued it

        Returns:
            True if the run was re-queued; False if it is in another state or has
            no stored input to execute
        """
        requeued = self._runs.requeue(run_id, input_updates)
        if requeued:
            self.wake()
        return requeued

    # ==================== Workers ====================

    def _worker(self) -> None:
        asyncio.run(self._work_loop())

    async def _work_loop(self) -> None:
        loop = asyncio.get_running_loop()
        while not self._stopping.is_set():
            claimed = self._claim(loop)
            if claimed is None:
                self._wake.wait(self._poll_seconds)
                self._wake.clear()
                continue
            await self._execute(*claimed)

    def _claim(self, loop: asyncio.AbstractEventLoop) -> tuple[PipelineRun, asyncio.Task] | None:
        """
        Claim the next pending run and register its (not yet started) task.

        The claim is the idle poll: it runs every poll_seconds for as long as the server is
        up, and its connect and SELECT would be about 40,000 spans a day on an idle
        instance (#2275), so it runs with OpenTelemetry instrumentation suppressed. The run's
        task is created after that scope has ended: a task copies the context it is created
        in, so created inside it, the run's own spans would be suppressed too.
        """
        with self._lock:
            try:
                with suppress_instrumentation():
                    claimed = self._runs.claim_next_pending()
            except Exception:
                _logger.exception("Could not claim a pending pipeline run")
                return None
            if claimed is None:
                return None
            run, input_data = claimed
            if run.pipeline_type == _TEXT_IN_SOURCE_TEXT and "text" not in input_data:
                input_data["text"] = run.source_text or ""
            task = loop.create_task(self._run_pipeline(run, input_data))
            self._active[run.id] = (loop, task)
            return run, task

    async def _execute(self, run: PipelineRun, task: asyncio.Task) -> None:
        self._refresh_batch(run.batch_run_id)
        try:
            try:
                await task
            finally:
                with self._lock:
                    self._active.pop(run.id, None)
        except asyncio.CancelledError:
            status = (
                PipelineRunStatus.INTERRUPTED
                if self._stopping.is_set()
                else PipelineRunStatus.CANCELLED
            )
            self._record(lambda: self._runs.update_status(run.id, status))
            _logger.info("Pipeline run %s %s", run.id, status.value)
        except Exception as exc:
            _logger.exception("Pipeline run %s failed", run.id)
            reason = str(exc) or type(exc).__name__
            spent = getattr(exc, "llm_metadata", None)
            if spent:
                # The model calls made before the failure still cost money and time.
                # Recorded before the run reads as failed: from then on it can be
                # re-queued, and this would land on its next attempt
                self._record(lambda: self._runs.update_summaries(run.id, llm_metadata=dict(spent)))
            self._record(
                lambda: self._runs.update_failure_info(
                    run.id, reason, output_summary={"error": reason}
                )
            )
        self._refresh_batch(run.batch_run_id, finished=True)

    async def _run_pipeline(self, run: PipelineRun, input_data: dict[str, Any]) -> None:
        selection = self._resolver.pinned(
            run.pipeline_type,
            run.implementation_id,
            run.configuration_slug,
            run.configuration_version,
        )
        if selection is None:
            raise UnknownPipelineError(self._no_longer_runnable(run))
        services = build_orchestrator_services(
            self._app_state, selection.config, run.id, self._runs
        )
        orchestrator, state = create_selected_run(
            selection, self._llm_provider, services, run.id, input_data
        )

        try:
            result_state = await orchestrator.execute(state)
        except Exception as exc:
            # A failed run says which model it was given, as a completed one does
            # (recorded with the failure by _execute)
            exc.llm_metadata = failed_run_llm_metadata(state, exc)  # type: ignore[attr-defined]
            raise

        output_summary = dict(result_state.result or {})
        if result_state.parse_warnings:
            output_summary["warnings"] = result_state.parse_warnings
        self._runs.update_summaries(
            run_id=run.id,
            output_summary=output_summary,
            llm_metadata=run_llm_metadata(state, result_state),
        )
        proposal_id = output_summary.get("proposal_id")
        if isinstance(proposal_id, str) and proposal_id:
            self._runs.set_proposal_id(run.id, proposal_id)
        self._runs.update_status(run.id, result_state.current_status)

    def _no_longer_runnable(self, run: PipelineRun) -> str:
        """
        Why a queued run can no longer execute as it was accepted. A run
        executes the configuration version it was accepted with, and a stored
        configuration keeps only its latest content: once it is edited or
        deleted, a run still queued with the earlier version has nothing to
        run with, whether or not the server restarted in between.
        """
        what = f"{run.pipeline_type.value}:{run.implementation_id}"
        if self._implementations.get(run.pipeline_type, run.implementation_id) is None:
            return (
                f"The implementation {what} is no longer registered, so this run cannot"
                " execute. Submit it again with an implementation that is."
            )
        return (
            f"The configuration {run.configuration_slug!r} of {what} was changed or deleted"
            f" after this run was queued: version {run.configuration_version}, which the run"
            " was accepted with, no longer exists, so the run cannot execute as it was"
            " accepted. Submit the run again."
        )

    # ==================== Bookkeeping ====================

    def _refresh_batch(self, batch_id: str, finished: bool = False) -> None:
        """Recompute the batch's aggregate status (and completed_at when a run ended)."""

        def refresh() -> None:
            if finished:
                self._batches.update_completed_at(batch_id)
            self._batches.update_status(batch_id, self._batches.compute_aggregate_status(batch_id))

        self._record(refresh)

    def _record(self, write: Callable[[], Any]) -> None:
        """Run a bookkeeping write, logging (not raising) a storage failure."""
        try:
            write()
        except Exception as exc:
            if self._stopping.is_set():
                # Shutting down: the run is recovered as interrupted on restart
                _logger.warning("Could not record pipeline run state at shutdown: %s", exc)
            else:
                _logger.exception("Could not record pipeline run state")
