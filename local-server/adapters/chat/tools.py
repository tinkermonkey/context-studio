"""
Read-only tools for the chat assistant.

Each tool implements the chat ChatTool port over the ontology service, the
graph service and the vector indexes. Every entity in a result carries `id`,
`kind` and `title`, with kinds that map 1:1 to the UI's entity pages
(taxonomy, scheme, class, individual; property for property definitions), and
the outcome lists those entities so answers can link to them.

A list result is compact JSON capped at MAX_RESULT_CHARS, which fits MAX_LIMIT
items of ordinary size: when unusually long items make it longer, its item list
is cut and the result says so. A taxonomy's vision has its own cap
(MAX_VISION_CHARS) because it is meant to be read whole.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Mapping, Optional, Sequence

from adapters.serialization.views import rest_fields
from domain.chat.value_objects import ENTITY_KINDS, EntityRef, ToolOutcome, ToolSpec
from domain.graph.exceptions import NodeNotFoundError
from domain.graph.services import GraphAnalysisService
from domain.ontology.entities import (
    PREDICATE_CHARACTERISTICS,
    AttributeDefinition,
    Class,
    ConceptScheme,
    Dataset,
    Individual,
    PropertyDefinition,
    Taxonomy,
)
from domain.ontology.exceptions import EntityNotFoundError
from domain.ontology.ports import (
    EmbeddingService,
    IndividualVectorIndex,
    SchemaKind,
    SchemaVectorIndex,
)
from domain.ontology.services import OntologyService
from domain.versioning.provenance import EntitySource
from utils.async_executor import run_sync_in_executor

# A list result is cut to this size: room for MAX_LIMIT items of ordinary size (a
# relationship type is about 350 characters), so a limit up to MAX_LIMIT is honoured
# and only unusually long items cut a page short (#1945).
MAX_RESULT_CHARS = 24000
# A taxonomy's vision is returned whole up to this size.
MAX_VISION_CHARS = 16000
# list_taxonomies shows this much of each summary; get_entity has the rest.
LISTING_SUMMARY_CHARS = 300
DEFAULT_LIMIT = 20
MAX_LIMIT = 50
# Minimum cosine similarity for a vector-search hit to be returned.
VECTOR_THRESHOLD = 0.35

Entity = Taxonomy | ConceptScheme | Class | Individual | PropertyDefinition


class ToolArgumentError(ValueError):
    """The model passed invalid tool arguments."""


# ============================================================================
# Entity resolution
# ============================================================================


def kind_of(entity: Entity) -> str:
    """The link kind for an ontology entity."""
    if isinstance(entity, Taxonomy):
        return "taxonomy"
    if isinstance(entity, ConceptScheme):
        return "scheme"
    if isinstance(entity, Class):
        return "class"
    if isinstance(entity, Individual):
        return "individual"
    return "property"


def ref_of(entity: Entity) -> EntityRef:
    """The link reference for an ontology entity."""
    return EntityRef(id=str(entity.id), kind=kind_of(entity), title=entity.title)


class EntityResolver:
    """Finds ontology entities by id without knowing their kind."""

    def __init__(self, ontology: OntologyService) -> None:
        self._ontology = ontology

    def get(self, entity_id: str) -> Entity:
        """
        Return the entity with this id, whatever its kind.

        Raises:
            EntityNotFoundError: If no taxonomy, scheme, class, individual or
                property definition has this id
        """
        getters: Sequence[Callable[[str], Entity]] = (
            self._ontology.get_class,
            self._ontology.get_individual,
            self._ontology.get_concept_scheme,
            self._ontology.get_taxonomy,
            self._ontology.get_property_definition,
        )
        for getter in getters:
            try:
                return getter(entity_id)
            except EntityNotFoundError:
                continue
        raise EntityNotFoundError("Entity", entity_id)

    def get_many(self, ids: Sequence[str]) -> dict[str, Entity]:
        """Return the entities with these ids; ids that don't resolve are omitted."""
        wanted = list(dict.fromkeys(str(i) for i in ids if i))
        if not wanted:
            return {}
        found: dict[str, Entity] = {}
        batches: Sequence[Callable[[], Sequence[Entity]]] = (
            lambda: self._ontology.list_classes(ids=wanted, limit=len(wanted)),
            lambda: self._ontology.list_individuals(ids=wanted, limit=None),
            lambda: self._ontology.list_property_definitions(ids=wanted, limit=None),
        )
        for batch in batches:
            for entity in batch():
                found[str(entity.id)] = entity
        for entity_id in wanted:
            if entity_id not in found:
                try:
                    found[entity_id] = self.get(entity_id)
                except EntityNotFoundError:
                    pass
        return found

    def parent_titles(self, entities: Sequence[Entity]) -> dict[str, str]:
        """Map entity id to its parent's title (scheme's taxonomy, class's scheme, ...)."""
        parent_ids: dict[str, str] = {}
        for entity in entities:
            parent_id = _parent_id(entity)
            if parent_id:
                parent_ids[str(entity.id)] = parent_id
        parents = self.get_many(list(parent_ids.values()))
        return {
            entity_id: parents[parent_id].title
            for entity_id, parent_id in parent_ids.items()
            if parent_id in parents
        }


def _parent_id(entity: Entity) -> Optional[str]:
    if isinstance(entity, ConceptScheme):
        return entity.taxonomy_id
    if isinstance(entity, Class):
        return entity.parent_class_id or entity.concept_scheme_id
    if isinstance(entity, Individual):
        return entity.class_ids[0] if entity.class_ids else None
    return None


# ============================================================================
# Tool base and helpers
# ============================================================================


class ToolBase:
    """
    Base for every chat and MCP tool: runs the synchronous `run` in the thread
    pool and reports invalid arguments as an error outcome.
    """

    name: str = ""
    description: str = ""
    input_schema: Mapping[str, Any] = {}

    @property
    def spec(self) -> ToolSpec:
        return ToolSpec(
            name=self.name, description=self.description, input_schema=self.input_schema
        )

    async def execute(self, args: Mapping[str, Any]) -> ToolOutcome:
        return await run_sync_in_executor(self._run_safely, dict(args))

    def _run_safely(self, args: dict[str, Any]) -> ToolOutcome:
        try:
            return self.run(args)
        except ToolArgumentError as e:
            return error_outcome(f"Invalid arguments: {e}", f"{self.name}: invalid arguments")

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        raise NotImplementedError


class _Tool(ToolBase):
    """Base for the read tools over the ontology: a missing entity is an error outcome."""

    def __init__(self, ontology: OntologyService, resolver: EntityResolver) -> None:
        self._ontology = ontology
        self._resolver = resolver

    def _run_safely(self, args: dict[str, Any]) -> ToolOutcome:
        try:
            return super()._run_safely(args)
        except (EntityNotFoundError, NodeNotFoundError):
            entity_id = next((v for k, v in args.items() if k.endswith("id")), "")
            return error_outcome(f"No entity found with id {entity_id!r}.", "Entity not found")


def error_outcome(message: str, summary: str) -> ToolOutcome:
    return ToolOutcome(content=json.dumps({"error": message}), summary=summary, is_error=True)


def required_str(args: Mapping[str, Any], name: str) -> str:
    value = args.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ToolArgumentError(f"'{name}' must be a non-empty string")
    return value.strip()


def optional_str(args: Mapping[str, Any], name: str) -> Optional[str]:
    value = args.get(name)
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise ToolArgumentError(f"'{name}' must be a string")
    return value.strip() or None


def int_arg(args: Mapping[str, Any], name: str, default: int, low: int, high: int) -> int:
    value = args.get(name, default)
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ToolArgumentError(f"'{name}' must be a number")
    return max(low, min(high, int(value)))


def _choice(args: Mapping[str, Any], name: str, choices: Sequence[str], default: str) -> str:
    value = args.get(name) or default
    if value not in choices:
        raise ToolArgumentError(f"'{name}' must be one of {', '.join(choices)}")
    return str(value)


_DATASET_SCHEMA = {
    "type": "string",
    "description": (
        "A dataset (identifier or id; see list_datasets). Needed only when the"
        " taxonomy has several datasets"
    ),
}


def _dataset_label(dataset: Dataset) -> str:
    return f"{dataset.identifier} ({dataset.title})"


def dataset_arg(
    ontology: OntologyService, args: Mapping[str, Any], taxonomy_id: Optional[str]
) -> Optional[str]:
    """
    The dataset a tool call is about: the `dataset` argument (identifier or id),
    else the taxonomy's only dataset; None when there is none (or no taxonomy).

    Raises:
        ToolArgumentError: When the argument names no dataset of the taxonomy, or
            none is given and the taxonomy has several; the message lists them
    """
    named = optional_str(args, "dataset")
    datasets = ontology.list_datasets(taxonomy_id)
    listed = ", ".join(_dataset_label(d) for d in datasets)
    if named is not None:
        matches = [d for d in datasets if named in (d.id, d.identifier)]
        if len(matches) != 1:
            raise ToolArgumentError(
                f"'dataset' {named!r} names no single dataset"
                + (f"; pass one of: {listed}" if datasets else "; there are no datasets")
            )
        return matches[0].id
    if len(datasets) > 1:
        raise ToolArgumentError(f"there are several datasets; pass 'dataset', one of: {listed}")
    return datasets[0].id if datasets else None


def _ref_dict(ref: EntityRef) -> dict[str, str]:
    return {"id": ref.id, "kind": ref.kind, "title": ref.title}


def _outcome(
    payload: dict[str, Any],
    list_key: Optional[str],
    summary: str,
    entities: Sequence[EntityRef],
) -> ToolOutcome:
    """Serialize a result, cutting its item list until it fits MAX_RESULT_CHARS."""
    content = dumps(payload)
    if list_key is not None and len(content) > MAX_RESULT_CHARS:
        items = list(payload[list_key])
        while items and len(content) > MAX_RESULT_CHARS:
            items = items[: max(len(items) * 3 // 4, len(items) - 1)]
            payload = {
                **payload,
                list_key: items,
                "truncated": f"showing {len(items)} items; ask for fewer or page with offset",
            }
            content = dumps(payload)
    shown = set(_ids_in(payload))
    return ToolOutcome(
        content=content,
        summary=summary,
        entities=tuple(dict.fromkeys(e for e in entities if e.id in shown)),
    )


def dumps(payload: Any) -> str:
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False, default=str)


def _ids_in(value: Any):
    """Yield every entity id in a result (any dict with id, kind and title)."""
    if isinstance(value, dict):
        if {"id", "kind", "title"} <= value.keys():
            yield str(value["id"])
        for item in value.values():
            yield from _ids_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from _ids_in(item)


_LIMIT_SCHEMA = {
    "type": "integer",
    "minimum": 1,
    "maximum": MAX_LIMIT,
    "description": f"Maximum results (default {DEFAULT_LIMIT}, max {MAX_LIMIT})",
}


# ============================================================================
# Tools
# ============================================================================


class ListTaxonomiesTool(_Tool):
    """Every taxonomy with its summary."""

    name = "list_taxonomies"
    description = (
        "List every taxonomy in the workspace: id, title, identifier, the start of its"
        " one-paragraph summary, whether a vision statement exists, and the number of"
        " concept schemes. Start here to see what the workspace holds; read a"
        " taxonomy's full summary and vision with get_entity."
    )
    input_schema = {"type": "object", "properties": {}}

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomies = self._ontology.list_taxonomies(limit=None, sort_by="title")
        items = [
            {
                **_ref_dict(ref_of(t)),
                "identifier": t.identifier,
                "summary": shortened(t.description, LISTING_SUMMARY_CHARS),
                "has_vision": bool(t.vision),
                "schemes": self._ontology.count_concept_schemes(taxonomy_id=t.id),
            }
            for t in taxonomies
        ]
        # Never cut the list: workspaces hold a handful of taxonomies, and a missing
        # one would be invisible. Shortened summaries keep the result small.
        return _outcome(
            {"taxonomies": items, "total": len(items)},
            None,
            f"{len(items)} taxonomies",
            [ref_of(t) for t in taxonomies],
        )


class ListDatasetsTool(_Tool):
    """Datasets: named bodies of data over a taxonomy's schema."""

    name = "list_datasets"
    description = (
        "List datasets: named bodies of data (individuals and their relationships) over"
        " a taxonomy's schema. Several datasets share one schema and nothing else. Each"
        " has an identifier, title, its taxonomy, and its individual and relationship"
        " counts. When a taxonomy has several, pass `dataset` to the tools that read or"
        " propose its data."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "Only this taxonomy's datasets"}
        },
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        datasets = self._ontology.list_datasets(optional_str(args, "taxonomy_id"))
        items = [
            {
                "id": d.id,
                "identifier": d.identifier,
                "title": d.title,
                "taxonomy_id": d.taxonomy_id,
                "yields_to_schema": d.yields_to_schema,
                "individuals": self._ontology.count_individuals(dataset_id=d.id),
                "relationships": self._ontology.count_relationships(dataset_id=d.id),
            }
            for d in datasets
        ]
        return _outcome(
            {"datasets": items, "total": len(items)}, None, f"{len(items)} datasets", []
        )


class SearchEntitiesTool(_Tool):
    """Find entities by title text and by meaning."""

    name = "search_entities"
    description = (
        "Search the workspace for taxonomies, concept schemes, classes, individuals and"
        " relationship types (property) by name or meaning. Returns id, kind, title,"
        " a similarity score and the parent's title. Start here to find the id of"
        " anything the user names."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Name or description to look for"},
            "kinds": {
                "type": "array",
                "items": {"type": "string", "enum": list(ENTITY_KINDS)},
                "description": "Only return these kinds (default: all)",
            },
            "limit": _LIMIT_SCHEMA,
            "dataset_id": {
                "type": "string",
                "description": "Only individuals of this dataset (id; see list_datasets)",
            },
        },
        "required": ["query"],
    }

    def __init__(
        self,
        ontology: OntologyService,
        resolver: EntityResolver,
        embedding: Optional[EmbeddingService] = None,
        schema_index: Optional[SchemaVectorIndex] = None,
        individual_index: Optional[IndividualVectorIndex] = None,
    ) -> None:
        super().__init__(ontology, resolver)
        self._embedding = embedding
        self._schema_index = schema_index
        self._individual_index = individual_index

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        query = required_str(args, "query")
        limit = int_arg(args, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        kinds = args.get("kinds") or list(ENTITY_KINDS)
        if not isinstance(kinds, list) or any(k not in ENTITY_KINDS for k in kinds):
            raise ToolArgumentError(f"'kinds' must be a list of {', '.join(ENTITY_KINDS)}")

        dataset_id = optional_str(args, "dataset_id")
        scores: dict[str, float] = {}
        entities: dict[str, Entity] = {}
        for entity in self._text_matches(query, kinds, limit, dataset_id):
            entities[str(entity.id)] = entity
            exact = entity.title.strip().lower() == query.lower()
            scores[str(entity.id)] = 1.0 if exact else 0.9
        vector_scores = self._vector_matches(query, kinds, limit, dataset_id)
        missing = [i for i in vector_scores if i not in entities]
        entities.update(self._resolver.get_many(missing))
        for entity_id, score in vector_scores.items():
            if entity_id in entities and entity_id not in scores:
                scores[entity_id] = score

        ranked = sorted(
            (entities[i] for i in scores if kind_of(entities[i]) in kinds),
            key=lambda e: (-scores[str(e.id)], len(e.title), e.title),
        )[:limit]
        parents = self._resolver.parent_titles(ranked)
        results = []
        for entity in ranked:
            item: dict[str, Any] = {
                **_ref_dict(ref_of(entity)),
                "score": round(scores[str(entity.id)], 3),
            }
            if str(entity.id) in parents:
                item["parent_title"] = parents[str(entity.id)]
            results.append(item)
        return _outcome(
            {"query": query, "results": results},
            "results",
            f"Found {len(results)} for “{query}”",
            [ref_of(e) for e in ranked],
        )

    def _text_matches(
        self, query: str, kinds: Sequence[str], limit: int, dataset_id: Optional[str] = None
    ) -> list[Entity]:
        listers: dict[str, Callable[[], Sequence[Entity]]] = {
            "taxonomy": lambda: self._ontology.list_taxonomies(query=query, limit=limit),
            "scheme": lambda: self._ontology.list_concept_schemes(query=query, limit=limit),
            "class": lambda: self._ontology.list_classes(query=query, limit=limit),
            "individual": lambda: self._ontology.list_individuals(
                query=query, limit=limit, dataset_id=dataset_id
            ),
            "property": lambda: self._ontology.list_property_definitions(query=query, limit=limit),
        }
        matches: list[Entity] = []
        for kind in kinds:
            matches.extend(listers[kind]())
        return matches

    def _vector_matches(
        self, query: str, kinds: Sequence[str], limit: int, dataset_id: Optional[str] = None
    ) -> dict[str, float]:
        if self._embedding is None:
            return {}
        embedding = self._embedding.embed(query)
        scores: dict[str, float] = {}
        schema_kinds: list[SchemaKind] = []
        if "class" in kinds:
            schema_kinds.append("class")
        if "property" in kinds:
            schema_kinds.append("property_definition")
        if self._schema_index is not None and schema_kinds:
            for match in self._schema_index.search(
                embedding, kinds=schema_kinds, top_k=limit, threshold=VECTOR_THRESHOLD
            ):
                scores[match.entity_id] = max(scores.get(match.entity_id, 0.0), match.score)
        if self._individual_index is not None and "individual" in kinds:
            for individual_match in self._individual_index.search(
                embedding,
                class_ids=[],
                top_k=limit,
                threshold=VECTOR_THRESHOLD,
                dataset_id=dataset_id,
            ):
                scores[individual_match.individual_id] = individual_match.score
        return scores


# get_entity shows at most this many items of an entity's lists; <key>_total counts them.
MAX_ENTITY_LIST_ITEMS = 20
# get_entity lists at most this many of a class's attribute definitions.
MAX_CLASS_ATTRIBUTES = 100
_CAPPED_ENTITY_LISTS = ("external_references", "lexical_senses", "data_properties")


def _entity_fields(entity: Any) -> dict[str, Any]:
    """The REST fields, each long list cut to MAX_ENTITY_LIST_ITEMS with its total."""
    fields = rest_fields(entity)
    for key in _CAPPED_ENTITY_LISTS:
        items = fields.get(key)
        if isinstance(items, list) and len(items) > MAX_ENTITY_LIST_ITEMS:
            fields[key] = items[:MAX_ENTITY_LIST_ITEMS]
            fields[f"{key}_total"] = len(items)
    return fields


def _source_summary(source: EntitySource) -> dict[str, Any]:
    """A source passage as get_entity lists it on an individual or relationship."""
    return {
        "source_id": source.source_id,
        "page": source.page,
        "start": source.start,
        "end": source.end,
        "quote": source.quote,
        "proposal_id": source.proposal_id,
        "op_seq": source.op_seq,
    }


def _attribute_summary(attribute: AttributeDefinition) -> dict[str, Any]:
    """An attribute definition as get_entity lists it on its class."""
    return {
        "id": attribute.id,
        "identifier": attribute.identifier,
        "title": attribute.title,
        "datatype": attribute.datatype.value,
        "is_required": attribute.is_required,
        "allowed_values": attribute.allowed_values,
        "default_value": attribute.default_value,
        "description": attribute.description,
    }


class GetEntityTool(_Tool):
    """Details of one entity."""

    name = "get_entity"
    description = (
        "Get one entity by id, with every field the REST API returns (identifier,"
        " description, external_references, lexical_senses, data_properties with their"
        " datatype, created_at, last_modified, version, status, ...), its parents"
        " (taxonomy, scheme, parent class), the classes of an individual, and counts of"
        " children and relationships. A class lists its attribute_definitions (id,"
        " identifier, title, datatype, is_required, allowed_values, default_value,"
        " description); propose an attribute update or delete by that id. For a taxonomy,"
        " description is its one-paragraph summary and vision is its full vision"
        " statement: what it is for, what its classes and relationships model, and how"
        " changes are judged. A relationship"
        " (kind relationship) has its source, target and type; an attribute definition"
        " (kind attribute) has its class, datatype and constraints. An individual,"
        " relationship or class lists its sources: the source passages it was extracted from"
        " ({source_id, page, start, end, quote, proposal_id, op_seq}), written when a"
        " proposal applied. Lists longer than"
        f" {MAX_ENTITY_LIST_ITEMS} are cut, with <name>_total giving the full count."
        " To get only a class's attribute definitions and their ids (to propose an"
        " attribute update or delete by id), pass"
        " attributes_only: true: just the class's id, title, attribute_definitions"
        " and counts.attributes."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "id": {
                "type": "string",
                "description": "Entity, relationship or attribute definition id",
            },
            "attributes_only": {
                "type": "boolean",
                "description": (
                    "A class only: return just its id, title, attribute_definitions"
                    " and counts.attributes, not the whole class"
                ),
            },
        },
        "required": ["id"],
    }

    def __init__(
        self,
        ontology: OntologyService,
        resolver: EntityResolver,
        sources_of: Optional[Callable[[str], list[EntitySource]]] = None,
    ) -> None:
        super().__init__(ontology, resolver)
        self._sources_of = sources_of

    def _add_sources(self, result: dict[str, Any], entity_id: str) -> None:
        """An individual's, relationship's or class's source passages, capped like other lists."""
        if self._sources_of is None:
            return
        sources = [_source_summary(s) for s in self._sources_of(entity_id)]
        result["sources"] = sources[:MAX_ENTITY_LIST_ITEMS]
        if len(sources) > MAX_ENTITY_LIST_ITEMS:
            result["sources_total"] = len(sources)

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        entity_id = required_str(args, "id")
        attributes_only = args.get("attributes_only") or False
        if not isinstance(attributes_only, bool):
            raise ToolArgumentError("'attributes_only' must be true or false")
        try:
            entity = self._resolver.get(entity_id)
        except EntityNotFoundError:
            outcome = self._schema_item(entity_id)  # raises when nothing has the id
            if attributes_only:
                raise ToolArgumentError(
                    f"attributes_only reads a class; {entity_id!r} is a relationship"
                    " or an attribute definition"
                ) from None
            return outcome
        ref = ref_of(entity)
        if attributes_only:
            return self._attributes_of(entity, ref)
        result: dict[str, Any] = {**_ref_dict(ref), **_entity_fields(entity)}
        related: list[EntityRef] = [ref]
        counts: dict[str, int] = {}
        link = self._linker(result, related)

        if isinstance(entity, Taxonomy):
            result["vision"] = _capped_vision(entity.vision)
            counts["schemes"] = self._ontology.count_concept_schemes(taxonomy_id=entity.id)
        elif isinstance(entity, ConceptScheme):
            link("parents", [entity.taxonomy_id])
            counts["classes"] = self._ontology.count_classes(concept_scheme_id=entity.id)
        elif isinstance(entity, Class):
            link("parents", [entity.parent_class_id, entity.concept_scheme_id, entity.taxonomy_id])
            counts["subclasses"] = self._ontology.count_classes(parent_class_id=entity.id)
            counts["individuals"] = self._ontology.count_individuals(class_id=entity.id)
            datasets = self._ontology.list_datasets(entity.taxonomy_id)
            if len(datasets) > 1:
                result["individuals_by_dataset"] = {
                    d.identifier: self._ontology.count_individuals(
                        class_id=entity.id, dataset_id=d.id
                    )
                    for d in datasets
                }
            counts["attributes"] = self._ontology.count_attribute_definitions(class_id=entity.id)
            result["attribute_definitions"] = self._attribute_summaries(entity.id)
            self._add_sources(result, entity.id)
        elif isinstance(entity, Individual):
            link("classes", list(entity.class_ids))
            if entity.dataset_id:
                dataset = self._ontology.get_dataset(entity.dataset_id)
                result["dataset"] = {"id": dataset.id, "identifier": dataset.identifier}
            self._add_sources(result, entity.id)
        elif isinstance(entity, PropertyDefinition):
            link("domain", [entity.domain_class_id])
            link("range", [entity.range_class_id])
            counts["relationships"] = self._ontology.count_relationships(property_id=entity.id)
            # A DR relationship type's spec attributes ride on its DR reference's metadata;
            # a proposer resends the whole list to change them. (Not in the REST response.)
            references = [r.to_dict() for r in entity.external_references]
            result["external_references"] = references[:MAX_ENTITY_LIST_ITEMS]
            if len(references) > MAX_ENTITY_LIST_ITEMS:
                result["external_references_total"] = len(references)
        if not isinstance(entity, (Taxonomy, ConceptScheme, PropertyDefinition)):
            counts["relationships_out"] = self._ontology.count_relationships(source_id=entity.id)
            counts["relationships_in"] = self._ontology.count_relationships(target_id=entity.id)
        result["counts"] = counts
        return _outcome(result, None, f"{ref.title} ({ref.kind})", related)

    def _attribute_summaries(self, class_id: str) -> list[dict[str, Any]]:
        return [
            _attribute_summary(attribute)
            for attribute in self._ontology.list_attribute_definitions(
                class_id=class_id, limit=MAX_CLASS_ATTRIBUTES
            )
        ]

    def _attributes_of(self, entity: Entity, ref: EntityRef) -> ToolOutcome:
        """A class's attribute definitions alone, for an agent that needs their ids."""
        if not isinstance(entity, Class):
            raise ToolArgumentError(f"attributes_only reads a class; {ref.id!r} is a {ref.kind}")
        result: dict[str, Any] = {
            **_ref_dict(ref),
            "attribute_definitions": self._attribute_summaries(entity.id),
            "counts": {
                "attributes": self._ontology.count_attribute_definitions(class_id=entity.id)
            },
        }
        return _outcome(result, None, f"{ref.title} (class attributes)", [ref])

    def _schema_item(self, item_id: str) -> ToolOutcome:
        """
        A relationship or attribute definition, which have no page of their own:
        the ends and type, or the class, are linked instead.

        Raises:
            EntityNotFoundError: If it is neither
        """
        related: list[EntityRef] = []
        try:
            relationship = self._ontology.get_relationship(item_id)
        except EntityNotFoundError:
            attribute = self._ontology.get_attribute_definition(item_id)
            result: dict[str, Any] = {"id": attribute.id, "kind": "attribute"}
            result.update(_entity_fields(attribute))
            self._linker(result, related)("class", [attribute.class_id])
            return _outcome(result, None, f"{attribute.title} (attribute)", related)
        result = {"id": relationship.id, "kind": "relationship"}
        result.update(_entity_fields(relationship))
        link = self._linker(result, related)
        link("source", [relationship.source_id])
        link("type", [relationship.property_definition_id])
        link("target", [relationship.target_id])
        self._add_sources(result, relationship.id)
        titles = [result[k][0]["title"] if result[k] else "?" for k in ("source", "type", "target")]
        return _outcome(result, None, "{} {} {} (relationship)".format(*titles), related)

    def _linker(
        self, result: dict[str, Any], related: list[EntityRef]
    ) -> Callable[[str, Sequence[Optional[str]]], None]:
        """Sets result[field] to the linkable entities with the given ids, in order."""

        def link(field: str, ids: Sequence[Optional[str]]) -> None:
            found = self._resolver.get_many([i for i in ids if i])
            refs = [ref_of(found[i]) for i in ids if i and i in found]
            related.extend(refs)
            result[field] = [_ref_dict(r) for r in refs]

        return link


def shortened(text: Optional[str], limit: int) -> Optional[str]:
    """The text cut to `limit` characters at a word boundary, marked with an ellipsis."""
    if text is None or len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def _capped_vision(vision: Optional[str]) -> Optional[str]:
    """The vision text, cut at MAX_VISION_CHARS with a note saying so."""
    if vision is None or len(vision) <= MAX_VISION_CHARS:
        return vision
    return (
        vision[:MAX_VISION_CHARS]
        + f"\n\n[vision truncated at {MAX_VISION_CHARS} of {len(vision)} characters]"
    )


class ListChildrenTool(_Tool):
    """Children of a taxonomy, scheme or class."""

    name = "list_children"
    description = (
        "List what is under an entity: the schemes of a taxonomy, the classes of a"
        " scheme, or the subclasses and then the individuals of a class (of one"
        " dataset: pass `dataset` when the taxonomy has several). Pages with limit and"
        " offset; returns the total."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "Taxonomy, scheme or class id"},
            "dataset": _DATASET_SCHEMA,
            "limit": _LIMIT_SCHEMA,
            "offset": {"type": "integer", "minimum": 0, "description": "Items to skip"},
        },
        "required": ["id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        entity = self._resolver.get(required_str(args, "id"))
        limit = int_arg(args, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        offset = int_arg(args, "offset", 0, 0, 1_000_000)

        children: list[Entity]
        if isinstance(entity, Taxonomy):
            total = self._ontology.count_concept_schemes(taxonomy_id=entity.id)
            children = list(
                self._ontology.list_concept_schemes(
                    taxonomy_id=entity.id, limit=limit, offset=offset, sort_by="title"
                )
            )
        elif isinstance(entity, ConceptScheme):
            total = self._ontology.count_classes(concept_scheme_id=entity.id)
            children = list(
                self._ontology.list_classes(
                    concept_scheme_id=entity.id, limit=limit, offset=offset, sort_by="title"
                )
            )
        elif isinstance(entity, Class):
            # A class's individuals are one dataset's (datasets share classes).
            dataset_id = dataset_arg(self._ontology, args, entity.taxonomy_id)
            subclass_total = self._ontology.count_classes(parent_class_id=entity.id)
            individual_total = self._ontology.count_individuals(
                class_id=entity.id, dataset_id=dataset_id
            )
            total = subclass_total + individual_total
            children = []
            if offset < subclass_total:
                children = list(
                    self._ontology.list_classes(
                        parent_class_id=entity.id, limit=limit, offset=offset, sort_by="title"
                    )
                )
            remaining = limit - len(children)
            if remaining > 0:
                children += self._ontology.list_individuals(
                    class_id=entity.id,
                    dataset_id=dataset_id,
                    limit=remaining,
                    offset=max(0, offset - subclass_total),
                    sort_by="title",
                )
        else:
            raise ToolArgumentError(f"a {kind_of(entity)} has no children; use list_relationships")

        items = [_ref_dict(ref_of(c)) for c in children]
        parent = ref_of(entity)
        return _outcome(
            {"parent": _ref_dict(parent), "items": items, "total": total, "offset": offset},
            "items",
            f"{len(items)} of {total} under {parent.title}",
            [parent, *(ref_of(c) for c in children)],
        )


class ListRelationshipsTool(_Tool):
    """Typed relationships of an entity."""

    name = "list_relationships"
    description = (
        "List the typed relationships of an entity: outgoing (entity is the source),"
        " incoming (entity is the target) or both, optionally of one relationship"
        " type (property id). Each has the relationship type and both ends."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "entity_id": {"type": "string", "description": "Entity id"},
            "direction": {"type": "string", "enum": ["out", "in", "both"]},
            "property_id": {"type": "string", "description": "Only this relationship type"},
            "limit": _LIMIT_SCHEMA,
        },
        "required": ["entity_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        entity = self._resolver.get(required_str(args, "entity_id"))
        direction = _choice(args, "direction", ("out", "in", "both"), "both")
        property_id = optional_str(args, "property_id")
        limit = int_arg(args, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)

        relationships = []
        total = 0
        if direction in ("out", "both"):
            relationships += self._ontology.list_relationships(
                source_id=entity.id, property_id=property_id, limit=limit
            )
            total += self._ontology.count_relationships(
                source_id=entity.id, property_id=property_id
            )
        if direction in ("in", "both"):
            relationships += self._ontology.list_relationships(
                target_id=entity.id, property_id=property_id, limit=limit
            )
            total += self._ontology.count_relationships(
                target_id=entity.id, property_id=property_id
            )
        relationships = relationships[:limit]

        ids = [r.source_id for r in relationships] + [r.target_id for r in relationships]
        ids += [r.property_definition_id for r in relationships]
        found = self._resolver.get_many(ids)
        refs: list[EntityRef] = [ref_of(entity)]
        items = []
        for rel in relationships:
            end_ids = (rel.property_definition_id, rel.source_id, rel.target_id)
            ends = [found.get(str(i)) for i in end_ids]
            if any(e is None for e in ends):
                continue
            prop, source, target = (ref_of(e) for e in ends)  # type: ignore[arg-type]
            refs += [prop, source, target]
            items.append(
                {
                    "id": str(rel.id),
                    "property": _ref_dict(prop),
                    "source": _ref_dict(source),
                    "target": _ref_dict(target),
                }
            )
        return _outcome(
            {"entity": _ref_dict(refs[0]), "relationships": items, "total": total},
            "relationships",
            f"{len(items)} of {total} relationships of {refs[0].title}",
            refs,
        )


class ListRelationshipTypesTool(_Tool):
    """Relationship types (property definitions)."""

    name = "list_relationship_types"
    description = (
        "List relationship types (property definitions) with their predicate and their"
        " domain and range classes, by title, optionally only those of one taxonomy (its domain or range"
        " is one of the taxonomy's classes, so a type linking two taxonomies is listed"
        " under both; the taxonomy's bundle carries only types wholly inside it) or"
        " whose title or identifier contains a text. Page with offset: total says how"
        " many match."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {
                "type": "string",
                "description": "Only types whose domain or range is a class of this taxonomy",
            },
            "query": {"type": "string", "description": "Text the title or identifier contains"},
            "limit": _LIMIT_SCHEMA,
            "offset": {"type": "integer", "minimum": 0, "description": "Types to skip"},
        },
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy_id = optional_str(args, "taxonomy_id")
        query = optional_str(args, "query")
        limit = int_arg(args, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        offset = int_arg(args, "offset", 0, 0, 1_000_000)
        if taxonomy_id is None:
            properties = self._ontology.list_property_definitions(
                query=query, limit=limit, offset=offset, sort_by="title"
            )
            total = self._ontology.count_property_definitions(query=query)
        else:
            matching = self._of_taxonomy(taxonomy_id, query)
            total = len(matching)
            properties = matching[offset : offset + limit]
        found = self._resolver.get_many(
            [p.domain_class_id for p in properties if p.domain_class_id]
            + [p.range_class_id for p in properties if p.range_class_id]
        )
        refs: list[EntityRef] = []
        items = []
        for prop in properties:
            ref = ref_of(prop)
            refs.append(ref)
            item: dict[str, Any] = {
                **_ref_dict(ref),
                "identifier": prop.identifier,
                "predicate": prop.canonical_predicate,
            }
            ends = (("domain", prop.domain_class_id), ("range", prop.range_class_id))
            for field, class_id in ends:
                if class_id and class_id in found:
                    end = ref_of(found[class_id])
                    refs.append(end)
                    item[field] = _ref_dict(end)
            items.append(item)
        label = f" matching “{query}”" if query else ""
        return _outcome(
            {"items": items, "total": total, "offset": offset},
            "items",
            f"{len(items)} of {total} relationship types{label}",
            refs,
        )

    def _of_taxonomy(self, taxonomy_id: str, query: Optional[str]) -> list[PropertyDefinition]:
        """The types whose domain or range is one of the taxonomy's classes, by title."""
        self._ontology.get_taxonomy(taxonomy_id)
        class_ids = {
            cls.id
            for scheme in self._ontology.list_concept_schemes(taxonomy_id=taxonomy_id, limit=None)
            for cls in self._ontology.list_classes(concept_scheme_id=scheme.id, limit=None)
        }
        return [
            p
            for p in self._ontology.list_property_definitions(
                query=query, limit=None, sort_by="title"
            )
            if p.domain_class_id in class_ids or p.range_class_id in class_ids
        ]


class ListPredicatesTool(_Tool):
    """A taxonomy's predicate catalog."""

    name = "list_predicates"
    description = (
        "List a taxonomy's predicates: the relation verbs (e.g. part_of, navigates-to)"
        " its relationship types use, each with its description, inverse, OWL"
        " characteristics (transitive, symmetric, reflexive, functional) and client"
        " metadata (DR's category and archimate_alignment, in its"
        " documentation_robotics reference). A relationship type's"
        " canonical_predicate in a proposal must be one of them. Pass query to list only"
        " the predicates whose identifier, title or description contains a text."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "taxonomy_id": {"type": "string", "description": "The taxonomy"},
            "query": {
                "type": "string",
                "description": "Text the identifier, title or description contains (any case)",
            },
        },
        "required": ["taxonomy_id"],
    }

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        taxonomy = self._ontology.get_taxonomy(required_str(args, "taxonomy_id"))
        query = optional_str(args, "query")
        predicates = self._ontology.list_predicates(taxonomy.id)
        if query:
            needle = query.casefold()
            predicates = [
                p
                for p in predicates
                if any(
                    needle in (text or "").casefold()
                    for text in (p.identifier, p.title, p.description)
                )
            ]
        items = [
            {
                "id": p.id,
                "identifier": p.identifier,
                "title": p.title,
                "description": p.description,
                "inverse": p.inverse,
                **{name: getattr(p, name) for name in PREDICATE_CHARACTERISTICS},
                "external_references": [r.to_dict() for r in p.external_references],
            }
            for p in predicates
        ]
        return _outcome(
            {"taxonomy_id": taxonomy.id, "items": items, "total": len(items)},
            "items",
            f"{len(items)} predicates of {taxonomy.title}"
            + (f" matching “{query}”" if query else ""),
            [],
        )


class GetNeighborsTool(_Tool):
    """Entities connected to an entity in the graph."""

    name = "get_neighbors"
    description = (
        "List entities connected to an entity in the knowledge graph, through any"
        " relationship or class membership, up to 2 hops away."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "id": {"type": "string", "description": "Entity id"},
            "direction": {"type": "string", "enum": ["out", "in", "both"]},
            "depth": {"type": "integer", "minimum": 1, "maximum": 2},
            "limit": _LIMIT_SCHEMA,
        },
        "required": ["id"],
    }

    def __init__(
        self, ontology: OntologyService, resolver: EntityResolver, graph: GraphAnalysisService
    ) -> None:
        super().__init__(ontology, resolver)
        self._graph = graph

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        entity = self._resolver.get(required_str(args, "id"))
        direction = _choice(args, "direction", ("out", "in", "both"), "both")
        depth = int_arg(args, "depth", 1, 1, 2)
        limit = int_arg(args, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        neighbor_ids = self._graph.get_neighbors(str(entity.id), direction=direction, depth=depth)
        found = self._resolver.get_many(sorted(neighbor_ids))
        neighbors = sorted(found.values(), key=lambda e: (kind_of(e), e.title))[:limit]
        center = ref_of(entity)
        return _outcome(
            {
                "entity": _ref_dict(center),
                "neighbors": [_ref_dict(ref_of(n)) for n in neighbors],
                "total": len(found),
            },
            "neighbors",
            f"{len(neighbors)} of {len(found)} neighbors of {center.title}",
            [center, *(ref_of(n) for n in neighbors)],
        )


class FindPathTool(_Tool):
    """Shortest path between two entities."""

    name = "find_path"
    description = (
        "Find the shortest path between two entities in the knowledge graph. Returns"
        " the entities along the path in order and the relationship types between them,"
        " or path null when they are not connected."
    )
    input_schema = {
        "type": "object",
        "properties": {
            "source_id": {"type": "string", "description": "Start entity id"},
            "target_id": {"type": "string", "description": "End entity id"},
        },
        "required": ["source_id", "target_id"],
    }

    def __init__(
        self, ontology: OntologyService, resolver: EntityResolver, graph: GraphAnalysisService
    ) -> None:
        super().__init__(ontology, resolver)
        self._graph = graph

    def run(self, args: dict[str, Any]) -> ToolOutcome:
        source = self._resolver.get(required_str(args, "source_id"))
        target = self._resolver.get(required_str(args, "target_id"))
        ends = [ref_of(source), ref_of(target)]
        path = self._graph.find_shortest_path(str(source.id), str(target.id))
        if path is None:
            return _outcome(
                {"source": _ref_dict(ends[0]), "target": _ref_dict(ends[1]), "path": None},
                None,
                f"No path from {ends[0].title} to {ends[1].title}",
                ends,
            )
        found = self._resolver.get_many(path.path)
        nodes = [ref_of(found[i]) for i in path.path if i in found]
        return _outcome(
            {
                "path": [_ref_dict(n) for n in nodes],
                "relationships": list(path.relationships),
                "length": path.length,
            },
            None,
            f"Path of {path.length} steps from {ends[0].title} to {ends[1].title}",
            nodes,
        )


def build_chat_tools(
    ontology: OntologyService,
    graph: GraphAnalysisService,
    embedding: Optional[EmbeddingService] = None,
    schema_index: Optional[SchemaVectorIndex] = None,
    individual_index: Optional[IndividualVectorIndex] = None,
    sources_of: Optional[Callable[[str], list[EntitySource]]] = None,
) -> list[ToolBase]:
    """
    The read-only tools, in the order offered to the model.

    The same list serves the in-app chat and the MCP server, so both can do the
    same things; the proposal tools (`adapters.chat.proposal_tools`) follow them.
    sources_of reads an entity's source passages for get_entity (see
    ProposalService.sources_of); without it get_entity lists none.
    """
    resolver = EntityResolver(ontology)
    return [
        ListTaxonomiesTool(ontology, resolver),
        ListDatasetsTool(ontology, resolver),
        SearchEntitiesTool(ontology, resolver, embedding, schema_index, individual_index),
        GetEntityTool(ontology, resolver, sources_of),
        ListChildrenTool(ontology, resolver),
        ListRelationshipsTool(ontology, resolver),
        ListRelationshipTypesTool(ontology, resolver),
        ListPredicatesTool(ontology, resolver),
        GetNeighborsTool(ontology, resolver, graph),
        FindPathTool(ontology, resolver, graph),
    ]
