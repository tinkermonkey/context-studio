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
            # An alternative label is matched like the title (a merged-away title)
            for name in {n.casefold() for n in (existing.title, *existing.alternative_labels)}:
                by_title.setdefault(name, []).append(existing)
        keys = ExistingKeys(self._repo, dataset_id)
        similar = self._similar(dataset_id, creates)

        all_matches: dict[str, dict[str, tuple[DuplicateMatch, float | None]]] = {}
        for create_id, (title, class_ids, _) in creates.items():
            matches: dict[str, tuple[DuplicateMatch, float | None]] = {}
            for same_title in by_title.get(title.casefold(), []):
                matches[same_title.id] = (DuplicateMatch.TITLE, None)
            real_classes = [c for c in class_ids if not c.startswith("$")]
            key = LabelKeys([title]).key(title)
            for individual_id in keys.matches(key, real_classes):
                matches.setdefault(individual_id, (DuplicateMatch.KEY, None))
            for individual_id, closeness in similar.get(create_id, []):
                matches.setdefault(individual_id, (DuplicateMatch.SIMILARITY, closeness))
            if matches:
                all_matches[create_id] = matches

        runs = self._creation_runs(list({i for m in all_matches.values() for i in m}))
        class_titles: dict[str, str | None] = {}
        found: dict[str, list[PossibleDuplicate]] = {}
        for create_id, matches in all_matches.items():
            _, class_ids, offered = creates[create_id]
            flags = []
            for individual_id, (how, score) in matches.items():
                individual = individuals.get(individual_id)
                if individual is None:
                    continue
                for class_id in individual.class_ids:
                    if class_id not in class_titles:
                        cls = self._repo.get_class(class_id)
                        class_titles[class_id] = cls.title if cls is not None else None
                flags.append(
                    PossibleDuplicate(
                        individual_id=individual.id,
                        title=individual.title,
                        class_ids=tuple(individual.class_ids),
                        class_titles=tuple(
                            t for c in individual.class_ids if (t := class_titles[c]) is not None
                        ),
                        matched_by=how,
                        similarity=round(score, 4) if score is not None else None,
                        same_class=bool(set(individual.class_ids) & set(class_ids)),
                        offered=individual_id in offered,
                        created_at=individual.created_at,
                        proposal_id=runs.get(individual_id),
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

    def _creation_runs(self, individual_ids: Sequence[str]) -> dict[str, str | None]:
        """The batch run (a proposal's id) that created each individual, in one read."""
        if self._changes is None or not individual_ids:
            return {}
        try:
            return self._changes.creation_runs(list(individual_ids))
        except Exception:  # noqa: BLE001 - reading a proposal never fails on a hint
            _logger.warning("Change history of possible duplicates unreadable", exc_info=True)
            return {}


_STRENGTH = {DuplicateMatch.TITLE: 0, DuplicateMatch.KEY: 1, DuplicateMatch.SIMILARITY: 2}


def _strength(flag: PossibleDuplicate) -> tuple[int, int, float]:
    """Exact title in a class of the create first, then other titles, keys, then closest similarity."""
    return (
        0 if flag.matched_by is DuplicateMatch.TITLE and flag.same_class else 1,
        _STRENGTH[flag.matched_by],
        -(flag.similarity or 0.0),
    )
