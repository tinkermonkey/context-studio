"""
Auto-instrumentation setup for standard libraries.

Activates OpenTelemetry instrumentors for FastAPI, SQLAlchemy, and httpx
to provide automatic spans without code changes.

The FastAPI instrumentor wraps the app's middleware stack, which Starlette builds when the
app first starts. Call instrument_fastapi() when the app is created, never from its lifespan.
"""

import logging

from fastapi import FastAPI
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.instrumentor import BaseInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from sqlalchemy.engine import Engine

_logger = logging.getLogger(__name__)


def _activate(instrumentor: BaseInstrumentor, name: str, **kwargs) -> bool:
    """
    Run an instrumentor and report whether it is active.

    An instrumentor whose library is outside the range it supports (a DependencyConflict)
    logs an error and does nothing, without raising; that counts as a failure here.
    """
    instrumentor.instrument(**kwargs)
    if not instrumentor.is_instrumented_by_opentelemetry:
        _logger.error(f"{name} instrumentation did not activate (see the error above)")
        return False
    _logger.info(f"{name} instrumentation activated")
    return True


def instrument_fastapi(app: FastAPI) -> bool:
    """
    Instrument a FastAPI application for tracing.

    Must run before the app serves its first request or starts its lifespan: the
    instrumentor wraps the middleware stack Starlette builds then, and a stack that is
    already built is never wrapped, so no request span would be made.

    Args:
        app: FastAPI application instance

    Returns:
        True if successful, False otherwise
    """
    if app.middleware_stack is not None:
        _logger.error("FastAPI app already started; its requests will not make spans")
        return False
    try:
        FastAPIInstrumentor.instrument_app(app)
        _logger.info("FastAPI instrumentation activated")
        return True
    except Exception as e:
        _logger.error(f"Failed to instrument FastAPI: {e}")
        return False


def instrument_sqlalchemy(engine: Engine) -> bool:
    """
    Instrument a SQLAlchemy engine for tracing.

    Args:
        engine: SQLAlchemy engine instance

    Returns:
        True if successful, False otherwise
    """
    try:
        return _activate(SQLAlchemyInstrumentor(), "SQLAlchemy", engine=engine)
    except Exception as e:
        _logger.error(f"Failed to instrument SQLAlchemy: {e}")
        return False


def instrument_httpx() -> bool:
    """
    Instrument httpx for tracing outbound HTTP calls.

    Returns:
        True if successful, False otherwise
    """
    try:
        return _activate(HTTPXClientInstrumentor(), "httpx")
    except Exception as e:
        _logger.error(f"Failed to instrument httpx: {e}")
        return False
