"""The categories a claim's verdict may take: those its triage was configured with (#1919)."""

from datetime import datetime, timedelta, timezone

import pytest

from domain.ontology.entities import Taxonomy
from domain.ontology.exceptions import EntityNotFoundError
from domain.pipelines.claim_triage import register_claim_triage
from domain.pipelines.claim_triage.categories import ClaimTriageCategories
from domain.pipelines.claim_triage.configurations.default import DEFAULT_CATEGORIES
from domain.pipelines.entities import ClaimTriageRun, PipelineType
from domain.pipelines.registry import (
    PipelineConfigurationRegistry,
    PipelineImplementationRegistry,
)
from domain.pipelines.selection import PipelineResolver
from domain.versioning.claims import Claim, ClaimService, ClaimTriage, NoteSource
from tests.fakes.fake_claim_repository import FakeClaimRepository
from tests.fakes.fake_ontology_repository import FakeOntologyRepository

T = "t"
CLIENT = {"naming": "A name is wrong", "typing": "An attribute's type is wrong"}
OTHER = {"scope": "Out of the taxonomy's scope"}


class FakeRuns:
    def __init__(self, *runs):
        self.runs = {run.id: run for run in runs}

    def get(self, run_id):
        return self.runs.get(run_id)


def run(run_id, configuration="client", version=1):
    return ClaimTriageRun(
        id=run_id,
        batch_run_id="b",
        implementation_id="default",
        configuration_ref=configuration,
        configuration_slug=configuration,
        configuration_version=version,
    )


@pytest.fixture()
def configurations():
    implementations = PipelineImplementationRegistry()
    configurations = PipelineConfigurationRegistry()
    register_claim_triage(implementations, configurations)
    configurations.register(PipelineType.CLAIM_TRIAGE, "default", "client", {"categories": CLIENT})
    configurations.register(PipelineType.CLAIM_TRIAGE, "default", "other", {"categories": OTHER})
    configurations.register(PipelineType.CLAIM_TRIAGE, "default", "bare", {"description": "x"})
    return PipelineResolver(implementations, configurations)


@pytest.fixture()
def claims():
    ontology = FakeOntologyRepository()
    ontology.save_taxonomy(Taxonomy(id=T, identifier="tax_one", title="T"))
    ontology.save_taxonomy(Taxonomy(id="t2", identifier="tax_two", title="T2"))
    return ClaimService(FakeClaimRepository(), ontology)


def submit(claims, key, taxonomy_id=T):
    claim = Claim(
        taxonomy_id=taxonomy_id,
        key=key,
        text=f"Claim {key}",
        note_ref=key,
        note_source=NoteSource.REVIEWER,
    )
    return claims.submit(taxonomy_id, [claim])[0]


def triage(claims, claim, run_id=None, hours_ago=0, probabilities=None):
    claims.save_triage(
        claim.id,
        ClaimTriage(
            validity="real_defect",
            model="m",
            category_probabilities=probabilities or {},
            run_id=run_id,
            triaged_at=datetime.now(timezone.utc) - timedelta(hours=hours_ago),
        ),
    )


def categories(claims, runs, resolver, claim):
    return ClaimTriageCategories(claims, runs, resolver).for_claim(claim.id)


def test_a_triaged_claim_gets_every_category_its_run_was_configured_with(claims, configurations):
    claim = submit(claims, "n#1")
    # The decision model returned a probability for one category only
    triage(claims, claim, "r1", probabilities={"naming": 1.0})
    assert categories(claims, FakeRuns(run("r1")), configurations, claim) == CLIENT


def test_an_untriaged_claim_gets_the_taxonomys_latest_triage_runs(claims, configurations):
    older, newer, untriaged = (submit(claims, k) for k in ("n#1", "n#2", "n#3"))
    triage(claims, older, "r-old", hours_ago=5)
    triage(claims, newer, "r-new", hours_ago=1)
    runs = FakeRuns(run("r-old", "other"), run("r-new", "client"))
    assert categories(claims, runs, configurations, untriaged) == CLIENT


def test_a_claim_triaged_without_a_run_also_takes_the_taxonomys(claims, configurations):
    by_run, imported = submit(claims, "n#1"), submit(claims, "n#2")
    triage(claims, by_run, "r1", hours_ago=2)
    triage(claims, imported, run_id=None)
    assert categories(claims, FakeRuns(run("r1")), configurations, imported) == CLIENT


def test_another_taxonomys_runs_do_not_count(claims, configurations):
    elsewhere, here = submit(claims, "n#1", "t2"), submit(claims, "n#2")
    triage(claims, elsewhere, "r1")
    assert categories(claims, FakeRuns(run("r1")), configurations, here) == DEFAULT_CATEGORIES


def test_with_no_run_to_go_by_it_is_the_default_configurations(claims, configurations):
    claim = submit(claims, "n#1")
    triage(claims, claim, "gone")  # its run no longer exists
    assert categories(claims, FakeRuns(), configurations, claim) == DEFAULT_CATEGORIES


def test_a_configuration_no_longer_registered_falls_back_to_the_default(claims, configurations):
    claim = submit(claims, "n#1")
    triage(claims, claim, "r1")
    runs = FakeRuns(run("r1", "client", version=7))
    assert categories(claims, runs, configurations, claim) == DEFAULT_CATEGORIES


def test_a_configuration_listing_no_categories_has_the_default_set(claims, configurations):
    claim = submit(claims, "n#1")
    triage(claims, claim, "r1")
    assert categories(claims, FakeRuns(run("r1", "bare")), configurations, claim) == (
        DEFAULT_CATEGORIES
    )


def test_an_unknown_claim_is_not_found(claims, configurations):
    with pytest.raises(EntityNotFoundError):
        ClaimTriageCategories(claims, FakeRuns(), configurations).for_claim("nope")
