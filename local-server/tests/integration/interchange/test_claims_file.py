"""
A claims file (#1895) imported into a real SQLite workspace: DR's claims and
bench gold, converted into the format, against the pinned DR spec snapshot.
"""

import json
import lzma
from pathlib import Path

import pytest

from adapters.persistence.sqlite.claim_repo import SQLiteClaimRepository
from adapters.persistence.sqlite.connection import create_local_db_engine, create_session_factory
from adapters.persistence.sqlite.models import Base
from adapters.persistence.sqlite.ontology_repo import SQLiteOntologyRepository
from domain.interchange.claims_file import ClaimsFileError, import_claims_file, read_claims_file
from domain.versioning.claims import ClaimFilter, ClaimService, Validity
from scripts.dr_ontology_loader import import_dr_ontology
from scripts.import_claims import read_jsonl, report
from scripts.import_dr_model import build_import_service
from tests.fakes.fake_embedding_service import FakeEmbeddingService
from tests.integration.pipelines._harness.dr_spec import GOLDEN_DR_SPEC_VERSION, dr_spec_dir

CLAIMS_FILE = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "dr_triage"
    / "claims.context-studio-claims.jsonl.xz"
)


@pytest.fixture(scope="module")
def workspace(tmp_path_factory):
    """The pinned DR spec in a file SQLite workspace, with the claims file imported once."""
    engine = create_local_db_engine(
        f"sqlite:///{tmp_path_factory.mktemp('claims_file') / 'local.db'}"
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    repo = SQLiteOntologyRepository(session_factory)
    import_dr_ontology(
        build_import_service(session_factory, FakeEmbeddingService()),
        repo,
        dr_spec_dir(GOLDEN_DR_SPEC_VERSION),
    )
    service = ClaimService(SQLiteClaimRepository(session_factory), repo)
    claims_file = read_claims_file(read_jsonl(CLAIMS_FILE))
    result = import_claims_file(service, repo, claims_file)
    taxonomy = repo.get_by_identifier(claims_file.header.taxonomy)
    yield repo, service, taxonomy.id, result
    engine.dispose()


def by_key(service, taxonomy_id, key):
    return service.list_claims(ClaimFilter(taxonomy_id=taxonomy_id, keys=(key,)))[0]


def test_every_claim_and_verdict_imports(workspace):
    _, service, taxonomy_id, result = workspace

    assert result.claims == 1462
    assert service.count_claims(ClaimFilter(taxonomy_id=taxonomy_id)) == 1462
    assert result.verdicts == 10
    assert result.verdicts_under_other_verdicts == []
    assert result.unresolved_subjects == []
    # The names DR's spec ids had no entity for stay unresolved, and are few
    assert 0 < result.unresolved_references < result.references * 0.15
    assert report(result).startswith("Claims stored: 1462\n")


def test_names_resolve_to_classes_attributes_and_relationship_types(workspace):
    repo, service, taxonomy_id, _ = workspace

    claim = by_key(service, taxonomy_id, "node:api.callback#2")
    callback = repo.get_by_identifier("api_callback")
    assert claim.subject_id == callback.id
    assert claim.affected_ids[0] == callback.id
    expression = repo.get_attribute_definition(claim.affected_ids[1])
    assert (expression.class_id, expression.identifier) == (callback.id, "expression")
    assert claim.category_hint == "definition_conflict"

    uses = repo.get_property_definition_by_identifier("callback_uses_server")
    assert by_key(service, taxonomy_id, "rel:api.callback#1").affected_ids == [uses.id]


def test_a_verdict_in_the_file_becomes_the_claims_verdict(workspace):
    _, service, taxonomy_id, _ = workspace

    verdict = by_key(service, taxonomy_id, "node:security.accesscondition#1").verdict

    assert verdict.validity is Validity.REAL_DEFECT
    assert verdict.adjudicated_by == "dr-bench-gold"
    assert (verdict.severity, verdict.fix_scope) == (2, 2)
    assert verdict.rationale.startswith("Charter:")


def test_importing_again_replaces_rather_than_adds(workspace):
    repo, service, taxonomy_id, first = workspace
    before = by_key(service, taxonomy_id, "node:security.accesscondition#1")

    again = import_claims_file(service, repo, read_claims_file(read_jsonl(CLAIMS_FILE)))

    assert again.claims == first.claims
    assert service.count_claims(ClaimFilter(taxonomy_id=taxonomy_id)) == 1462
    after = by_key(service, taxonomy_id, "node:security.accesscondition#1")
    assert after.id == before.id
    assert after.verdict.adjudicated_by == before.verdict.adjudicated_by


def test_the_fixture_names_no_dr_ids_that_the_spec_resolves(workspace):
    """The file names entities by Context Studio identifier, not by DR spec id."""
    with lzma.open(CLAIMS_FILE, "rt", encoding="utf-8") as handle:
        lines = [json.loads(line) for line in handle][1:]
    _, service, taxonomy_id, _ = workspace
    unresolved = {
        ref
        for c in service.list_claims(ClaimFilter(taxonomy_id=taxonomy_id))
        for ref in c.unresolved_refs
    }

    named = {name for line in lines for name in line.get("affected", [])}
    # Every dotted DR-style id left in the file is one the spec has no entity for
    assert {n for n in named if n.count(".") >= 2} <= unresolved


def test_a_line_that_is_not_json_is_named(tmp_path):
    path = tmp_path / "claims.jsonl"
    path.write_text('{"format": "context-studio-claims"}\n\n{"key": \n')

    with pytest.raises(ClaimsFileError, match="Line 3: not JSON"):
        read_jsonl(path)
