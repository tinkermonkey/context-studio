"""
Entities of the advocacy context: the Advocate.

An advocate's version and digest say which persona gave an opinion. Every edit
that changes its persona (name, constituent, perspective, stated bar or
configuration) bumps the version, and the digest is always computed from those fields. Each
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
    name: str,
    constituent: str,
    perspective: str,
    configuration_ref: str | None,
    stated_bar: str | None = None,
) -> str:
    """
    The digest of a persona's content. The stated bar is in it only when set,
    so a persona with no bar keeps the digest it had before advocates had bars
    and its opinions still match their version.
    """
    content = {
        "name": name,
        "constituent": constituent,
        "perspective": perspective,
        "configuration_ref": configuration_ref,
    }
    if stated_bar is not None:
        content["stated_bar"] = stated_bar
    text = json.dumps(content, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:DIGEST_CHARS]


@dataclass(frozen=True)
class AdvocateVersion:
    """
    One version of an advocate's persona, kept once when the version is made and
    never changed, so the persona an opinion was given under can always be shown.

    Attributes:
        advocate_id: The advocate
        version: Its version number (see Advocate.version)
        name, constituent, perspective, configuration_ref, stated_bar: The
            persona as it was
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
    stated_bar: str | None = None

    @property
    def digest(self) -> str:
        """The digest of this persona (see persona_digest)."""
        return persona_digest(
            self.name, self.constituent, self.perspective, self.configuration_ref, self.stated_bar
        )


@dataclass(frozen=True)
class HitRate:
    """
    How an advocate's judged claims came out: the claims its oppose and concern
    opinions became, that a person has judged (each counted once, by its current
    verdict, superseded claims left out).

    The hit rate is real_defect / judged: of the claims it raised that a person
    judged, the share that were real defects. It is None until a claim is judged.

    Attributes:
        real_defect, works_as_designed, judgment_call, out_of_scope: Judged
            claims by their verdict's validity
    """

    real_defect: int = 0
    works_as_designed: int = 0
    judgment_call: int = 0
    out_of_scope: int = 0

    @property
    def judged(self) -> int:
        """The judged claims behind the rate."""
        return self.real_defect + self.works_as_designed + self.judgment_call + self.out_of_scope

    @property
    def rate(self) -> float | None:
        """real_defect / judged, or None when nothing is judged."""
        return self.real_defect / self.judged if self.judged else None

    def __add__(self, other: HitRate) -> HitRate:
        return HitRate(
            self.real_defect + other.real_defect,
            self.works_as_designed + other.works_as_designed,
            self.judgment_call + other.judgment_call,
            self.out_of_scope + other.out_of_scope,
        )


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
        stated_bar: Markdown, in its own words: when it should oppose an
            operation and when a doubt is only a concern; None for no bar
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
    stated_bar: str | None = None
    version: int = 1
    retired_at: datetime | None = None
    created_at: datetime = field(default_factory=_now)
    updated_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        self.name = _required(self.name, "name")
        self.constituent = _required(self.constituent, "constituent")
        self.perspective = _required(self.perspective, "perspective")
        self.configuration_ref = _optional(self.configuration_ref)
        self.stated_bar = _optional(self.stated_bar)
        if not isinstance(self.version, int) or isinstance(self.version, bool) or self.version < 1:
            raise ValueError("An advocate's version must be a positive integer")

    @property
    def digest(self) -> str:
        """The digest of its persona (see persona_digest)."""
        return persona_digest(
            self.name, self.constituent, self.perspective, self.configuration_ref, self.stated_bar
        )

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
            stated_bar=self.stated_bar,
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
        stated_bar: str | None = None,
        clear_stated_bar: bool = False,
    ) -> bool:
        """
        Change its persona. When anything changes, the version goes up by one and
        updated_at is set; an edit that changes nothing leaves both alone.

        Args:
            name, constituent, perspective, configuration_ref: New values; None
                keeps the current one
            clear_configuration_ref: Go back to the type's default configuration
            stated_bar: A new stated bar; None keeps the current one, and an
                empty one clears it
            clear_stated_bar: Take its stated bar away

        Returns:
            Whether anything changed

        Raises:
            ValueError: if a new value is empty, or a configuration or stated
                bar is both given and cleared
        """
        if clear_configuration_ref and configuration_ref is not None:
            raise ValueError("Give a configuration or clear it, not both")
        if clear_stated_bar and stated_bar is not None:
            raise ValueError("Give a stated bar or clear it, not both")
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
            "stated_bar": (
                None
                if clear_stated_bar
                else self.stated_bar if stated_bar is None else _optional(stated_bar)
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
