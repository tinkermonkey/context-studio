"""requirements-runtime.txt (the desktop bundle's packages) stays in step with requirements.txt,
and constraints.txt pins every package any of the requirements files names."""

import re
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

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


# constraints.txt (scripts/refresh_constraints.sh) pins every package the tests install and the
# payload bundles; build_payload.sh and both CI installs pass it with -c
REQUIREMENT_FILES = ("requirements.txt", "requirements-dev.txt", "requirements-runtime.txt")


def parsed_requirements(name: str) -> list[Requirement]:
    """The requirements of a requirements or constraints file (comments skipped)."""
    return [
        Requirement(line)
        for raw in (SERVER_DIR / name).read_text().splitlines()
        if (line := raw.strip()) and not line.startswith("#")
    ]


def test_every_constraint_is_an_exact_pin_or_a_direct_url():
    loose = [
        str(constraint)
        for constraint in parsed_requirements("constraints.txt")
        if not constraint.url
        and not (
            len(constraint.specifier) == 1 and next(iter(constraint.specifier)).operator == "=="
        )
    ]

    assert loose == []


@pytest.mark.parametrize("name", REQUIREMENT_FILES)
def test_every_requirement_is_pinned_in_the_constraints_file(name: str) -> None:
    constraints: dict[str, list[Requirement]] = {}
    for constraint in parsed_requirements("constraints.txt"):
        constraints.setdefault(canonicalize_name(constraint.name), []).append(constraint)

    unpinned = []
    for requirement in parsed_requirements(name):
        pins = constraints.get(canonicalize_name(requirement.name), [])
        if requirement.url:
            held = any(pin.url == requirement.url for pin in pins)
        else:
            held = bool(pins) and all(
                not pin.url and requirement.specifier.contains(next(iter(pin.specifier)).version)
                for pin in pins
            )
        if not held:
            unpinned.append(str(requirement))

    assert unpinned == []


# The embedding model runs on onnxruntime (adapters/embedding/onnx_embedding.py, #1880). Nothing
# may bring PyTorch back into the tests or the desktop payload, even as a transitive package.
PYTORCH_PACKAGES = {"torch", "sentence-transformers", "transformers", "safetensors", "triton"}


def test_constraints_pin_no_pytorch_or_sentence_transformers() -> None:
    pinned = {canonicalize_name(c.name) for c in parsed_requirements("constraints.txt")}

    assert pinned & PYTORCH_PACKAGES == set()
    assert [name for name in pinned if name.startswith(("nvidia-", "cuda-"))] == []
