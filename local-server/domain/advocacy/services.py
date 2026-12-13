"""
AdvocateService: create, edit and retire advocates, and set each taxonomy's panel.

Retiring an advocate takes it off every panel; it can't be edited or seated
again. Its opinions are kept.
"""

from __future__ import annotations

import logging
from contextlib import nullcontext
from typing import TYPE_CHECKING
from uuid import uuid4

from domain.advocacy.entities import Advocate, AdvocateVersion, HitRate
from domain.advocacy.exceptions import (
    AdvocateNotFoundError,
    AdvocateRetiredError,
    EmptyPanelError,
)
from domain.ontology.exceptions import EntityNotFoundError

if TYPE_CHECKING:
    from domain.advocacy.ports import AdvocateRepository
    from domain.ontology.ports import OntologyRepository
    from domain.ports import TransactionScope

logger = logging.getLogger(__name__)


class AdvocateService:
    """The write path for advocates and panels, and their reads."""

    def __init__(
        self,
        advocates: AdvocateRepository,
        ontology: OntologyRepository,
        transaction_scope: TransactionScope | None = None,
    ) -> None:
        """
        Args:
            advocates: Stores advocates and panels
            ontology: Tells whether a panel's taxonomy exists
            transaction_scope: Makes a retire one write (retired and off every
                panel, or neither); without one they are two
        """
        self._advocates = advocates
        self._ontology = ontology
        self._transaction_scope = transaction_scope

    # ----------------------------------------------------------------- reads

    def get(self, advocate_id: str) -> Advocate | None:
        return self._advocates.get(advocate_id)

    def get_version(self, advocate_id: str, version: int) -> AdvocateVersion | None:
        """The persona as it was at that version, if the advocate had one."""
        return self._advocates.get_version(advocate_id, version)

    def list_advocates(self, include_retired: bool = False) -> list[Advocate]:
        """Advocates by name; retired ones only when asked."""
        return self._advocates.list_advocates(include_retired)

    def hit_rates(self) -> dict[str, dict[int, HitRate]]:
        """
        Each advocate's judged claims by persona version, for the advocates that
        have any (see HitRate): advocate id -> version -> counts.
        """
        return self._advocates.hit_rates()

    def get_panel(self, taxonomy_id: str) -> list[Advocate]:
        """
        The advocates on a taxonomy's panel, by name.

        Raises:
            EntityNotFoundError: if there is no such taxonomy
        """
        self._taxonomy(taxonomy_id)
        return [a for a in self._advocates.get_panel(taxonomy_id) if not a.retired]

    def advocates_to_ask(self, taxonomy_id: str, advocate_ids: list[str] | None) -> list[Advocate]:
        """
        The advocates a review of a proposal on this taxonomy asks: those named
        (each once, in order), or the taxonomy's panel.

        Raises:
            EntityNotFoundError: if the panel is asked and there is no such taxonomy
            EmptyPanelError: if the panel is asked and has no advocates
            AdvocateNotFoundError: if a named advocate doesn't exist
            AdvocateRetiredError: if a named advocate is retired
        """
        if advocate_ids is None:
            panel = self.get_panel(taxonomy_id)
            if not panel:
                raise EmptyPanelError(taxonomy_id)
            return panel
        advocates = []
        for advocate_id in dict.fromkeys(advocate_ids):
            advocate = self._advocate(advocate_id)
            if advocate.retired:
                raise AdvocateRetiredError(advocate_id)
            advocates.append(advocate)
        return advocates

    # ---------------------------------------------------------------- writes

    def create(
        self,
        name: str,
        constituent: str,
        perspective: str,
        configuration_ref: str | None = None,
        stated_bar: str | None = None,
    ) -> Advocate:
        """
        Define an advocate, at version 1.

        Raises:
            ValueError: if the name, constituent or perspective is empty
            DuplicateAdvocateError: if another advocate has the name
        """
        advocate = self._advocates.save(
            Advocate(
                id=str(uuid4()),
                name=name,
                constituent=constituent,
                perspective=perspective,
                configuration_ref=configuration_ref,
                stated_bar=stated_bar,
            )
        )
        logger.info("Advocate %s created (%s)", advocate.id, advocate.name)
        return advocate

    def update(
        self,
        advocate_id: str,
        *,
        name: str | None = None,
        constituent: str | None = None,
        perspective: str | None = None,
        configuration_ref: str | None = None,
        clear_configuration_ref: bool = False,
        stated_bar: str | None = None,
        clear_stated_bar: bool = False,
    ) -> Advocate:
        """
        Edit an advocate's persona: a change bumps its version and digest, and
        an edit that changes nothing stores nothing.

        Raises:
            AdvocateNotFoundError: if there is no such advocate
            AdvocateRetiredError: if it is retired
            ValueError: if a new value is empty
            DuplicateAdvocateError: if another advocate has the new name
            AdvocateEditConflictError: if another edit made the same version
                meanwhile (nothing is stored)
        """
        advocate = self._advocate(advocate_id)
        if advocate.retired:
            raise AdvocateRetiredError(advocate_id)
        changed = advocate.edit(
            name=name,
            constituent=constituent,
            perspective=perspective,
            configuration_ref=configuration_ref,
            clear_configuration_ref=clear_configuration_ref,
            stated_bar=stated_bar,
            clear_stated_bar=clear_stated_bar,
        )
        if not changed:
            return advocate
        saved = self._advocates.save(advocate)
        logger.info(
            "Advocate %s edited to version %d (digest %s)", saved.id, saved.version, saved.digest
        )
        return saved

    def retire(self, advocate_id: str) -> Advocate:
        """
        Retire an advocate and take it off every panel. Retiring one that is
        already retired changes nothing.

        Raises:
            AdvocateNotFoundError: if there is no such advocate
        """
        advocate = self._advocate(advocate_id)
        if not advocate.retire():
            return advocate
        scope = self._transaction_scope.atomic() if self._transaction_scope else nullcontext()
        with scope:
            saved = self._advocates.save(advocate)
            self._advocates.remove_from_panels(advocate_id)
        logger.info("Advocate %s retired and taken off every panel", advocate_id)
        return saved

    def set_panel(self, taxonomy_id: str, advocate_ids: list[str]) -> list[Advocate]:
        """
        Replace a taxonomy's panel. An id given twice is seated once; an empty
        list clears the panel.

        Returns:
            The panel, by name

        Raises:
            EntityNotFoundError: if there is no such taxonomy
            AdvocateNotFoundError: if an advocate doesn't exist
            AdvocateRetiredError: if an advocate is retired
        """
        self._taxonomy(taxonomy_id)
        ids = list(dict.fromkeys(str(a) for a in advocate_ids))
        for advocate_id in ids:
            if self._advocate(advocate_id).retired:
                raise AdvocateRetiredError(advocate_id)
        self._advocates.set_panel(taxonomy_id, ids)
        logger.info("Panel of taxonomy %s set to %d advocates", taxonomy_id, len(ids))
        return self.get_panel(taxonomy_id)

    # --------------------------------------------------------------- helpers

    def _advocate(self, advocate_id: str) -> Advocate:
        advocate = self._advocates.get(advocate_id)
        if advocate is None:
            raise AdvocateNotFoundError(advocate_id)
        return advocate

    def _taxonomy(self, taxonomy_id: str) -> None:
        # get_taxonomy answers None for any node that isn't a taxonomy
        if self._ontology.get_taxonomy(taxonomy_id) is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)
