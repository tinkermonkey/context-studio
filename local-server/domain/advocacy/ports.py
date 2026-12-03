"""Port interfaces of the advocacy context."""

from __future__ import annotations

from typing import Protocol

from domain.advocacy.entities import Advocate


class AdvocateRepository(Protocol):
    """Storage for advocates and the panel each taxonomy has."""

    def save(self, advocate: Advocate) -> Advocate:
        """
        Create or replace an advocate, as given (the domain sets its version and
        timestamps).

        Raises:
            DuplicateAdvocateError: if another advocate has its name
        """
        ...

    def get(self, advocate_id: str) -> Advocate | None:
        """The advocate, or None."""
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
