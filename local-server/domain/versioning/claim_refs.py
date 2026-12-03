"""
How a claim names the entities it is about.

A claim names entities by Context Studio identifier, so a client that never
sees the workspace's ids can write one: a taxonomy, scheme, class or
relationship type by its identifier, an attribute as "<class identifier>.
<attribute identifier>". An id is accepted too. The notes-to-claims pipeline
asks its splitter for these names, and the claims file format
(domain.interchange.claims_file) carries them.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from domain.ontology.entities import Class
from domain.ontology.ports import OntologyRepository


class EntityRefResolver:
    """
    Maps the names a split returns to the taxonomy's entity ids: an id, an
    identifier (taxonomy, scheme, class or relationship type), or
    "<class id or identifier>.<attribute identifier>". A name that matches
    nothing, or an entity outside the taxonomy, resolves to None.
    """

    def __init__(
        self, repo: OntologyRepository, in_taxonomy: Callable[[set[str]], set[str]]
    ) -> None:
        """
        Args:
            repo: The ontology
            in_taxonomy: Ids -> those a claim of the taxonomy may name
                (ClaimService.in_taxonomy for the run's taxonomy)
        """
        self._repo = repo
        self._in_taxonomy = in_taxonomy
        self._resolved: dict[str, Optional[str]] = {}

    def resolve(self, ref: str) -> Optional[str]:
        ref = ref.strip()
        if ref not in self._resolved:
            entity_id = self._candidate(ref) if ref else None
            if entity_id is not None and not self._in_taxonomy({entity_id}):
                entity_id = None
            self._resolved[ref] = entity_id
        return self._resolved[ref]

    def _candidate(self, ref: str) -> Optional[str]:
        repo = self._repo
        if (
            repo.get_class(ref)
            or repo.get_property_definition(ref)
            or repo.get_attribute_definition(ref)
            or repo.get_concept_scheme(ref)
            or repo.get_taxonomy(ref)
        ):
            return ref
        entity = repo.get_by_identifier(ref) or repo.get_property_definition_by_identifier(ref)
        if entity is not None:
            return entity.id
        owner, _, name = ref.rpartition(".")
        class_id = self._class_id(owner) if owner and name else None
        if class_id is None:
            return None
        return next(
            (
                a.id
                for a in repo.list_attribute_definitions(class_id=class_id, limit=None)
                if a.identifier == name
            ),
            None,
        )

    def _class_id(self, ref: str) -> Optional[str]:
        if self._repo.get_class(ref) is not None:
            return ref
        entity = self._repo.get_by_identifier(ref)
        return entity.id if isinstance(entity, Class) else None
