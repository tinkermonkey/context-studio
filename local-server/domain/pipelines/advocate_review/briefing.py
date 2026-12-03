"""
The briefing an advocate reads: what it is asked to give an opinion on.

Built without an LLM, from lookups only, and the same for every advocate of a
run: the taxonomy's summary (its vision too under the ``full`` context policy),
the proposal's title and rationale, and for each operation asked about its
change, scope, rationale, notes and evidence, the evidence pack the decision
turns on (domain/ontology/evidence.py) and the schema neighbourhood of its
target (domain/pipelines/refinement/neighborhood.py).

Entities are named by their Context Studio identifier where they have one, the
names an advocate is asked to cite (resolved by domain.versioning.claim_refs).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from domain.ontology.entities import Class, PropertyDefinition
from domain.ontology.evidence import ContextPolicy, EvidencePackBuilder
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.ports import OntologyRepository
from domain.pipelines.refinement.neighborhood import (
    ClassNeighborhood,
    PropertyNeighborhood,
    SchemaNeighborhoodTraversal,
)
from domain.versioning.proposals import ChangeProposal, OperationType, ProposedOperation

# The longest a field value, an evidence item or a description is shown
VALUE_CHARS = 400
# Evidence items shown per operation
MAX_EVIDENCE = 5
# Classes or relationship types listed per neighbourhood line
MAX_NEIGHBOURS = 12


@dataclass(frozen=True)
class Briefing:
    """
    What every advocate of a run is given.

    Attributes:
        proposal_id: The proposal
        taxonomy_id, taxonomy_title: Its taxonomy
        seqs: The operations asked about, by seq, in order
        text: The briefing as the advocate reads it
    """

    proposal_id: str
    taxonomy_id: str
    taxonomy_title: str
    seqs: tuple[int, ...]
    text: str


class BriefingBuilder:
    """Builds the briefing on a proposal's operations from the ontology."""

    def __init__(
        self,
        repo: OntologyRepository,
        predicate_catalog: Callable[[str], Any] | None = None,
    ) -> None:
        """
        Args:
            repo: The ontology the proposal changes
            predicate_catalog: Taxonomy id -> predicate catalog for evidence packs
                (DR's predicate meanings for the dr_spec taxonomy), or None
        """
        self._repo = repo
        self._predicate_catalog = predicate_catalog
        self._traversal = SchemaNeighborhoodTraversal(repo)
        self._all_properties: list[PropertyDefinition] | None = None

    def build(
        self,
        proposal: ChangeProposal,
        operations: Sequence[ProposedOperation],
        policy: ContextPolicy | str = ContextPolicy.SUMMARY,
    ) -> Briefing:
        """
        The briefing on `operations` (some of the proposal's), in their order.

        Raises:
            EntityNotFoundError: If the proposal's taxonomy is gone
        """
        policy = ContextPolicy(policy)
        taxonomy = self._repo.get_taxonomy(proposal.taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", proposal.taxonomy_id)
        self._all_properties = None
        catalog = self._predicate_catalog(taxonomy.id) if self._predicate_catalog else None
        # The taxonomy's summary and vision are said once, above; each pack keeps
        # its scheme and class intent only
        packs = EvidencePackBuilder(self._repo, catalog)
        pack_policy = ContextPolicy.NONE if policy is ContextPolicy.NONE else ContextPolicy.SUMMARY
        lines = [f"# Taxonomy: {taxonomy.title}"]
        if policy is not ContextPolicy.NONE:
            lines.append(_flat(taxonomy.description) or "(no summary)")
        if policy is ContextPolicy.FULL and taxonomy.vision and taxonomy.vision.strip():
            lines += ["", "## Its vision", taxonomy.vision.strip()]
        lines += ["", f"# Proposal: {proposal.title}"]
        source = proposal.source.value + (
            f" ({proposal.source_detail})" if proposal.source_detail else ""
        )
        lines.append(f"Proposed by: {source}")
        lines.append(f"Rationale: {_flat(proposal.rationale) or '(none given)'}")
        lines += ["", f"# Operations to give an opinion on ({len(operations)})"]
        for operation in operations:
            lines += ["", *self._operation(operation, packs, pack_policy)]
        return Briefing(
            proposal_id=proposal.id,
            taxonomy_id=taxonomy.id,
            taxonomy_title=taxonomy.title,
            seqs=tuple(o.seq for o in operations),
            text="\n".join(lines),
        )

    # ------------------------------------------------------------ operations

    def _operation(
        self, operation: ProposedOperation, packs: EvidencePackBuilder, policy: ContextPolicy
    ) -> list[str]:
        lines = [
            f"## Operation {operation.seq}: {operation.op.value} {operation.kind.value}"
            f" {self._target(operation)}",
            f"Scope: {operation.scope.value}",
        ]
        if operation.status.value != "pending":
            lines.append(f"Status: {operation.status.value}")
        lines += self._change(operation)
        lines.append(f"Rationale: {_flat(operation.rationale) or '(none given)'}")
        if operation.notes:
            lines.append(f"Notes: {_flat(operation.notes)}")
        if operation.evidence:
            lines.append("Evidence:")
            lines += [f"  - {_clip(_json(item))}" for item in operation.evidence[:MAX_EVIDENCE]]
            if len(operation.evidence) > MAX_EVIDENCE:
                lines.append(f"  (and {len(operation.evidence) - MAX_EVIDENCE} more)")
        pack = self._pack(operation, packs, policy)
        if pack:
            lines += ["Facts from the taxonomy:", pack]
        neighbourhood = self._neighbourhood(operation)
        if neighbourhood:
            lines += ["Neighbourhood:", *neighbourhood]
        return lines

    def _target(self, operation: ProposedOperation) -> str:
        """What the operation is about: the entity it changes, or what a create makes."""
        if operation.target_id:
            return self._name(operation.target_id)
        name = operation.fields.get("identifier") or operation.fields.get("title")
        new = f'"{name}"' if name else "(unnamed)"
        return f"{new} (new{', ref ' + operation.ref if operation.ref else ''})"

    def _change(self, operation: ProposedOperation) -> list[str]:
        if operation.op is OperationType.DELETE:
            lines = ["Change: deletes it"]
        elif operation.op is OperationType.CREATE:
            lines = ["Change: creates it with"]
            lines += [f"  {key}: {self._value(v)}" for key, v in operation.fields.items()]
        else:
            lines = ["Change (current -> proposed):"]
            lines += [
                f"  {key}: {self._value(operation.base.get(key))} -> {self._value(value)}"
                for key, value in operation.fields.items()
            ]
        if operation.type_change is not None:
            change = operation.type_change
            lines.append(
                f"Type change: {change.action.value} {_clip(_json(change.before))}"
                f" -> {_clip(_json(change.after))}"
            )
        return lines

    def _value(self, value: Any) -> str:
        """A field value, with any entity id in it named."""
        if isinstance(value, str) and (named := self._known(value)) is not None:
            return named
        if isinstance(value, list) and value and all(isinstance(v, str) for v in value):
            return "[" + ", ".join(self._known(v) or v for v in value) + "]"
        return _clip(_json(value))

    # --------------------------------------------------------------- evidence

    def _pack(
        self, operation: ProposedOperation, packs: EvidencePackBuilder, policy: ContextPolicy
    ) -> str | None:
        """The evidence pack about the class the operation is about, or the first it names."""
        classes: list[str] = []
        properties: list[str] = []
        attributes: list[tuple[str, str]] = []
        for entity_id in self._named_ids(operation):
            if self._repo.get_class(entity_id) is not None:
                classes.append(entity_id)
            elif (prop := self._repo.get_property_definition(entity_id)) is not None:
                properties.append(prop.id)
                classes += [c for c in (prop.domain_class_id, prop.range_class_id) if c]
            elif (attribute := self._repo.get_attribute_definition(entity_id)) is not None:
                if attribute.class_id:
                    attributes.append((attribute.class_id, attribute.identifier))
                    classes.append(attribute.class_id)
        if operation.kind.value == "attribute" and operation.op is OperationType.CREATE:
            owner, identifier = operation.fields.get("class_id"), operation.fields.get("identifier")
            if isinstance(owner, str) and isinstance(identifier, str):
                attributes.append((owner, identifier))
        classes = list(dict.fromkeys(classes))
        if not classes:
            return None
        try:
            return packs.build(
                classes[0],
                named_class_ids=classes[1:],
                relationship_type_ids=properties,
                attributes=attributes,
                policy=policy,
            ).text
        except EntityNotFoundError:
            return None

    def _named_ids(self, operation: ProposedOperation) -> list[str]:
        """The target, then every string (or list of strings) in its fields and base."""
        ids = [operation.target_id] if operation.target_id else []
        for values in (operation.fields, operation.base):
            for value in values.values():
                if isinstance(value, str):
                    ids.append(value)
                elif isinstance(value, list):
                    ids += [v for v in value if isinstance(v, str)]
        return list(dict.fromkeys(ids))

    def _neighbourhood(self, operation: ProposedOperation) -> list[str]:
        """The schema around the operation's target, when it is a class or relationship type."""
        target = operation.target_id
        if not target:
            target = next(
                (
                    operation.fields[key]
                    for key in ("parent_class_id", "class_id", "domain_class_id")
                    if isinstance(operation.fields.get(key), str)
                ),
                None,
            )
        if not target:
            return []
        try:
            neighbourhood = self._traversal.get_node_neighborhood(target)
        except ValueError:
            return []
        if isinstance(neighbourhood, PropertyNeighborhood):
            return self._property_lines(neighbourhood)
        return self._class_lines(neighbourhood)

    def _class_lines(self, neighbourhood: ClassNeighborhood) -> list[str]:
        cls = self._repo.get_class(neighbourhood.class_id)
        lines = [f"  class: {self._name(neighbourhood.class_id)}"]
        if neighbourhood.parent_class:
            lines.append(f"  parent: {_label(neighbourhood.parent_class)}")
        lines += _listed("subclasses", neighbourhood.child_classes or [])
        siblings = list(neighbourhood.sibling_classes or [])
        if cls is not None and not cls.parent_class_id:
            # A top-level class's siblings are the scheme's other top-level classes
            siblings = [
                c
                for c in self._repo.list_classes(
                    concept_scheme_id=cls.concept_scheme_id, limit=None
                )
                if c.id != cls.id and not c.parent_class_id
            ]
        lines += _listed("siblings", siblings)
        # The relationship types it is the domain or range of, declared in the schema
        joined = [
            p
            for p in self._properties()
            if neighbourhood.class_id in (p.domain_class_id, p.range_class_id)
        ]
        lines += [f"  relationship type: {self._edge(p)}" for p in joined[:MAX_NEIGHBOURS]]
        if len(joined) > MAX_NEIGHBOURS:
            lines.append(f"  (and {len(joined) - MAX_NEIGHBOURS} more relationship types)")
        return lines

    def _properties(self) -> list[PropertyDefinition]:
        """Every relationship type, read once per briefing."""
        if self._all_properties is None:
            self._all_properties = self._repo.list_property_definitions(limit=None)
        return self._all_properties

    def _property_lines(self, neighbourhood: PropertyNeighborhood) -> list[str]:
        prop = self._repo.get_property_definition(neighbourhood.property_id)
        lines = [f"  relationship type: {self._edge(prop)}"] if prop else []
        lines += [
            f"  from the same domain: {self._edge(p)}"
            for p in (neighbourhood.sibling_properties or [])[:MAX_NEIGHBOURS]
        ]
        return lines

    # ------------------------------------------------------------------ names

    def _known(self, entity_id: str) -> str | None:
        """How the briefing names an entity id: its identifier (or title); None if not one."""
        repo = self._repo
        if (cls := repo.get_class(entity_id)) is not None:
            return _label(cls)
        if (prop := repo.get_property_definition(entity_id)) is not None:
            return prop.identifier or prop.title
        if (attribute := repo.get_attribute_definition(entity_id)) is not None:
            owner = repo.get_class(attribute.class_id) if attribute.class_id else None
            return f"{_label(owner) if owner else '?'}.{attribute.identifier}"
        if (scheme := repo.get_concept_scheme(entity_id)) is not None:
            return scheme.identifier or scheme.title
        if (taxonomy := repo.get_taxonomy(entity_id)) is not None:
            return taxonomy.identifier or taxonomy.title
        return None

    def _name(self, entity_id: str) -> str:
        return self._known(entity_id) or entity_id

    def _edge(self, prop: PropertyDefinition) -> str:
        domain = self._name(prop.domain_class_id) if prop.domain_class_id else "(any)"
        range_ = self._name(prop.range_class_id) if prop.range_class_id else "(any)"
        predicate = prop.canonical_predicate or prop.title
        return f"{prop.identifier or prop.title}: {domain} --[{predicate}]--> {range_}"


def _label(cls: Class) -> str:
    return cls.identifier or cls.title


def _listed(name: str, classes: Sequence[Class]) -> list[str]:
    if not classes:
        return []
    shown = ", ".join(_label(c) for c in classes[:MAX_NEIGHBOURS])
    more = f" (and {len(classes) - MAX_NEIGHBOURS} more)" if len(classes) > MAX_NEIGHBOURS else ""
    return [f"  {name}: {shown}{more}"]


def _flat(text: str | None) -> str:
    return " ".join((text or "").split())


def _json(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, default=str, sort_keys=True)


def _clip(text: str) -> str:
    flat = _flat(text)
    return flat if len(flat) <= VALUE_CHARS else flat[: VALUE_CHARS - 1].rstrip() + "…"
