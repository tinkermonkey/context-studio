"""
Telemetry adapter for OTLP trace and log export.

Provides setup_telemetry() to initialize tracing and logging with auto-instrumentation
for SQLAlchemy and httpx, which the app lifespan activates. The FastAPI request instrumentation
is applied by app.py when it creates the app (see instrumentors.instrument_fastapi).
"""

import logging
from typing import Optional

from sqlalchemy.engine import Engine

from adapters.telemetry.instrumentors import (
    instrument_httpx,
    instrument_sqlalchemy,
)
from adapters.telemetry.provider_setup import TelemetryProvider
from config import TelemetryConfig

_logger = logging.getLogger(__name__)


class TelemetryLifecycle:
    """Manages telemetry initialization and shutdown."""

    def __init__(self, provider: Optional[TelemetryProvider]):
        """
        Initialize telemetry lifecycle.

        Args:
            provider: TelemetryProvider instance, or None if disabled
        """
        self.provider = provider
        self._instrumented = False

    def get_logger_provider(self):
        """
        Get the OpenTelemetry LoggerProvider instance.

        Returns:
            LoggerProvider if telemetry is enabled with log export, None otherwise
        """
        if self.provider:
            return self.provider.logger_provider
        return None

    def instrument_libraries(self, db_engine: Optional[Engine] = None) -> bool:
        """
        Activate auto-instrumentation for SQLAlchemy and httpx.

        FastAPI is not here: its instrumentor must run before the app starts
        (instrumentors.instrument_fastapi, called from app.py).

        Args:
            db_engine: Optional SQLAlchemy engine for database instrumentation

        Returns:
            True if instrumentation succeeded (or telemetry is disabled), False on error
        """
        if not self.provider:
            _logger.debug("Telemetry disabled; skipping instrumentation")
            return True

        try:
            database_ok = instrument_sqlalchemy(db_engine) if db_engine else True
            httpx_ok = instrument_httpx()
            self._instrumented = database_ok and httpx_ok
            return self._instrumented
        except Exception as e:
            _logger.error(f"Failed to activate instrumentors: {e}")
            return False

    def shutdown(self) -> bool:
        """
        Shut down telemetry and flush pending data.

        Returns:
            True if shutdown succeeded (or telemetry is disabled), False on error
        """
        if not self.provider:
            return True
        return self.provider.shutdown()


def setup_telemetry(config: TelemetryConfig) -> TelemetryLifecycle:
    """
    Set up telemetry from configuration.

    If telemetry.enabled is False, returns a no-op lifecycle.
    Otherwise, initializes TracerProvider and log exporter.
    Exporter failures are logged but non-fatal.

    Args:
        config: TelemetryConfig instance

    Returns:
        TelemetryLifecycle for use in app.lifespan
    """
    if not config.enabled:
        _logger.info("Telemetry disabled in configuration")
        return TelemetryLifecycle(None)

    _logger.info(f"Setting up telemetry for service '{config.service_name}'")

    provider = TelemetryProvider(
        service_name=config.service_name,
        service_version=config.service_version,
        environment=config.environment,
        otlp_endpoint_grpc=config.otlp_endpoint_grpc,
        otlp_endpoint_http=config.otlp_endpoint_http,
        protocol=config.protocol.value,
        sample_rate=config.sample_rate,
        export_traces=config.export_traces,
        export_logs=config.export_logs,
    )

    tracer_ok = provider.setup_tracer_provider()
    log_ok = provider.setup_log_exporter()

    if tracer_ok or log_ok:
        _logger.info("Telemetry initialized successfully")
        return TelemetryLifecycle(provider)
    else:
        _logger.error("Telemetry initialization failed; running without telemetry")
        return TelemetryLifecycle(None)
