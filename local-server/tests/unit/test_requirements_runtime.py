"""requirements-runtime.txt (the desktop bundle's packages) stays in step with requirements.txt."""

import re
from pathlib import Path

SERVER_DIR = Path(__file__).resolve().parents[2]
# Only scripts/ and the benchmark tooling import these; the bundle leaves them out
LEFT_OUT_OF_BUNDLE = {"arxiv", "datasets", "langgraph"}


def requirement_lines(name: str) -> dict[str, str]:
    """The requirement lines of a requirements file, by project name (comments skipped)."""
    lines: dict[str, str] = {}
    for raw in (SERVER_DIR / name).read_text().splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            project = re.split(r"[\[<>=!~ @]", line, maxsplit=1)[0].lower()
            lines[project] = re.sub(r"^sqlalchemy\[mypy\]", "sqlalchemy", line)
    return lines


def test_runtime_requirements_are_requirements_without_the_left_out_packages():
    full = requirement_lines("requirements.txt")
    runtime = requirement_lines("requirements-runtime.txt")

    assert runtime == {
        project: line for project, line in full.items() if project not in LEFT_OUT_OF_BUNDLE
    }


def test_runtime_requirements_have_no_dev_tools():
    dev_projects = set(requirement_lines("requirements-dev.txt"))

    assert not dev_projects & set(requirement_lines("requirements-runtime.txt"))
