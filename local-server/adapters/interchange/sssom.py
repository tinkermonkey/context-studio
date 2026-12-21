"""
SSSOM export of a mapping's term-level rules (#1757).

SSSOM (Simple Standard for Sharing Ontology Mappings) is a TSV file of
subject-predicate-object rows under a YAML metadata block. It holds term
correspondences only, so a mapping's other rules (guarded element rules,
containment, placements, folds, relationships, derived relations) are not in it; they travel
in the taxonomy's bundle (`domain.interchange.mapping_export`).

Rows, in the order the rules apply:

    element rule without a `when` guard   source class -> target class
    identity rule                         source predicate -> target class

The row's predicate is the rule's SKOS match (skos:exactMatch when it names
none), and its curation fills mapping_justification (semapv:ManualMappingCuration
when unset), confidence, author_id, reviewer_id, mapping_date and comment. SSSOM
wants author and reviewer ids to be URIs or CURIEs, so a curation's author or
reviewer that is not a URI (a name, say) goes in author_label or reviewer_label.
Terms are CURIEs behind their taxonomy's identifier (`software:service`,
`c4:person`).
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any

from domain.interchange.bundle import BundleError
from domain.interchange.mapping_export import MappingNames
from domain.mapping.entities import Mapping, MappingRule
from domain.mapping.ports import MappingRepository
from domain.mapping.value_objects import EntityKind, RuleKind, RuleReference, Side
from domain.ontology.ports import OntologyRepository

TERM_NAMESPACE = "http://context-studio.local/ontology/"
MAPPING_SET_NAMESPACE = "http://context-studio.local/mappings/"
SSSOM_UNSPECIFIED_LICENSE = "https://w3id.org/sssom/license/unspecified"
DEFAULT_PREDICATE = "skos:exactMatch"
DEFAULT_JUSTIFICATION = "semapv:ManualMappingCuration"
PREFIXES = {
    "semapv": "https://w3id.org/semapv/vocab/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
}
COLUMNS = (
    "subject_id",
    "subject_label",
    "predicate_id",
    "object_id",
    "object_label",
    "mapping_justification",
    "confidence",
    "author_id",
    "author_label",
    "reviewer_id",
    "reviewer_label",
    "mapping_date",
    "comment",
)


def is_term_rule(rule: MappingRule) -> bool:
    """Whether the rule is a plain correspondence between two terms."""
    if rule.kind is RuleKind.IDENTITY:
        return True
    return rule.kind is RuleKind.ELEMENT and "when" not in rule.params


class SssomExporter:
    """Exports a mapping's term-level rules as an SSSOM TSV document."""

    def __init__(self, ontology: OntologyRepository, mappings: MappingRepository) -> None:
        self._ontology = ontology
        self._mappings = mappings

    def list_mappings(self) -> list[Mapping]:
        """Every mapping, by identifier."""
        return self._mappings.list_mappings()

    def export(self, mapping_id: str) -> str:
        """
        The mapping's term-level rules as SSSOM TSV, metadata block first.

        Raises:
            BundleError: if there is no such mapping, or a rule names an entity
                that no longer exists
        """
        mapping = self._mappings.get_mapping(mapping_id)
        if mapping is None:
            raise BundleError(f"No mapping {mapping_id!r}")
        names = MappingNames(self._ontology, mapping)
        rows = [
            _row(names, rule)
            for rule in self._mappings.list_rules(mapping.id)
            if is_term_rule(rule)
        ]
        out = io.StringIO()
        out.write(_metadata(names, mapping))
        writer = csv.DictWriter(out, COLUMNS, delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        return out.getvalue()


def _term(names: MappingNames, side: Side, kind: EntityKind, entity_id: str, role: str) -> tuple:
    local, title = names.local(RuleReference(side, kind, entity_id, role))
    return f"{names.taxonomy_identifier(side)}:{local}", _cell(title)


def _row(names: MappingNames, rule: MappingRule) -> dict[str, Any]:
    params = rule.params
    if rule.kind is RuleKind.ELEMENT:
        subject_kind, subject_key, role = EntityKind.CLASS, "source_class", "source_class"
    else:
        subject_kind, subject_key, role = EntityKind.PREDICATE, "predicate", "predicate"
    subject, subject_label = _term(names, Side.SOURCE, subject_kind, params[subject_key], role)
    obj, object_label = _term(
        names, Side.TARGET, EntityKind.CLASS, params["target_class"], "target_class"
    )
    curation = rule.curation
    author_id, author_label = _person(curation.author_id if curation else None)
    reviewer_id, reviewer_label = _person(curation.reviewer_id if curation else None)
    return {
        "subject_id": subject,
        "subject_label": subject_label,
        "predicate_id": params.get("match") or DEFAULT_PREDICATE,
        "object_id": obj,
        "object_label": object_label,
        "mapping_justification": (curation and curation.justification) or DEFAULT_JUSTIFICATION,
        "confidence": (
            "" if curation is None or curation.confidence is None else curation.confidence
        ),
        "author_id": author_id,
        "author_label": author_label,
        "reviewer_id": reviewer_id,
        "reviewer_label": reviewer_label,
        "mapping_date": (
            curation.mapping_date.isoformat() if curation and curation.mapping_date else ""
        ),
        "comment": _cell((curation and curation.comment) or ""),
    }


def _person(value: str | None) -> tuple[str, str]:
    """An author or reviewer as (id, label): an id when it is a URI, else a label."""
    text = _cell(value or "")
    if text.startswith(("http://", "https://")):
        return text, ""
    return "", text


def _cell(text: str) -> str:
    """Text for one TSV cell: tabs and line breaks become spaces."""
    return " ".join(text.split())


def _metadata(names: MappingNames, mapping: Mapping) -> str:
    source = names.taxonomy_identifier(Side.SOURCE)
    target = names.taxonomy_identifier(Side.TARGET)
    curie_map = {
        **PREFIXES,
        source: f"{TERM_NAMESPACE}{source}/",
        target: f"{TERM_NAMESPACE}{target}/",
    }
    lines = ["curie_map:", *(f"  {prefix}: {json.dumps(uri)}" for prefix, uri in curie_map.items())]
    lines.append(
        f"mapping_set_id: {json.dumps(f'{MAPPING_SET_NAMESPACE}{source}/{mapping.identifier}')}"
    )
    lines.append(f"mapping_set_title: {json.dumps(mapping.title)}")
    if mapping.description:
        lines.append(f"mapping_set_description: {json.dumps(_cell(mapping.description))}")
    lines.append(f"license: {json.dumps(SSSOM_UNSPECIFIED_LICENSE)}")
    return "".join(f"#{line}\n" for line in lines)
