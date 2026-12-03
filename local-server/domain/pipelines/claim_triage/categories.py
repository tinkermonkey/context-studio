"""
The categories a claim's verdict may take: those its triage was configured with.

A triage run asks the decision model to choose among the categories its
configuration lists (a client with its own vocabulary lists its own). A
person's verdict is gold for that run, so it is given in the same vocabulary:
every category the run was configured with, not only those the model returned
probabilities for.
"""

from __future__ import annotations

from typing import Any, Optional

from domain.pipelines.entities import PipelineRun, PipelineType
from domain.pipelines.exceptions import PipelineSelectionError
from domain.pipelines.ports import PipelineRunRepository
from domain.pipelines.selection import PipelineResolver
from domain.versioning.claims import ClaimFilter, ClaimService

from .configurations.default import DEFAULT_CATEGORIES


class ClaimTriageCategories:
    """Finds the triage configuration behind a claim and reads its categories."""

    def __init__(
        self, claims: ClaimService, runs: PipelineRunRepository, resolver: PipelineResolver
    ) -> None:
        self._claims = claims
        self._runs = runs
        self._resolver = resolver

    def for_claim(self, claim_id: str) -> dict[str, str]:
        """
        The categories (category -> when it applies, in the configuration's
        order) of the first of: the configuration version the claim's triage
        run was pinned to; for a claim no run triaged (untriaged, or triaged by
        an import), that of the run behind the taxonomy's most recently triaged
        claim; the default triage configuration. A configuration that lists
        none has the default set, as the triage pipeline does.

        Raises:
            EntityNotFoundError: If there is no such claim
        """
        claim = self._claims.get(claim_id)
        run = self._run(claim.triage.run_id if claim.triage else None)
        if run is None:
            run = self._latest_run(claim.taxonomy_id)
        return dict(self._config(run).get("categories") or DEFAULT_CATEGORIES)

    def _run(self, run_id: Optional[str]) -> Optional[PipelineRun]:
        return self._runs.get(run_id) if run_id else None

    def _latest_run(self, taxonomy_id: str) -> Optional[PipelineRun]:
        """The run behind the taxonomy's most recently triaged claim, if a run triaged any."""
        triages = [
            c.triage
            for c in self._claims.list_claims(ClaimFilter(taxonomy_id=taxonomy_id, triaged=True))
            if c.triage and c.triage.run_id
        ]
        for triage in sorted(triages, key=lambda t: t.triaged_at, reverse=True):
            run = self._run(triage.run_id)
            if run is not None:
                return run
        return None

    def _config(self, run: Optional[PipelineRun]) -> dict[str, Any]:
        """
        The configuration version the run was pinned to; when that is no longer
        registered (a user configuration removed since), its implementation's
        default; without a run, the triage pipeline's default.
        """
        if run is not None:
            selection = self._resolver.pinned(
                run.pipeline_type,
                run.implementation_id,
                run.configuration_slug,
                run.configuration_version,
            )
            if selection is not None:
                return selection.config
        try:
            return self._resolver.resolve(
                PipelineType.CLAIM_TRIAGE, run.implementation_id if run else None
            ).config
        except PipelineSelectionError:
            return {}
