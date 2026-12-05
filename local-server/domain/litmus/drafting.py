"""
Naming and passages for a drafted litmus test, shared by what drafts them: a
reviewer's why (domain.versioning.review_why, #1995) and the litmus drafting
pipeline (domain.pipelines.litmus_drafting, #1996).
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, Collection

from domain.litmus.entities import MAX_SNIPPET_CHARS
from domain.ontology.value_objects import validate_identifier

if TYPE_CHECKING:
    from domain.ontology.entities import Class

# The longest identifier a test may have (domain.ontology.value_objects)
MAX_IDENTIFIER = 64


def class_slug(cls: Class) -> str:
    """
    A class's title as an identifier ("Application Service" is
    "application_service"; an identifier often carries its layer too), short
    enough to pair with another.
    """
    text = cls.title or cls.identifier or ""
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    if not slug or not slug[0].isalpha():
        slug = f"c_{slug}"
    return slug[:28].rstrip("_")


def pair_identifier(yes: Class, no: Class) -> str:
    """The identifier of a test whose yes means `yes` rather than `no`."""
    return f"{class_slug(yes)}_not_{class_slug(no)}"


def with_article(title: str) -> str:
    """The title with its indefinite article."""
    return f"{'an' if title[:1].lower() in 'aeiou' else 'a'} {title}"


def free_identifier(base: str, taken: Collection[str]) -> str:
    """base, or base_2, base_3... whichever is not taken."""
    n = 1
    candidate = base
    while candidate in taken:
        n += 1
        suffix = f"_{n}"
        candidate = base[: MAX_IDENTIFIER - len(suffix)] + suffix
    return validate_identifier(candidate)


def evidence_quotes(evidence: list[dict[str, Any]] | None) -> list[str]:
    """An operation's evidence quotes, each once, in order."""
    quotes = [
        item["quote"].strip()
        for item in evidence or []
        if isinstance(item, dict) and isinstance(item.get("quote"), str) and item["quote"].strip()
    ]
    return list(dict.fromkeys(quotes))


def passage(quotes: list[str]) -> str:
    """Quotes as one example snippet, cut to the longest a snippet may be."""
    text = "\n…\n".join(quotes)
    if len(text) > MAX_SNIPPET_CHARS:
        text = text[: MAX_SNIPPET_CHARS - 1] + "…"
    return text
