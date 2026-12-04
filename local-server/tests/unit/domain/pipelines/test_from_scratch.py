"""
Unit tests (#1974): a from-scratch review of a source starts empty, with no
pipeline, and records what its reviewer adds like any review.
"""

from dataclasses import replace
from datetime import datetime, timezone

import pytest

from domain.extraction.exceptions import SourceNotReadyError
from domain.extraction.sources import Source, SourceStatus
from domain.ontology.exceptions import EntityNotFoundError
from domain.pipelines.from_scratch import (
    FROM_SCRATCH,
    FROM_SCRATCH_ORIGIN,
    FromScratchReviewService,
    is_from_scratch,
)
from domain.pipelines.review_value import review_value
from domain.versioning.exceptions import ProposalValidationError
from domain.versioning.gold import DecisionFilter, DecisionKind
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    OperationStatus,
    ProposalOrigin,
    ProposalSource,
    ProposalStatus,
)
from tests.fakes.fake_entity_source_repository import FakeEntitySourceRepository
from tests.fakes.fake_source_repository import FakeSourceRepository
from tests.unit.domain.versioning.test_proposal_service import (  # noqa: F401 - fixtures
    graph,
    ontology,
    proposals,
    publisher,
    repo,
    reverter,
)

TEXT = "The Study faces the hall. A Pantry sits off the Den, by the Study."


@pytest.fixture()
def source_repo():
    return FakeSourceRepository()


@pytest.fixture()
def dataset(ontology, graph):
    [only] = ontology.list_datasets(graph["taxonomy"])
    return only


@pytest.fixture()
def source(source_repo, graph, dataset):
    return source_repo.save(
        Source(
            taxonomy_id=graph["taxonomy"],
            dataset_id=dataset.id,
            kind="text",
            title="Floor plan notes",
            text=TEXT,
            chars=len(TEXT),
            pages=1,
            page_starts=[0],
        )
    )


@pytest.fixture()
def service(proposals, ontology, repo, reverter, source_repo):
    return ProposalService(
        proposals,
        ontology,
        repo,
        reverter,
        entity_sources=FakeEntitySourceRepository(),
        source_repo=source_repo,
    )


@pytest.fixture()
def reviews(source_repo, repo, service):
    return FromScratchReviewService(source_repo, repo, service)


def passage(quote, source):
    start = TEXT.index(quote)
    return {"source_id": source.id, "start": start, "end": start + len(quote), "quote": quote}


class TestStart:
    def test_it_is_an_empty_extraction_of_the_source_with_no_pipeline(
        self, reviews, source, dataset
    ):
        review = reviews.start(source.id, dataset.identifier)

        assert review.operations == []
        assert review.status is ProposalStatus.OPEN
        assert review.source is ProposalSource.PIPELINE
        assert review.extracted_from_source and review.review_only
        assert review.dataset_id == dataset.id
        assert review.origin == FROM_SCRATCH_ORIGIN
        assert review.client_metadata["pipeline"] == "individual_extraction"
        assert review.title == "From scratch: Floor plan notes"

    def test_it_resumes_the_open_review_of_the_same_source_and_dataset(
        self, reviews, source, dataset
    ):
        first = reviews.start(source.id, dataset.id)

        assert reviews.start(source.id, dataset.identifier).id == first.id

    def test_another_dataset_gets_a_review_of_its_own(self, reviews, source, dataset, ontology):
        other = ontology.create_dataset(source.taxonomy_id, "other", "Other")

        first = reviews.start(source.id, dataset.id)

        assert reviews.start(source.id, other.id).id != first.id

    def test_a_review_with_elements_added_is_resumed(
        self, reviews, service, source, dataset, graph
    ):
        first = reviews.start(source.id, dataset.id)
        service.add_individual(first.id, "Pantry", [graph["room"]], passage("Pantry", source))

        assert reviews.start(source.id, dataset.id).id == first.id

    @pytest.mark.parametrize("status", [ProposalStatus.REVERTED, ProposalStatus.WITHDRAWN])
    def test_a_reverted_or_withdrawn_review_is_not_resumed(
        self, reviews, source, dataset, proposals, status
    ):
        first = reviews.start(source.id, dataset.id)
        proposals.set_status(first.id, status)

        assert reviews.start(source.id, dataset.id).id != first.id

    def test_a_pipelines_open_extraction_is_not_resumed(
        self, reviews, service, source, dataset, graph
    ):
        service.open_for_review(
            graph["taxonomy"],
            "Extraction",
            dataset.id,
            {
                "source_id": source.id,
                "origin": (
                    ProposalOrigin("individual_extraction", "single_call", "c", 1, "d").to_json()
                ),
            },
        )

        assert is_from_scratch(reviews.start(source.id, dataset.id).origin)

    def test_an_unknown_source_or_dataset_is_refused(self, reviews, source):
        with pytest.raises(EntityNotFoundError):
            reviews.start("missing", "default")
        with pytest.raises(EntityNotFoundError):
            reviews.start(source.id, "missing")

    @pytest.mark.parametrize(
        "change",
        [
            {"status": SourceStatus.FETCHING},
            {"status": SourceStatus.FAILED},
            {"removed_at": datetime(2026, 12, 1, tzinfo=timezone.utc)},
        ],
    )
    def test_a_source_not_ready_is_refused(self, reviews, source, source_repo, dataset, change):
        source_repo.save(replace(source, **change))

        with pytest.raises(SourceNotReadyError):
            reviews.start(source.id, dataset.id)


class TestReviewingFromScratch:
    def test_an_added_element_is_timed_and_decided_like_any_review(
        self, reviews, service, source, dataset, graph, proposals
    ):
        review = reviews.start(source.id, dataset.id)

        added = service.add_individual(
            review.id, "Pantry", [graph["room"]], passage("Pantry", source), review_ms=4000
        )

        [pantry] = added.operations
        assert pantry.status is OperationStatus.APPLIED and pantry.added_by_reviewer
        assert added.status is ProposalStatus.DONE
        [decision] = service.list_decisions(DecisionFilter(proposal_id=review.id))
        assert decision.decision is DecisionKind.APPLIED
        assert decision.added and decision.review_ms == 4000
        assert decision.origin == FROM_SCRATCH_ORIGIN.to_json()

    def test_review_value_reads_it_as_the_baseline(self, reviews, service, source, dataset, graph):
        review = reviews.start(source.id, dataset.id)
        service.add_individual(
            review.id, "Pantry", [graph["room"]], passage("Pantry", source), review_ms=60_000
        )

        report = review_value(service.list_decisions(DecisionFilter()), {})

        [row] = report.by_origin
        assert row.baseline and row.origin.implementation_id == FROM_SCRATCH
        assert (row.value.added, row.value.minutes_per_kept_element) == (1, 1.0)
        assert report.total.reviews == 0


class TestOpenForReview:
    def test_it_needs_a_source(self, service, graph, dataset):
        with pytest.raises(ProposalValidationError) as caught:
            service.open_for_review(graph["taxonomy"], "Review", dataset.id, {})

        assert "source_id" in str(caught.value)

    def test_it_needs_a_dataset_of_the_taxonomy(self, service, graph, source):
        with pytest.raises(ProposalValidationError) as caught:
            service.open_for_review(
                graph["taxonomy"], "Review", "missing", {"source_id": source.id}
            )

        assert [e.code for e in caught.value.errors] == ["dataset_not_found"]

    def test_it_needs_a_source_of_the_taxonomy(self, service, graph, dataset):
        with pytest.raises(ProposalValidationError) as caught:
            service.open_for_review(graph["taxonomy"], "Review", dataset.id, {"source_id": "x"})

        assert [e.code for e in caught.value.errors] == ["source_not_found"]

    def test_nothing_is_stored_when_refused(self, service, graph, proposals):
        with pytest.raises(ProposalValidationError):
            service.open_for_review(graph["taxonomy"], "Review", "missing", {})

        assert service.list_proposals() == []

    def test_an_empty_review_stays_open_when_settled(self, reviews, source, dataset):
        review = reviews.start(source.id, dataset.id)

        assert review.settle_status() is ProposalStatus.OPEN
