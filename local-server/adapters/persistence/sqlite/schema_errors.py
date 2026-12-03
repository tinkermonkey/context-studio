"""
Notice when a statement fails because the database schema is behind the code.

SQLite reports a missing table or column ("no such column: proposal_operations.split_from")
as an OperationalError. The routes map any unexpected error to a generic 500, so
the engines note such an error here, against the request that hit it, and the
web layer answers that request with what is wrong and the command that fixes it
(#1887).

A request opens a scope with `schema_error_scope()`; its database work, also on
the thread pool (which copies the request's context), records into that scope.
Statements outside a request record nothing.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Optional

from sqlalchemy import event
from sqlalchemy.engine import Engine, ExceptionContext

# The messages SQLite gives when a table or column the code expects isn't there
_SCHEMA_MESSAGES = ("no such table", "no such column", "has no column named")

_noted: ContextVar[Optional[list[str]]] = ContextVar("schema_errors_noted", default=None)


def is_schema_error(error: BaseException) -> bool:
    """Whether an error is SQLite saying a table or column is missing."""
    return isinstance(error, sqlite3.OperationalError) and any(
        message in str(error) for message in _SCHEMA_MESSAGES
    )


def _note(context: ExceptionContext) -> None:
    noted = _noted.get()
    if noted is not None and is_schema_error(context.original_exception):
        noted.append(str(context.original_exception))


def watch_for_schema_errors(engine: Engine) -> None:
    """Note this engine's missing-table and missing-column errors in the current scope."""
    event.listen(engine, "handle_error", _note)


@contextmanager
def schema_error_scope() -> Iterator[list[str]]:
    """A scope whose schema errors collect in the yielded list."""
    noted: list[str] = []
    token = _noted.set(noted)
    try:
        yield noted
    finally:
        _noted.reset(token)
