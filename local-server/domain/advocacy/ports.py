"""Port interfaces of the advocacy context."""

from __future__ import annotations

from typing import Protocol

from domain.advocacy.entities import Advocate, AdvocateVersion, HitRate
from domain.advocacy.opinions import AdvocateOpinion


class AdvocateRepository(Protocol):
    """Storage for advocates and the panel each taxonomy has."""

    def save(self, advocate: Advocate) -> Advocate:
        """
        Create or replace an advocate, as given (the domain sets its version and
        timestamps), and keep its persona (advocate.persona()) as that version
        when the history doesn't have it yet. A kept version never changes.

        Raises:
            DuplicateAdvocateError: if another advocate has its name
        """
        ...

    def get(self, advocate_id: str) -> Advocate | None:
        """The advocate, or None."""
        ...

    def get_version(self, advocate_id: str, version: int) -> AdvocateVersion | None:
        """One version of an advocate's persona, or None."""
        ...

    def list_versions(self, advocate_id: str) -> list[AdvocateVersion]:
        """Every version of an advocate's persona, oldest first."""
        ...

    def list_advocates(self, include_retired: bool = False) -> list[Advocate]:
        """Advocates by name; retired ones only when asked."""
        ...

    def get_panel(self, taxonomy_id: str) -> list[Advocate]:
        """The advocates on a taxonomy's panel, by name; empty when it has none."""
        ...

    def set_panel(self, taxonomy_id: str, advocate_ids: list[str]) -> None:
        """Replace a taxonomy's panel with these advocates (each once)."""
        ...

    def remove_from_panels(self, advocate_id: str) -> None:
        """Take an advocate off every panel it sits on."""
        ...

    def hit_rates(self) -> dict[str, dict[int, HitRate]]:
        """
        Each advocate's judged claims by persona version (see HitRate): advocate
        id -> version -> counts. Advocates and versions with no judged claim are
        absent.
        """
        ...


class AdvocateOpinionRepository(Protocol):
    """Storage for advocates' opinions on proposals."""

    def save_opinion(self, opinion: AdvocateOpinion) -> AdvocateOpinion:
        """Store a new opinion, as given."""
        ...

    def list_opinions(
        self, proposal_id: str, operation_id: str | None = None
    ) -> list[AdvocateOpinion]:
        """A proposal's opinions, or one operation's, oldest first."""
        ...
