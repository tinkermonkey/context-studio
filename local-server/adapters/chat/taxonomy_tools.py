"""
Read-only lookups over one taxonomy, for an advocate forming its opinions (#1782).

They are the chat assistant's search_entities, get_entity, list_relationships
and get_neighbors, scoped to the taxonomy a proposal changes: a call about an
entity outside it is refused, and what a result lists from outside it is left
out (the result says how many). An entity is in the taxonomy when it is the
taxonomy, one of its schemes or classes, an individual of one of its classes,
or a relationship type that joins one of its classes (or none: a shared
type); a relationship or an attribute definition belongs with what it joins.

The tools read the taxonomy as it is: a proposal under review is not applied,
so what it adds is not there yet.
"""

from __future__ import annotations

import json
import threading
from typing import Any, Callable, Mapping, Optional, Sequence

from domain.chat.ports import ChatTool
from domain.chat.value_objects import ToolOutcome, ToolSpec
from domain.graph.services import GraphAnalysisService
from domain.ontology.entities import (
    Class,
    ConceptScheme,
    Individual,
    PropertyDefinition,
    Taxonomy,
)
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.ports import (
    EmbeddingService,
    IndividualVectorIndex,
    SchemaVectorIndex,
)
from domain.ontology.services import OntologyService
from utils.async_executor import run_sync_in_executor

from .tools import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    EntityResolver,
    GetEntityTool,
    GetNeighborsTool,
    ListRelationshipsTool,
    SearchEntitiesTool,
    ToolBase,
    dumps,
    error_outcome,
)

# Lookup tools for one taxonomy, by taxonomy id
TaxonomyLookupTools = Callable[[str], Sequence[ChatTool]]

# The arguments that name an entity the call is about
_ID_ARGS = ("id", "entity_id", "source_id", "target_id")


class TaxonomyScope:
    """Which entities belong to one taxonomy; read once, when first asked."""

    def __init__(self, ontology: OntologyService, taxonomy_id: str) -> None:
        self._ontology = ontology
        self.taxonomy_id = taxonomy_id
        self._resolver = EntityResolver(ontology)
        self._scheme_ids: Optional[set[str]] = None
        self._class_ids: set[str] = set()
        self._identifiers: dict[str, str] = {}
        self._individuals: dict[str, bool] = {}
        self._lock = threading.Lock()

    def _load(self) -> None:
        # Advocates of one run share the scope and look things up on worker
        # threads: one reads it, and the others wait for the whole of it
        with self._lock:
            if self._scheme_ids is not None:
                return
            schemes = self._ontology.list_concept_schemes(taxonomy_id=self.taxonomy_id, limit=None)
            classes = [
                c
                for s in schemes
                for c in self._ontology.list_classes(concept_scheme_id=s.id, limit=None)
            ]
            self._class_ids = {str(c.id) for c in classes}
            properties = [
                p
                for p in self._ontology.list_property_definitions(limit=None)
                if self._joins_taxonomy(p)
            ]
            # Briefings name entities by identifier; a lookup may too
            named: list[ConceptScheme | Class | PropertyDefinition] = [
                *properties,
                *schemes,
                *classes,
            ]
            self._identifiers = {str(e.identifier): str(e.id) for e in named if e.identifier}
            self._scheme_ids = {str(s.id) for s in schemes}

    def _joins_taxonomy(self, definition: PropertyDefinition) -> bool:
        joined = [c for c in (definition.domain_class_id, definition.range_class_id) if c]
        return not joined or any(str(c) in self._class_ids for c in joined)

    def by_identifier(self, identifier: str) -> Optional[str]:
        """The id of the taxonomy's scheme, class or relationship type with this identifier."""
        self._load()
        return self._identifiers.get(identifier)

    def contains(self, entity: Any) -> bool:
        """Whether an entity of any kind belongs to the taxonomy."""
        self._load()
        if isinstance(entity, Taxonomy):
            return str(entity.id) == self.taxonomy_id
        if isinstance(entity, ConceptScheme):
            return str(entity.id) in (self._scheme_ids or set())
        if isinstance(entity, Class):
            return str(entity.id) in self._class_ids
        if isinstance(entity, Individual):
            return any(str(c) in self._class_ids for c in entity.class_ids)
        if isinstance(entity, PropertyDefinition):
            return self._joins_taxonomy(entity)
        return False

    def contains_id(self, entity_id: str) -> bool:
        """
        Whether the id names something of the taxonomy: an entity, a
        relationship (either end) or an attribute definition (its class or
        relationship type). False for an id that names nothing.
        """
        return bool(self.membership(entity_id))

    def membership(self, entity_id: str) -> Optional[bool]:
        """As contains_id, but None for an id that names nothing at all."""
        try:
            return self.contains(self._resolver.get(entity_id))
        except EntityNotFoundError:
            pass
        try:
            relationship = self._ontology.get_relationship(entity_id)
            return self.contains_id(str(relationship.source_id)) or self.contains_id(
                str(relationship.target_id)
            )
        except EntityNotFoundError:
            pass
        try:
            attribute = self._ontology.get_attribute_definition(entity_id)
        except EntityNotFoundError:
            return None
        owner = attribute.property_definition_id or attribute.class_id
        return bool(owner) and self.contains_id(str(owner))

    def contains_ref(self, entity_id: str, kind: str) -> bool:
        """Whether an entity a result lists (by id and kind) belongs to the taxonomy."""
        self._load()
        if kind == "taxonomy":
            return entity_id == self.taxonomy_id
        if kind == "scheme":
            return entity_id in (self._scheme_ids or set())
        if kind == "class":
            return entity_id in self._class_ids
        if kind == "individual":
            if entity_id not in self._individuals:
                self._individuals[entity_id] = self.contains_id(entity_id)
            return self._individuals[entity_id]
        return self.contains_id(entity_id)


class TaxonomyScopedTool(ToolBase):
    """
    One read tool limited to a taxonomy: a call about an entity outside it is
    refused, and entities from outside it are left out of what it lists.
    """

    def __init__(
        self, tool: ToolBase, scope: TaxonomyScope, inner_limit: Optional[int] = None
    ) -> None:
        """
        Args:
            tool: The workspace-wide tool
            scope: The taxonomy it is limited to
            inner_limit: The limit the tool is asked with, so enough is left
                after filtering; the caller's limit is applied after
        """
        self._tool = tool
        self._scope = scope
        self._inner_limit = inner_limit
        self.name = tool.name
        self.description = (
            f"{tool.description} Only the taxonomy under review: entities outside it are"
            " left out. Name an entity by its id, or a scheme, class or relationship type"
            " by its identifier."
        )
        self.input_schema = tool.input_schema

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.name, description=self.description, input_schema=self.input_schema
        )

    async def execute(self, args: Mapping[str, Any]) -> ToolOutcome:
        return await run_sync_in_executor(self._run_scoped, dict(args))

    def _run_scoped(self, args: dict[str, Any]) -> ToolOutcome:
        for key in _ID_ARGS:
            value = args.get(key)
            if not isinstance(value, str) or not value:
                continue
            member = self._scope.membership(value)
            if member:
                continue
            found = self._scope.by_identifier(value) if member is None else None
            if found:
                args[key] = found
                continue
            if member is None:
                return error_outcome(
                    f"Nothing in the taxonomy under review has the id or identifier {value!r}.",
                    "Not found",
                )
            return error_outcome(
                f"{value!r} is not an entity of the taxonomy under review.",
                "Outside the taxonomy",
            )
        limit = args.get("limit")
        wanted = limit if isinstance(limit, int) and not isinstance(limit, bool) else None
        if self._inner_limit is not None:
            args = {**args, "limit": self._inner_limit}
        outcome = self._tool._run_safely(args)
        if outcome.is_error:
            return outcome
        return self._filtered(outcome, wanted or DEFAULT_LIMIT)

    def _filtered(self, outcome: ToolOutcome, limit: int) -> ToolOutcome:
        """The outcome without list items that name an entity outside the taxonomy."""
        payload = json.loads(outcome.content)
        left_out = 0
        cut = False

        def keep(item: Any) -> bool:
            return all(self._scope.contains_ref(i, k) for i, k in _refs_in(item))

        for key, value in list(payload.items()):
            if isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
                kept = [v for v in value if keep(v)]
                left_out += len(value) - len(kept)
                if self._inner_limit is not None and len(kept) > limit:
                    kept = kept[:limit]
                    cut = True
                payload[key] = kept
        if not left_out and self._inner_limit is None:
            return outcome
        if left_out:
            payload["outside_taxonomy_left_out"] = left_out
        shown = {i for i, _ in _refs_in(payload)}
        summary = outcome.summary
        if left_out:
            summary = f"{summary} ({left_out} outside the taxonomy left out)"
        if cut:
            summary = f"{summary}, first {limit} shown"
        return ToolOutcome(
            content=dumps(payload),
            summary=summary,
            entities=tuple(e for e in outcome.entities if e.id in shown),
            is_error=False,
        )


def _refs_in(value: Any):
    """Every (id, kind) of an entity a result names (a dict with id, kind and title)."""
    if isinstance(value, dict):
        if {"id", "kind", "title"} <= value.keys():
            yield str(value["id"]), str(value["kind"])
        for item in value.values():
            yield from _refs_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from _refs_in(item)


def build_taxonomy_lookup_tools(
    ontology: OntologyService,
    graph: GraphAnalysisService,
    embedding: Optional[EmbeddingService] = None,
    schema_index: Optional[SchemaVectorIndex] = None,
    individual_index: Optional[IndividualVectorIndex] = None,
) -> TaxonomyLookupTools:
    """
    Taxonomy id -> the read-only lookups an advocate gets on that taxonomy:
    search_entities, get_entity, list_relationships and get_neighbors.
    """
    resolver = EntityResolver(ontology)
    search = SearchEntitiesTool(ontology, resolver, embedding, schema_index, individual_index)
    tools: list[ToolBase] = [
        GetEntityTool(ontology, resolver),
        ListRelationshipsTool(ontology, resolver),
        GetNeighborsTool(ontology, resolver, graph),
    ]

    def for_taxonomy(taxonomy_id: str) -> Sequence[ChatTool]:
        scope = TaxonomyScope(ontology, taxonomy_id)
        return [
            # Searched workspace-wide at the most it returns, then cut to the taxonomy
            TaxonomyScopedTool(search, scope, inner_limit=MAX_LIMIT),
            *(TaxonomyScopedTool(tool, scope) for tool in tools),
        ]

    return for_taxonomy
