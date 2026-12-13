"""
Port definitions for the schema node grounding pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from domain.pipelines.schema_node_grounding.scoring import GroundingCandidate


@dataclass(frozen=True)
class GroundingSourceFailure:
    """A source that could not be queried, and why (a reason fit to show a user)."""

    source: str
    reason: str


@dataclass(frozen=True)
class GroundingQueryResult:
    """What the sources answered: the candidates, and the sources that did not answer."""

    candidates: list[GroundingCandidate]
    failed_sources: list[GroundingSourceFailure]


class GroundingAdapterPort(Protocol):
    """Contract for external knowledge-source adapters used by the grounding orchestrator."""

    async def query_sources(
        self,
        label: str,
        sources: list[str],
    ) -> GroundingQueryResult:
        """
        Query one or more external sources for grounding candidates matching *label*.

        A source that cannot be queried does not fail the others: it is listed in
        the result's failed_sources with its reason. Only when every source fails
        does the call raise.

        Args:
            label: Schema node label to ground
            sources: Source identifiers to query (e.g. ["DBpedia", "ConceptNet"])

        Returns:
            Normalised candidates from the sources that answered, and the sources
            that did not
        """
        ...
