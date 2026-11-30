"""
One SQLite transaction across repository calls (TransactionScope port).

Repositories open a session per method (`with self.session_factory() as
session: ... session.commit()`). Built on a `SharedSessionFactory`, they keep
doing so outside a scope; inside `atomic()` every session they open is the
scope's one session, their commits only flush, and the scope commits once at
the end or rolls everything back if the block raises. No repository method
changes.

A repository that rolls back inside a scope (on an IntegrityError, say) rolls
back the whole scope. The scope then refuses to commit, even if the caller
caught the error and carried on, so a partial result is never kept.

The scope starts with BEGIN IMMEDIATE, so its reads and writes see one
consistent database and it holds the write lock from the start (other writers
wait up to BUSY_TIMEOUT_MS, see connection.py). Use it on file databases: with
an in-memory StaticPool database every session shares one connection, so a
session outside the scope that commits would commit the scope's work too.
"""

from __future__ import annotations

import sys
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Iterator

from sqlalchemy.orm import Session, sessionmaker


class TransactionAbortedError(RuntimeError):
    """A scope was rolled back from inside, so nothing in it was committed."""


@dataclass
class _Scope:
    session: Session
    rolled_back: bool = False
    # The error a repository was handling when it rolled back, if any.
    cause: BaseException | None = None


class _JoinedSession:
    """The scope's session as a repository method sees it: commit flushes, close is a no-op."""

    def __init__(self, scope: _Scope) -> None:
        self._scope = scope

    def __enter__(self) -> "_JoinedSession":
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def close(self) -> None:
        return None

    def commit(self) -> None:
        self._scope.session.flush()
        # Database-level cascades (ON DELETE CASCADE / SET NULL) don't touch the
        # identity map; expire it so later reads in the scope see the database.
        self._scope.session.expire_all()

    def rollback(self) -> None:
        self._scope.rolled_back = True
        if self._scope.cause is None:
            self._scope.cause = sys.exc_info()[1]
        self._scope.session.rollback()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._scope.session, name)


class SharedSessionFactory:
    """
    A sessionmaker that hands out the open scope's session while
    `SqliteTransactionScope.atomic()` runs (in this thread or task), and a new
    session otherwise.
    """

    def __init__(self, factory: sessionmaker) -> None:
        self._factory = factory
        self._current: ContextVar[_Scope | None] = ContextVar(
            f"shared_session_{id(self)}", default=None
        )

    def __call__(self, **kwargs: Any) -> Any:
        scope = self._current.get()
        if scope is None:
            return self._factory(**kwargs)
        return _JoinedSession(scope)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._factory, name)

    @contextmanager
    def scope(self) -> Iterator[None]:
        if self._current.get() is not None:
            yield  # nested: join the outer scope
            return
        scope = _Scope(self._factory())
        token = self._current.set(scope)
        try:
            scope.session.connection().exec_driver_sql("BEGIN IMMEDIATE")
            yield
            if scope.rolled_back:
                cause = scope.cause
                because = f" ({type(cause).__name__}: {cause})" if cause is not None else ""
                raise TransactionAbortedError(
                    f"A write inside the transaction was rolled back{because}; nothing was"
                    " committed"
                ) from cause
            scope.session.commit()
        except BaseException:
            scope.session.rollback()
            raise
        finally:
            self._current.reset(token)
            scope.session.close()


# What a repository accepts: a plain sessionmaker, or one wrapped for a transaction scope.
SessionFactory = sessionmaker | SharedSessionFactory


class SqliteTransactionScope:
    """TransactionScope over the repositories built on one SharedSessionFactory."""

    def __init__(self, factory: SharedSessionFactory) -> None:
        self._factory = factory

    def atomic(self):  # type: ignore[no-untyped-def]
        return self._factory.scope()
