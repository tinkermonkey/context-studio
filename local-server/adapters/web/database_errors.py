"""
The API's answer when a request fails because the database schema is behind the code.

The routes turn an unexpected error into a generic 500. When the error was SQLite
reporting a missing table or column, this middleware replaces that answer with one
that says the database needs upgrading and how (#1887), so the cause is in the
response and not only in the server log.
"""

from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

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


class SchemaErrorExplainer:
    """
    ASGI middleware: a request whose database work hit a missing table or column
    answers 500 with schema_behind_message instead of the route's own 5xx answer.
    Any other response passes through untouched, streamed as it comes.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        with schema_error_scope() as noted:
            replaced = False

            async def explain(request_error: str) -> None:
                nonlocal replaced
                replaced = True
                message = schema_behind_message(request_error)
                logger.error(f"{scope['method']} {scope['path']}: {message}")
                response = JSONResponse(
                    {"detail": message}, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
                await response(scope, receive, send)

            async def send_or_explain(message: Message) -> None:
                if replaced:
                    return  # the original answer's body, already replaced
                if message["type"] == "http.response.start" and message["status"] >= 500 and noted:
                    await explain(noted[0])
                    return
                await send(message)

            try:
                await self.app(scope, receive, send_or_explain)
            except Exception:
                if not noted or replaced:
                    raise
                logger.exception(f"{scope['method']} {scope['path']} failed on the schema")
                await explain(noted[0])


def add_database_error_handlers(app: FastAPI) -> None:
    """Answer a request that hit a missing table or column with a 500 that says so."""
    app.add_middleware(SchemaErrorExplainer)
