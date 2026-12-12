"""
Pinned DR spec snapshots for tests.

The DR ontology tests (and the recognition cassette recorder) build against a
fixed `documentation_robotics/spec` version committed under
`tests/integration/fixtures/dr_spec/`, so their expected row counts and
prompt-hashed cassettes never drift with the live sibling checkout, and they
also run on CI. See that directory's README for the source commits and how to
regenerate a snapshot.

Tests and benchmarks that only need the DR taxonomy as a corpus build it from
the snapshot's Context Studio bundle (`dr_spec_bundle`, `import_dr_spec_bundle`),
through the standard bundle import, not the DR spec loaders. The spec snapshots
(`dr_spec_dir`) remain for the tests of those loaders.

Context Studio's own DR model is written for a newer spec than the cassette
pin, so its import test uses its own snapshot (`MODEL_DR_SPEC_VERSION`). The
DR golden tests (DR's claims and bench gold, its claimEvidence strings, spec
drift) compare against output DR made from one spec, so they keep that
snapshot (`GOLDEN_DR_SPEC_VERSION`) when the model moves on.
"""

import atexit
import json
import lzma
import shutil
import tarfile
import tempfile
from functools import cache
from pathlib import Path
from typing import Any

from dataclasses import replace

from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository

from domain.ontology.ports import EmbeddingService
from scripts.import_bundle import build_bundle_importer

# The identifier of the taxonomy a DR spec bundle creates
DR_SPEC_TAXONOMY_IDENTIFIER = "dr_spec"
PINNED_DR_SPEC_VERSION = "0.8.4"
# The spec version documentation-robotics/model/ is written for.
MODEL_DR_SPEC_VERSION = "0.21.0"
# The spec version the DR golden fixtures were made against.
GOLDEN_DR_SPEC_VERSION = "0.10.0"
DR_SPEC_FIXTURE_DIR = Path(__file__).resolve().parents[2] / "fixtures" / "dr_spec"


@cache
def dr_spec_dir(version: str) -> Path:
    """
    Extract the `version` spec snapshot once per process and return its `spec/` dir.

    The extracted copy lives in a temp directory removed at interpreter exit.
    """
    extract_root = Path(tempfile.mkdtemp(prefix=f"dr_spec_{version}_"))
    atexit.register(shutil.rmtree, extract_root, ignore_errors=True)
    with tarfile.open(DR_SPEC_FIXTURE_DIR / f"dr_spec_{version}.tar.xz", "r:xz") as archive:
        archive.extractall(extract_root, filter="data")
    return extract_root / "spec"


def pinned_dr_spec_dir() -> Path:
    """The pinned spec snapshot's `spec/` dir (the version the cassettes were recorded on)."""
    return dr_spec_dir(PINNED_DR_SPEC_VERSION)


@cache
def _dr_spec_bundle_text(version: str) -> str:
    return lzma.decompress(
        (DR_SPEC_FIXTURE_DIR / f"dr_spec_{version}.bundle.json.xz").read_bytes()
    ).decode()


def dr_spec_bundle(version: str) -> dict[str, Any]:
    """
    The `version` DR taxonomy as a schema-only Context Studio bundle.

    A fresh copy on each call, so a test can edit it.
    """
    return json.loads(_dr_spec_bundle_text(version))


def pinned_dr_spec_bundle() -> dict[str, Any]:
    """The pinned spec's bundle (the version the cassettes were recorded on)."""
    return dr_spec_bundle(PINNED_DR_SPEC_VERSION)


def import_dr_spec_bundle(
    session_factory: sessionmaker,
    embedding_service: EmbeddingService,
    bundle: dict[str, Any],
) -> None:
    """
    Import a DR taxonomy bundle into an empty workspace, every operation applied.

    The taxonomy is new, so nothing depends on it and breaking operations apply
    too, as in the demo datasets. Vector indexing is left to the caller (one
    reindex after the import).

    A bundle import gives each class and relationship type a reference of the
    bundle's own source ("dr_spec"), ahead of the DR one ("api.callback"). The
    extraction prompts name a class by its first reference and list every
    reference as an alias, and the recorded cassettes were made on classes that
    carry the DR reference alone, so the bundle's own is dropped.
    """
    build_bundle_importer(session_factory, embedding_service).import_bundle(
        bundle, apply=True, apply_breaking=True, file_name="dr_spec.bundle.json"
    )
    source = bundle["source"]
    repo = SQLiteOntologyRepository(session_factory)
    for cls in repo.list_classes(limit=None):
        references = _without_own_reference(cls.external_references, source)
        if references != cls.external_references:
            repo.save_class(replace(cls, external_references=references))
    for prop in repo.list_property_definitions(limit=None):
        references = _without_own_reference(prop.external_references, source)
        if references != prop.external_references:
            repo.save_property_definition(replace(prop, external_references=references))


def _without_own_reference(references: list, source: str) -> list:
    """The references that are not `source`'s."""
    return [r for r in references if r.source != source]
