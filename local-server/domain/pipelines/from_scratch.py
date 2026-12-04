"""
A from-scratch review of a source: the baseline each extraction pipeline is
measured against (#1974).

A person starts an empty review of a source and adds every element of its
text by hand (`ProposalService.add_individual`), with no pipeline proposing
anything. The review is an individual-extraction proposal of the source with
no operations, whose origin names the implementation `from_scratch`, so each
element added records its review time and an applied decision flagged as
added, like any extraction's, and review value reads the origin as its
baseline row (`domain.pipelines.review_value`).

A from-scratch review is never superseded by a pipeline's extraction of the
same source (their implementations differ), and starting one again for the
same source and dataset while one is open resumes that one.
"""

from __future__ import annotations

from domain.extraction.ports import SourceRepository
from domain.ontology.ports import OntologyRepository
from domain.pipelines.source_extraction import dataset_of, ready_source
from domain.versioning.proposal_service import ProposalService
from domain.versioning.proposals import (
    INDIVIDUAL_EXTRACTION,
    ChangeProposal,
    ProposalOrigin,
    ProposalSource,
    ProposalStatus,
)
from domain.versioning.provenance import SOURCE_ID

# The implementation a from-scratch review's origin names: no pipeline ran
FROM_SCRATCH = "from_scratch"
# Its origin. Nothing configures it, so its configuration, version and digest are fixed.
FROM_SCRATCH_ORIGIN = ProposalOrigin(
    pipeline_type=INDIVIDUAL_EXTRACTION,
    implementation_id=FROM_SCRATCH,
    configuration_ref=FROM_SCRATCH,
    configuration_version=1,
    digest=FROM_SCRATCH,
)
MAX_TITLE_SOURCE_CHARS = 400
# The reviews start resumes: one still open, else one whose additions are all applied
RESUMABLE = (ProposalStatus.OPEN, ProposalStatus.DONE)


def is_from_scratch(origin: ProposalOrigin | None) -> bool:
    """Whether an origin is a from-scratch review's: the baseline, no pipeline."""
    return origin is not None and origin.implementation_id == FROM_SCRATCH


class FromScratchReviewService:
    """Starts from-scratch reviews of sources."""

    def __init__(
        self,
        sources: SourceRepository,
        ontology_repo: OntologyRepository,
        proposals: ProposalService,
    ) -> None:
        self._sources = sources
        self._repo = ontology_repo
        self._proposals = proposals

    def start(self, source_id: str, dataset: str) -> ChangeProposal:
        """
        Start a from-scratch review of a ready source in a dataset of its
        taxonomy, or resume the one of the same source and dataset that is
        open, else done (a reverted or withdrawn one is not resumed).

        Args:
            source_id: The source; it must be ready and not removed
            dataset: The dataset the reviewer's elements go into (id or identifier)

        Returns:
            The review: a proposal with no operations to start with

        Raises:
            EntityNotFoundError: If the source, or the dataset in its taxonomy,
                doesn't exist
            SourceNotReadyError: If the source is fetching, failed or removed
        """
        source = ready_source(self._sources, source_id)
        dataset_id = dataset_of(self._repo, source.taxonomy_id, dataset)
        # A review is done once every element added so far is applied, which is
        # after each addition, so a done one is resumed as well as an open one.
        for status in RESUMABLE:
            reviews = self._proposals.list_proposals(
                taxonomy_id=source.taxonomy_id,
                status=status,
                source=ProposalSource.PIPELINE,
                implementation_id=FROM_SCRATCH,
                dataset_id=dataset_id,
                source_id=source.id,
                limit=1,
            )
            if reviews:
                return self._proposals.get(reviews[0].id)
        return self._proposals.open_for_review(
            taxonomy_id=source.taxonomy_id,
            title=f"From scratch: {source.title[:MAX_TITLE_SOURCE_CHARS]}",
            dataset_id=dataset_id,
            client_metadata={
                SOURCE_ID: source.id,
                "pipeline": INDIVIDUAL_EXTRACTION,
                "pages": None,
                "origin": FROM_SCRATCH_ORIGIN.to_json(),
            },
            rationale=(
                "A from-scratch review: no pipeline proposed anything. Every element is"
                " added by hand from the source's text, timed like any review, as the"
                " baseline extraction pipelines are measured against."
            ),
            source_detail=f"from-scratch review of source {source.id}",
        )
