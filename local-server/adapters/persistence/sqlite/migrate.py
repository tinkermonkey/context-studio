"""
Run Alembic migrations for a database file from Python.

The desktop entry point uses this to bring local.db and operations.db to the
current schema before the server opens them. Users of the desktop app have no
downgrade path, so an existing database is copied before it is upgraded.

Started from source (`python app.py`), the server does not migrate a
developer's database: it checks each database against head and refuses to
start when one is behind, naming the command that upgrades it.
"""

import argparse
import sqlite3
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

from utils.logger import get_logger

logger = get_logger(__name__)

SQLITE_DIR = Path(__file__).resolve().parent


class DatabaseKind(str, Enum):
    """The databases Alembic manages, each with its own migration environment."""

    LOCAL = "local"
    OPERATIONS = "operations"


@dataclass(frozen=True)
class MigrationResult:
    """What upgrading one database did."""

    from_revision: Optional[str]  # None for a database with no schema yet
    to_revision: str
    backup_path: Optional[Path]  # the copy made before upgrading; None when none was needed


def _alembic_config(kind: DatabaseKind, db_url: str) -> Config:
    """
    The Alembic config for one database, with its migration folder set explicitly.

    ScriptDirectory reads version_locations before env.py runs, so env.py can't
    be left to choose the folder.
    """
    config = Config(str(SQLITE_DIR / "alembic.ini"))
    if kind is DatabaseKind.OPERATIONS:
        config.set_main_option("version_locations", str(SQLITE_DIR / "operations" / "versions"))
        x_args = ["db=operations", f"operations_db_url={db_url}"]
    else:
        config.set_main_option("version_locations", str(SQLITE_DIR / "versions"))
        x_args = [f"local_db_url={db_url}"]
    config.cmd_opts = argparse.Namespace(x=x_args)
    return config


def _current_revision(db_url: str) -> Optional[str]:
    """The revision a database is at, or None when it has no Alembic version."""
    engine = create_engine(db_url)
    try:
        with engine.connect() as connection:
            return MigrationContext.configure(connection).get_current_revision()
    finally:
        engine.dispose()


class DatabaseBehindError(RuntimeError):
    """A database's schema is older than the code's migrations."""


def upgrade_command(kind: DatabaseKind) -> str:
    """The command, run from local-server/, that upgrades one database to head."""
    return f"python scripts/run_migrations.py {kind.value} upgrade head"


def require_head(kind: DatabaseKind, db_path: Path) -> None:
    """
    Raise DatabaseBehindError when a database is missing or behind head.

    A database at a revision these migrations don't know (one migrated by a
    newer branch) is let through with a warning: the code may still run on it,
    and only that branch's migrations can describe it.
    """
    db_path = Path(db_path).expanduser().resolve()
    db_url = f"sqlite:///{db_path}"
    script = ScriptDirectory.from_config(_alembic_config(kind, db_url))
    head = script.get_current_head()
    current = _current_revision(db_url) if db_path.exists() else None
    if current == head:
        return
    known = current is None or any(r.revision == current for r in script.walk_revisions())
    if not known:
        logger.warning(
            f"{db_path} is at revision {current}, which this code's migrations don't include"
            f" (head is {head}); starting anyway"
        )
        return
    raise DatabaseBehindError(
        f"{db_path} is at {current or 'no schema'}, behind the code's migrations (head {head})."
        f" Upgrade it from local-server/ with: {upgrade_command(kind)}"
    )


def _copy_database(source: Path, target: Path) -> None:
    """Copy a database through SQLite's backup API, which is safe while WAL files exist."""
    source_connection = sqlite3.connect(source)
    target_connection = sqlite3.connect(target)
    try:
        source_connection.backup(target_connection)
    finally:
        target_connection.close()
        source_connection.close()


def upgrade_to_head(kind: DatabaseKind, db_path: Path) -> MigrationResult:
    """
    Upgrade a database to the latest schema, creating it when it does not exist.

    An existing database that needs upgrading is first copied beside itself as
    `<name>.pre-<revision>.bak` (`pre-new` for a file with no schema yet). The
    copy is made once per revision: a second start after a failed upgrade keeps
    the first copy, which holds the data as it was before any migration ran.
    A database already at the latest schema is left untouched.

    Args:
        kind: Which database this is (selects the migration folder)
        db_path: The database file

    Returns:
        What was done
    """
    db_path = Path(db_path).expanduser().resolve()
    db_url = f"sqlite:///{db_path}"
    config = _alembic_config(kind, db_url)
    head = ScriptDirectory.from_config(config).get_current_head()
    if head is None:
        raise RuntimeError(f"No migrations found for {kind.value}.db")

    existed = db_path.exists()
    current = _current_revision(db_url) if existed else None
    if current == head:
        return MigrationResult(from_revision=current, to_revision=head, backup_path=None)

    backup_path: Optional[Path] = None
    if existed and db_path.stat().st_size > 0:
        backup_path = db_path.with_name(f"{db_path.name}.pre-{current or 'new'}.bak")
        if backup_path.exists():
            logger.info(f"Keeping the earlier backup {backup_path}")
        else:
            _copy_database(db_path, backup_path)
            logger.info(f"Backed up {db_path} to {backup_path}")

    logger.info(f"Upgrading {db_path.name} from {current or 'no schema'} to {head}")
    command.upgrade(config, "head")
    return MigrationResult(from_revision=current, to_revision=head, backup_path=backup_path)
