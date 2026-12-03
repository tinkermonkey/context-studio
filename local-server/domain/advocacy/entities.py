"""
Entities of the advocacy context: the Advocate.

An advocate's version and digest say which persona gave an opinion. Every edit
that changes its persona (name, constituent, perspective or configuration)
bumps the version, and the digest is always computed from those fields. Each
version is kept once (AdvocateVersion), so an opinion, which names its
advocate's version, can be traced to the persona it was given under.

The digest covers which configuration runs the advocate, not that
configuration's content: a run records its own origin (pipeline type,
implementation, configuration version and digest) for that.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone

# Hex characters of an advocate's digest, as many as a pipeline run's origin digest has
DIGEST_CHARS = 12


def _now() -> datetime:
    return datetime.now(timezone.utc)


def persona_digest(
    name: str, constituent: str, perspective: str, configuration_ref: str | None
) -> str:
    """The digest of a persona's content."""
    text = json.dumps(
        {
            "name": name,
            "constituent": constituent,
            "perspective": perspective,
            "configuration_ref": configuration_ref,
        },
        sort_keys=True,
    )
    return hashlib.sha256(text.encode()).hexdigest()[:DIGEST_CHARS]


@dataclass(frozen=True)
class AdvocateVersion:
    """
    One version of an advocate's persona, kept once when the version is made and
    never changed, so the persona an opinion was given under can always be shown.

    Attributes:
        advocate_id: The advocate
        version: Its version number (see Advocate.version)
        name, constituent, perspective, configuration_ref: The persona as it was
        created_at: When this version was made (the advocate's created_at for
            version 1, the edit's time after)
    """

    advocate_id: str
    version: int
    name: str
    constituent: str
    perspective: str
    configuration_ref: str | None
    created_at: datetime

    @property
    def digest(self) -> str:
        """The digest of this persona (see persona_digest)."""
        return persona_digest(self.name, self.constituent, self.perspective, self.configuration_ref)


@dataclass
class Advocate:
    """
    A reusable persona that speaks for one constituent of a taxonomy.

    Defined once in the workspace and seated on any number of taxonomies'
    panels. Its name is unique in the workspace, retired advocates included.

    Attributes:
        id: Unique id
        name: Display name (e.g. "Senior Ontologist")
        constituent: Who it speaks for (e.g. "a newcomer reading the taxonomy")
        perspective: Markdown: what it cares about, what it would object to,
            how it weighs a change
        configuration_ref: The advocate_review pipeline configuration that runs
            it; None for the type's default. Not checked here: it is resolved
            when the advocate runs
        version: 1 when created, bumped by every edit to its persona
        retired_at: When it was retired; None while it is in service
        created_at: When it was created
        updated_at: When it last changed
    """

    id: str
    name: str
    constituent: str
    perspective: str
    configuration_ref: str | None = None
    version: int = 1
    retired_at: datetime | None = None
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.name = _required(self.name, "name")
        self.constituent = _required(self.constituent, "constituent")
        self.perspective = _required(self.perspective, "perspective")
        self.configuration_ref = _optional(self.configuration_ref)
        if not isinstance(self.version, int) or isinstance(self.version, bool) or self.version < 1:
            raise ValueError("An advocate's version must be a positive integer")

    @property
    def digest(self) -> str:
        """The digest of its persona (see persona_digest)."""
        return persona_digest(self.name, self.constituent, self.perspective, self.configuration_ref)

    @property
    def retired(self) -> bool:
        return self.retired_at is not None

    def persona(self) -> AdvocateVersion:
        """
        Its current version, as its history keeps it. Read it when the version
        is made (on create or edit): a retire moves updated_at, not the version.
        """
        return AdvocateVersion(
            advocate_id=self.id,
            version=self.version,
            name=self.name,
            constituent=self.constituent,
            perspective=self.perspective,
            configuration_ref=self.configuration_ref,
            created_at=self.created_at if self.version == 1 else self.updated_at,
        )

    def edit(
        self,
        *,
        name: str | None = None,
        constituent: str | None = None,
        perspective: str | None = None,
        configuration_ref: str | None = None,
        clear_configuration_ref: bool = False,
    ) -> bool:
        """
        Change its persona. When anything changes, the version goes up by one and
        updated_at is set; an edit that changes nothing leaves both alone.

        Args:
            name, constituent, perspective, configuration_ref: New values; None
                keeps the current one
            clear_configuration_ref: Go back to the type's default configuration

        Returns:
            Whether anything changed

        Raises:
            ValueError: if a new value is empty, or a configuration is both
                given and cleared
        """
        if clear_configuration_ref and configuration_ref is not None:
            raise ValueError("Give a configuration or clear it, not both")
        new = {
            "name": self.name if name is None else _required(name, "name"),
            "constituent": (
                self.constituent if constituent is None else _required(constituent, "constituent")
            ),
            "perspective": (
                self.perspective if perspective is None else _required(perspective, "perspective")
            ),
            "configuration_ref": (
                None
                if clear_configuration_ref
                else (
                    self.configuration_ref
                    if configuration_ref is None
                    else _optional(configuration_ref)
                )
            ),
        }
        if all(getattr(self, key) == value for key, value in new.items()):
            return False
        for key, value in new.items():
            setattr(self, key, value)
        self.version += 1
        self.updated_at = _now()
        return True

    def retire(self) -> bool:
        """Retire it; False when it already was. Its version and persona stay."""
        if self.retired_at is not None:
            return False
        self.retired_at = _now()
        self.updated_at = self.retired_at
        return True


def _required(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"An advocate needs a {label}")
    return value.strip()


def _optional(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None
