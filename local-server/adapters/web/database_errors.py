"""
The API's answer when a request fails because the database schema is behind the code.

The routes turn an unexpected error into a generic 500. When the error was SQLite
reporting a missing table or column, this middleware replaces that answer with one
that says the database needs upgrading and how (#1887), so the cause is in the
response and not only in the server log.
"""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse

from adapters.persistence.sqlite.migrate import DatabaseKind, upgrade_command
from adapters.persistence.sqlite.schema_errors import schema_error_scope
from utils.logger import get_logger

logger = get_logger(__name__)


def schema_behind_message(error: str) -> str:
    """What the response says: the SQLite error and the commands that upgrade the databases."""
    return (
        f"The database schema is behind the code ({error}). Stop the server and run, from"
        f" local-server/: {upgrade_command(DatabaseKind.LOCAL)} and"
        f" {upgrade_command(DatabaseKind.OPERATIONS)}. The desktop app upgrades its"
        " databases when it starts."
    )


def add_database_error_handlers(app: FastAPI) -> None:
    """Answer a request that hit a missing table or column with a 500 that says so."""

    @app.middleware("http")
    async def explain_schema_errors(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        with schema_error_scope() as noted:
            try:
                response = await call_next(request)
            except Exception:
                if not noted:
                    raise
                response = Response(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)
        if noted and response.status_code >= 500:
            logger.error(f"{request.method} {request.url.path}: {schema_behind_message(noted[0])}")
            return JSONResponse(
                {"detail": schema_behind_message(noted[0])},
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return response
