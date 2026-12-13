"""Every file that states the app's version states the same one (#2127)."""

import json
import re
import tomllib
from pathlib import Path

from app import app

REPO_ROOT = Path(__file__).resolve().parents[3]


def _json_version(relative_path: str) -> str:
    return json.loads((REPO_ROOT / relative_path).read_text())["version"]


def _toml_version(relative_path: str, table: str) -> str:
    return tomllib.loads((REPO_ROOT / relative_path).read_text())[table]["version"]


def test_every_version_file_agrees_with_pyproject() -> None:
    version = _toml_version("local-server/pyproject.toml", "project")

    assert re.fullmatch(r"\d+\.\d+\.\d+", version)
    assert _toml_version("app/src-tauri/Cargo.toml", "package") == version
    assert _json_version("app/src-tauri/tauri.conf.json") == version
    assert _json_version("app/package.json") == version
    assert _json_version("ux/package.json") == version


def test_the_api_reports_the_app_version() -> None:
    assert app.version == _toml_version("local-server/pyproject.toml", "project")
