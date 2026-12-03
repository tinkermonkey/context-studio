"""
Every index a migration creates or drops tolerates the index already being there or gone.

A database whose indexes got ahead of its Alembic revision (#1887, #1863) must
still upgrade, so `op.create_index` carries `if_not_exists=True` and
`op.drop_index` carries `if_exists=True`. Autogenerate does not write them: add
them when reviewing a generated migration.
"""

import ast
from pathlib import Path

import pytest

SQLITE_DIR = Path(__file__).resolve().parents[2] / "adapters" / "persistence" / "sqlite"
MIGRATIONS = sorted(
    [
        *(SQLITE_DIR / "versions").glob("*.py"),
        *(SQLITE_DIR / "operations" / "versions").glob("*.py"),
    ]
)
REQUIRED_KEYWORD = {"create_index": "if_not_exists", "drop_index": "if_exists"}


def index_operations_missing_the_guard(source: str) -> list[str]:
    """The `op.create_index` / `op.drop_index` calls without their if_(not_)exists=True."""
    missing = []
    for node in ast.walk(ast.parse(source)):
        if not (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "op"
            and node.func.attr in REQUIRED_KEYWORD
        ):
            continue
        keyword = REQUIRED_KEYWORD[node.func.attr]
        guarded = any(
            k.arg == keyword and isinstance(k.value, ast.Constant) and k.value.value is True
            for k in node.keywords
        )
        if not guarded:
            missing.append(f"line {node.lineno}: op.{node.func.attr} without {keyword}=True")
    return missing


def test_there_are_migrations_to_check() -> None:
    assert len(MIGRATIONS) > 30


@pytest.mark.parametrize("migration", MIGRATIONS, ids=lambda path: path.name)
def test_index_operations_are_idempotent(migration: Path) -> None:
    assert index_operations_missing_the_guard(migration.read_text()) == []


def test_the_check_finds_an_unguarded_operation() -> None:
    source = 'op.create_index("ix", "t", ["c"])\nop.drop_index("ix", table_name="t")\n'
    assert index_operations_missing_the_guard(source) == [
        "line 1: op.create_index without if_not_exists=True",
        "line 2: op.drop_index without if_exists=True",
    ]
