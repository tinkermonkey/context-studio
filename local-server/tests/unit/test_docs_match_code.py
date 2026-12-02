"""Docs-vs-code checks for two claims the docs once got wrong.

1. Embeddings are BLOB columns searched in numpy; no SQLite vector extension is loaded.
2. ``reference.db`` is a configured path that the server never opens; only an import script does.
"""

import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))

SERVER_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = SERVER_DIR.parent
SKIPPED_DIRS = {
    ".venv",
    "tests",
    "scripts",
    "documentation-robotics",
    "__pycache__",
    "node_modules",
}
DOCS_THAT_DESCRIBE_THE_STACK = [
    REPO_DIR / "CLAUDE.md",
    REPO_DIR / "README.md",
    REPO_DIR / ".github" / "copilot-instructions.md",
    REPO_DIR / "documentation" / "features" / "README.md",
    REPO_DIR / "documentation" / "features" / "architecture" / "system-architecture.md",
    REPO_DIR / "documentation" / "features" / "database" / "schema.md",
    *sorted((REPO_DIR / ".claude" / "agents" / "switchyard").glob("*.md")),
]


def server_sources() -> list[Path]:
    """Python files of the running server: everything except tests, scripts and the venv."""
    return [
        path
        for path in SERVER_DIR.rglob("*.py")
        if not SKIPPED_DIRS.intersection(path.relative_to(SERVER_DIR).parts)
    ]


def test_server_loads_no_sqlite_extension():
    offenders = [
        str(path.relative_to(SERVER_DIR))
        for path in server_sources()
        if re.search(r"load_extension|import sqlite_vec|import sqlitevector", path.read_text())
    ]
    assert (
        offenders == []
    ), f"a SQLite extension is loaded, so the docs' vector claims change: {offenders}"


def test_docs_do_not_claim_a_sqlite_vector_extension():
    claim = re.compile(r"sqlite-?vec|sqlitevector|vector extension", re.IGNORECASE)
    offenders = [
        str(path.relative_to(REPO_DIR))
        for path in DOCS_THAT_DESCRIBE_THE_STACK
        if claim.search(path.read_text())
    ]
    assert (
        offenders == []
    ), f"docs claim a SQLite vector extension the code does not load: {offenders}"


def test_server_never_opens_reference_db():
    readers = [
        str(path.relative_to(SERVER_DIR))
        for path in server_sources()
        if "reference_db_path" in path.read_text()
        and path.name not in {"config.py", "desktop_entry.py"}
    ]
    repository_users = [
        str(path.relative_to(SERVER_DIR))
        for path in server_sources()
        if "LocalReferenceRepository" in path.read_text() and path.name != "reference_repo.py"
    ]
    assert readers == [] and repository_users == [], (
        "the server now opens reference.db; update CLAUDE.md, README.md and the agent docs "
        f"that say it never does: {readers + repository_users}"
    )
