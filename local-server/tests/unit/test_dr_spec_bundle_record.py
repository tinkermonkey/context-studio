"""
The dr-spec demo bundle says which DR spec it holds (#2199).

`datafiles/dr_spec.source.json` records the DR spec version and commit the bundle was exported
from. These tests pin the bundle to that record, so a bundle swapped or edited without the record
fails here. That the DR spec has since moved on needs the DR repository, which CI doesn't have:
`scripts/check_dr_spec_bundle.py` checks that, from a developer's workspace.
"""

import json
from pathlib import Path

DATAFILES = Path(__file__).resolve().parents[2] / "datafiles"


def _bundle() -> dict:
    return json.loads((DATAFILES / "dr_spec.bundle.json").read_text())


def _record() -> dict:
    return json.loads((DATAFILES / "dr_spec.source.json").read_text())


def test_the_record_names_a_spec_version_and_commit():
    record = _record()
    assert record["dr_spec_version"] == "0.21.0"
    assert len(record["dr_commit"]) == 40
    assert len(record["dr_spec_schemas_commit"]) == 40


def test_the_bundle_holds_what_the_record_counts():
    bundle = _bundle()
    record = _record()
    assert len(bundle["classes"]) == record["classes"]
    assert len(bundle["properties"]) == record["properties"]


def test_the_bundle_holds_what_the_spec_gained_after_the_last_refresh():
    """What #2199 found missing from the bundle of 2026-12-03."""
    bundle = _bundle()
    classes = {c["identifier"]: c for c in bundle["classes"]}
    assert "motivation_pattern" in classes
    assert any(
        a["title"] == "obligation" for c in bundle["classes"] for a in c.get("attributes", [])
    )
    external = {
        ref["identifier"]
        for p in bundle["properties"]
        for ref in p.get("external_references", [])
        if ref["source"] == "documentation_robotics"
    }
    assert "technology.node.serves.ux.uxapplication" in external
