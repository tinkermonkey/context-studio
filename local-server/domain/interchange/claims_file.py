"""
Context Studio claims file (`context-studio-claims`, version 1): read one and
import it into a taxonomy's claims.

A claims file is JSONL: a header line naming the format and the taxonomy, then
one claim per line. It carries what the claims API (`POST /api/taxonomies/
{id}/claims`, the verdict PUT) carries, but names entities by identifier, so a
client that never sees the workspace's ids can write one. Reading and writing
files is left to the scripts; this module works on the parsed lines.

    {"format": "context-studio-claims", "version": 1,
     "taxonomy": "<taxonomy identifier>", "source": "<who wrote the file>"}
    {"key", "note_ref", "note_source", "text",
     "note_agent"? (the agent, required when note_source is "agent"),
     "note_text"?, "subject"?, "affected"?: [...], "category_hint"?,
     "proposed_change"?,
     "verdict"?: {"validity", "adjudicated_by", "category"?, "severity"?,
                  "fix_scope"?, "rationale"?}}

Names. `subject` and each `affected` entry name an entity of the taxonomy: a
taxonomy, scheme, class or relationship type by its identifier, or an
attribute as "<class identifier>.<attribute identifier>" (an id is accepted
too; see domain.versioning.claim_refs). A name that resolves to nothing in the
taxonomy is kept on the claim as an unresolved ref, never dropped; an
unresolved subject leaves the claim without one and leads its unresolved refs.

Importing. Claims are matched by `key` within the taxonomy, so importing a
file again replaces its claims rather than adding them, and a replaced claim
keeps its triage and verdict only if its text is unchanged; if it changed, a
claim that was triaged or judged is kept as superseded (ClaimService.submit).
A note's text is stored once, with the note, however many lines carry it. A line's `verdict` is about that line's text and is recorded on the
claim, except over a verdict someone else gave (a different `adjudicated_by`,
such as a person's "user").

Categories. `category_hint` and a verdict's `category` are free text in the
client's own vocabulary; a triage run uses the categories its configuration
lists.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Optional

from domain.ontology.entities import Taxonomy
from domain.ontology.ports import OntologyRepository
from domain.versioning.claim_refs import EntityRefResolver
from domain.versioning.claims import Claim, ClaimService, ClaimVerdict, NoteSource, Validity

CLAIMS_FORMAT = "context-studio-claims"
CLAIMS_VERSION = 1

_CLAIM_FIELDS = {
    "key",
    "note_ref",
    "note_source",
    "note_agent",
    "text",
    "note_text",
    "subject",
    "affected",
    "category_hint",
    "proposed_change",
    "verdict",
}
_VERDICT_FIELDS = {"validity", "adjudicated_by", "category", "severity", "fix_scope", "rationale"}


class ClaimsFileError(ValueError):
    """The claims file is malformed, or names a taxonomy the workspace lacks."""


@dataclass(frozen=True)
class ClaimsHeader:
    """A claims file's first line."""

    taxonomy: str
    source: str = ""


@dataclass(frozen=True)
class ClaimLine:
    """One claim as the file states it, its entities still by name."""

    key: str
    note_ref: str
    note_source: NoteSource
    text: str
    note_text: Optional[str] = None
    note_agent: Optional[str] = None
    subject: Optional[str] = None
    affected: tuple[str, ...] = ()
    category_hint: Optional[str] = None
    proposed_change: Optional[str] = None
    verdict: Optional[ClaimVerdict] = None


@dataclass(frozen=True)
class ClaimsFile:
    """A parsed claims file."""

    header: ClaimsHeader
    claims: tuple[ClaimLine, ...]


@dataclass
class ClaimsImport:
    """What an import stored."""

    claims: int = 0
    references: int = 0
    unresolved_references: int = 0
    # Distinct names that resolved to nothing, and subjects among them
    unresolved: list[str] = field(default_factory=list)
    unresolved_subjects: list[str] = field(default_factory=list)
    # Verdicts recorded or changed (one already recorded as the file states it isn't counted)
    verdicts: int = 0
    # Keys whose verdict was not recorded: the claim has someone else's
    verdicts_under_other_verdicts: list[str] = field(default_factory=list)


def read_claims_file(lines: Iterable[Mapping[str, Any]]) -> ClaimsFile:
    """
    Check a claims file's parsed lines, header first.

    Raises:
        ClaimsFileError: If the header or a claim line is malformed, or keys repeat
    """
    rows = list(lines)
    if not rows:
        raise ClaimsFileError("The claims file is empty: it needs a header line")
    header = _header(rows[0])
    claims = tuple(_claim_line(row, number) for number, row in enumerate(rows[1:], start=2))
    keys = [c.key for c in claims]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        raise ClaimsFileError(f"Claim keys repeat: {', '.join(repeated)}")
    return ClaimsFile(header=header, claims=claims)


def import_claims_file(
    claims: ClaimService, repo: OntologyRepository, claims_file: ClaimsFile
) -> ClaimsImport:
    """
    Store a claims file's claims on its taxonomy, and its verdicts.

    Raises:
        ClaimsFileError: If the workspace has no taxonomy with the header's identifier
    """
    taxonomy = repo.get_by_identifier(claims_file.header.taxonomy)
    if not isinstance(taxonomy, Taxonomy):
        raise ClaimsFileError(f"No taxonomy '{claims_file.header.taxonomy}' in the workspace")
    resolver = EntityRefResolver(repo, lambda ids: claims.in_taxonomy(taxonomy.id, ids))
    lines = claims_file.claims
    stored = claims.submit(taxonomy.id, [_claim(taxonomy.id, line, resolver) for line in lines])
    references = [(name, c) for line, c in zip(lines, stored) for name in line.affected]
    result = ClaimsImport(
        claims=len(stored),
        references=len(references),
        unresolved_references=sum(1 for name, c in references if name in c.unresolved_refs),
        unresolved=sorted({ref for c in stored for ref in c.unresolved_refs}),
        unresolved_subjects=sorted(
            {line.subject for line, c in zip(lines, stored) if line.subject and not c.subject_id}
        ),
    )
    for line, claim in zip(lines, stored):
        verdict = line.verdict
        if verdict is None:
            continue
        if claim.verdict is not None and claim.verdict.adjudicated_by != verdict.adjudicated_by:
            result.verdicts_under_other_verdicts.append(line.key)
            continue
        if claim.verdict is not None and _same_judgment(claim.verdict, verdict):
            continue  # already recorded; keep when it was given
        claims.set_verdict(claim.id, verdict)
        result.verdicts += 1
    return result


def _same_judgment(a: ClaimVerdict, b: ClaimVerdict) -> bool:
    return (a.validity, a.category, a.severity, a.fix_scope, a.rationale) == (
        b.validity,
        b.category,
        b.severity,
        b.fix_scope,
        b.rationale,
    )


def _claim(taxonomy_id: str, line: ClaimLine, resolver: EntityRefResolver) -> Claim:
    subject_id = resolver.resolve(line.subject) if line.subject else None
    affected, unresolved = [], []
    for name in line.affected:
        entity_id = resolver.resolve(name)
        if entity_id:
            affected.append(entity_id)
        else:
            unresolved.append(name)
    if line.subject and subject_id is None:
        unresolved.insert(0, line.subject)
    return Claim(
        taxonomy_id=taxonomy_id,
        key=line.key,
        text=line.text,
        note_ref=line.note_ref,
        note_source=line.note_source,
        note_text=line.note_text,
        note_agent=line.note_agent,
        subject_id=subject_id,
        category_hint=line.category_hint,
        affected_ids=affected,
        unresolved_refs=unresolved,
        proposed_change=line.proposed_change,
    )


def _header(row: Mapping[str, Any]) -> ClaimsHeader:
    if not isinstance(row, Mapping) or row.get("format") != CLAIMS_FORMAT:
        raise ClaimsFileError(f'Line 1 must be the header: {{"format": "{CLAIMS_FORMAT}", ...}}')
    if row.get("version") != CLAIMS_VERSION:
        raise ClaimsFileError(
            f"Claims file version {row.get('version')!r} is not supported"
            f" (this reads version {CLAIMS_VERSION})"
        )
    taxonomy = row.get("taxonomy")
    if not isinstance(taxonomy, str) or not taxonomy.strip():
        raise ClaimsFileError("The header's taxonomy (an identifier) is required")
    source = row.get("source")
    return ClaimsHeader(taxonomy=taxonomy.strip(), source=source if isinstance(source, str) else "")


def _claim_line(row: Mapping[str, Any], number: int) -> ClaimLine:
    if not isinstance(row, Mapping):
        raise ClaimsFileError(f"Line {number}: a claim is a JSON object")
    unknown = sorted(set(row) - _CLAIM_FIELDS)
    if unknown:
        raise ClaimsFileError(f"Line {number}: unknown fields {', '.join(unknown)}")
    required = {name: _text(row, name, number) for name in ("key", "note_ref", "note_source")}
    affected = row.get("affected")
    affected = [] if affected is None else affected
    if not isinstance(affected, list) or not all(isinstance(a, str) for a in affected):
        raise ClaimsFileError(f"Line {number}: affected is a list of names")
    try:
        line = ClaimLine(
            key=required["key"],
            note_ref=required["note_ref"],
            note_source=NoteSource(required["note_source"]),
            text=_text(row, "text", number),
            note_text=_optional_text(row, "note_text", number),
            note_agent=_optional_text(row, "note_agent", number),
            subject=_optional_text(row, "subject", number),
            affected=tuple(a.strip() for a in affected if a.strip()),
            category_hint=_optional_text(row, "category_hint", number),
            proposed_change=_optional_text(row, "proposed_change", number),
            verdict=_verdict(row.get("verdict"), number),
        )
    except ValueError as exc:
        if isinstance(exc, ClaimsFileError):
            raise
        raise ClaimsFileError(f"Line {number}: {exc}") from exc
    return line


def _verdict(value: Any, number: int) -> Optional[ClaimVerdict]:
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise ClaimsFileError(f"Line {number}: verdict is a JSON object")
    unknown = sorted(set(value) - _VERDICT_FIELDS)
    if unknown:
        raise ClaimsFileError(f"Line {number}: unknown verdict fields {', '.join(unknown)}")
    for score in ("severity", "fix_scope"):
        if value.get(score) is not None and (
            isinstance(value[score], bool) or not isinstance(value[score], int)
        ):
            raise ClaimsFileError(f"Line {number}: verdict {score} is a whole number 0 to 3")
    return ClaimVerdict(
        validity=Validity(_text(value, "validity", number)),
        adjudicated_by=_text(value, "adjudicated_by", number),
        rationale=_optional_text(value, "rationale", number) or "",
        category=_optional_text(value, "category", number),
        severity=value.get("severity"),
        fix_scope=value.get("fix_scope"),
    )


def _text(row: Mapping[str, Any], name: str, number: int) -> str:
    value = row.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ClaimsFileError(f"Line {number}: {name} is required text")
    return value.strip()


def _optional_text(row: Mapping[str, Any], name: str, number: int) -> Optional[str]:
    value = row.get(name)
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ClaimsFileError(f"Line {number}: {name} is text")
    return value
