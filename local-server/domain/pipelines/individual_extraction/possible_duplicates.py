"""
The individuals of a dataset a pending individual create may duplicate (#2067),
found with the matching extraction uses (`source_operations`), against the
dataset as it is now rather than as it was when the proposal was made.

It only finds and explains: what the reviewer does with a match (create the
individual anyway, or use the existing one) is theirs to decide.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from datetime import datetime

from domain.ontology.entities import Individual
from domain.ontology.ports import (
    EmbeddingService,
    IndividualVectorIndex,
    OntologyRepository,
)
from domain.pipelines.individual_extraction.labels import LabelKeys
from domain.pipelines.individual_extraction.source_operations import ExistingKeys
from domain.versioning.ports import ChangeRepository
from domain.versioning.proposals import DuplicateMatch, PossibleDuplicate
from domain.versioning.value_objects import ChangeOperation

_logger = logging.getLogger(__name__)

# The most similar individuals asked of the index for one create
_TOP_K = 5


class IndividualDuplicateFinder:
    """
    Finds, for each individual create, the individuals of its dataset it may
    duplicate: one with its title in any class (said apart by `same_class`), one
    of its classes with the same `individual_key`, and, when an index is given,
    one of its classes whose title embedding is at least `threshold` close (the
    recognition threshold). Each says where it came from, when the change
    history records it.
    """

    def __init__(
        self,
        repo: OntologyRepository,
        individual_index: IndividualVectorIndex | None = None,
        embedding_service: EmbeddingService | None = None,
        threshold: float = 0.90,
        changes: ChangeRepository | None = None,
    ) -> None:
        self._repo = repo
        self._index = individual_index
        self._embedding = embedding_service
        self._threshold = threshold
        self._changes = changes

    def find(
        self, dataset_id: str, creates: Mapping[str, tuple[str, Sequence[str], Sequence[str]]]
    ) -> dict[str, list[PossibleDuplicate]]:
        """See PossibleDuplicateFinder.find."""
        if not creates:
            return {}
        individuals = {
            i.id: i for i in self._repo.list_individuals(limit=None, dataset_id=dataset_id)
        }
        by_title: dict[str, list[Individual]] = {}
        for existing in individuals.values():
            by_title.setdefault(existing.title.casefold(), []).append(existing)
        keys = ExistingKeys(self._repo, dataset_id)
        similar = self._similar(dataset_id, creates)

        found: dict[str, list[PossibleDuplicate]] = {}
        origins: dict[str, tuple[datetime | None, str | None]] = {}
        for create_id, (title, class_ids, offered) in creates.items():
            matches: dict[str, tuple[DuplicateMatch, float | None]] = {}
            for same_title in by_title.get(title.casefold(), []):
                matches[same_title.id] = (DuplicateMatch.TITLE, None)
            real_classes = [c for c in class_ids if not c.startswith("$")]
            key = LabelKeys([title]).key(title)
            for individual_id in keys.matches(key, real_classes):
                matches.setdefault(individual_id, (DuplicateMatch.KEY, None))
            for individual_id, closeness in similar.get(create_id, []):
                matches.setdefault(individual_id, (DuplicateMatch.SIMILARITY, closeness))
            flags = []
            for individual_id, (how, score) in matches.items():
                individual = individuals.get(individual_id)
                if individual is None:
                    continue
                if individual_id not in origins:
                    origins[individual_id] = self._origin(individual)
                created_at, proposal_id = origins[individual_id]
                classes = [self._repo.get_class(c) for c in individual.class_ids]
                flags.append(
                    PossibleDuplicate(
                        individual_id=individual.id,
                        title=individual.title,
                        class_ids=tuple(individual.class_ids),
                        class_titles=tuple(c.title for c in classes if c is not None),
                        matched_by=how,
                        similarity=round(score, 4) if score is not None else None,
                        same_class=bool(set(individual.class_ids) & set(class_ids)),
                        offered=individual_id in offered,
                        created_at=created_at,
                        proposal_id=proposal_id,
                    )
                )
            if flags:
                found[create_id] = sorted(flags, key=_strength)
        return found

    def _similar(
        self, dataset_id: str, creates: Mapping[str, tuple[str, Sequence[str], Sequence[str]]]
    ) -> dict[str, list[tuple[str, float]]]:
        """Each create's individuals within the threshold, by one batch of embeddings."""
        if self._index is None or self._embedding is None:
            return {}
        ids = [
            i
            for i, (_, classes, _) in creates.items()
            if any(not c.startswith("$") for c in classes)
        ]
        if not ids:
            return {}
        try:
            vectors = self._embedding.embed_batch([creates[i][0] for i in ids])
            return {
                create_id: [
                    (m.individual_id, m.score)
                    for m in self._index.search(
                        vector,
                        class_ids=[c for c in creates[create_id][1] if not c.startswith("$")],
                        top_k=_TOP_K,
                        threshold=self._threshold,
                        dataset_id=dataset_id,
                    )
                ]
                for create_id, vector in zip(ids, vectors)
            }
        except Exception:  # noqa: BLE001 - reading a proposal never fails on a hint
            _logger.warning("Similarity search for possible duplicates failed", exc_info=True)
            return {}

    def _origin(self, individual: Individual) -> tuple[datetime | None, str | None]:
        """When the individual was created and the batch run (a proposal's id) that created it."""
        if self._changes is None:
            return individual.created_at, None
        try:
            events = self._changes.get_changes(entity_id=individual.id, limit=None).events
        except Exception:  # noqa: BLE001 - reading a proposal never fails on a hint
            _logger.warning("Change history of %s unreadable", individual.id, exc_info=True)
            return individual.created_at, None
        created = [e for e in events if e.operation is ChangeOperation.CREATE]
        if not created:
            return individual.created_at, None
        first = min(created, key=lambda e: e.timestamp)
        return individual.created_at or first.timestamp, first.batch_run_id


_STRENGTH = {DuplicateMatch.TITLE: 0, DuplicateMatch.KEY: 1, DuplicateMatch.SIMILARITY: 2}


def _strength(flag: PossibleDuplicate) -> tuple[int, int, float]:
    """Exact title in a class of the create first, then other titles, keys, then closest similarity."""
    return (
        0 if flag.matched_by is DuplicateMatch.TITLE and flag.same_class else 1,
        _STRENGTH[flag.matched_by],
        -(flag.similarity or 0.0),
    )
