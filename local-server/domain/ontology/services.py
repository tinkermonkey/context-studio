"""
Business logic service for the Ontology Management bounded context.

OntologyService orchestrates all operations on ontology entities, enforcing
invariants and emitting domain events. It depends on three ports: repository
for persistence, embedding service for semantic embeddings, and event publisher
for event distribution.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from contextlib import nullcontext
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Literal
from uuid import uuid4

from domain.ports import EventPublisher, TransactionScope

from .attribute_values import move_attribute_values
from .datasets import resolve_dataset_id
from .entities import (
    PREDICATE_CHARACTERISTICS,
    AttributeDefinition,
    Class,
    ConceptScheme,
    Dataset,
    Individual,
    Predicate,
    PropertyDefinition,
    Relationship,
    Taxonomy,
    same_attributes,
    edge_attribute_values,
)
from .events import (
    AttributeDefinitionCreated,
    AttributeDefinitionDeleted,
    AttributeDefinitionUpdated,
    ClassCreated,
    ClassDeleted,
    ClassMoved,
    ClassUpdated,
    GraphInvalidated,
    IndividualCreated,
    IndividualDeleted,
    IndividualUpdated,
    PredicateCreated,
    PredicateDeleted,
    PredicateUpdated,
    PropertyDefinitionCreated,
    PropertyDefinitionDeleted,
    PropertyDefinitionUpdated,
    RelationshipCreated,
    RelationshipDeleted,
    RelationshipUpdated,
    SchemeCreated,
    SchemeDeleted,
    SchemeUpdated,
    TaxonomyCreated,
    TaxonomyDeleted,
    TaxonomyUpdated,
)
from .exceptions import (
    CircularReferenceError,
    DatasetMismatchError,
    DerivedTypeError,
    DomainRangeMismatchError,
    DuplicateEntityError,
    EntityInUseError,
    EntityNotFoundError,
    IdentifierConflictError,
    OntologyError,
)
from .ports import (
    EmbeddingService,
    IndividualVectorIndex,
    OntologyRepository,
    SchemaVectorIndex,
)
from .relationship_fit import RelationshipFit
from .snapshots import entity_snapshot
from .value_objects import (
    STRUCTURE_FIELDS,
    ClassCounts,
    DataPropertyValue,
    DatasetDeletion,
    DataType,
    ExternalReference,
    IndividualMerge,
    SchemeCounts,
    SourceRevision,
    Status,
    normalize_distinguish_from,
    normalize_evidence_signals,
    validate_default_value_against_allowed_values,
    validate_hex_color,
    validate_identifier,
    validate_predicate_identifier,
)

_logger = logging.getLogger(__name__)


def _serialize_data_properties(values: list[DataPropertyValue]) -> list[dict[str, object]]:
    """JSON-compatible form of data property values, for event payloads."""
    return [
        {"property_identifier": v.property_identifier, "value": v.value, "datatype": v.datatype}
        for v in values
    ]


def _serialize_external_references(refs: list[ExternalReference]) -> list[dict[str, object]]:
    """JSON-compatible form of external references, for event payloads."""
    return [
        {
            "source": ref.source,
            "identifier": ref.identifier,
            "uri": ref.uri,
            "metadata": dict(ref.metadata) if ref.metadata is not None else None,
        }
        for ref in refs
    ]


def _property_event_values(prop_def: PropertyDefinition) -> dict[str, object]:
    """The updatable fields of a property definition, as an event payload records them."""
    return {
        "identifier": prop_def.identifier,
        "title": prop_def.title,
        "description": prop_def.description,
        "canonical_predicate": prop_def.canonical_predicate,
        "predicate_id": prop_def.predicate_id,
        "is_relevant": prop_def.is_relevant,
        "domain_class_id": prop_def.domain_class_id,
        "range_class_id": prop_def.range_class_id,
        "derived": prop_def.derived,
        **{name: getattr(prop_def, name) for name in STRUCTURE_FIELDS},
        "external_references": _serialize_external_references(prop_def.external_references),
    }


def _check_structure(prop_def: PropertyDefinition) -> None:
    """Refuse an ill-formed structure (PropertyDefinition.structure_problems)."""
    problems = prop_def.structure_problems()
    if problems:
        raise ValueError(f"Relationship type {prop_def.identifier!r}: " + "; ".join(problems))


def _predicate_event_values(predicate: Predicate) -> dict[str, object]:
    """The updatable fields of a predicate, as an event payload records them."""
    return {
        "identifier": predicate.identifier,
        "title": predicate.title,
        "description": predicate.description,
        "inverse": predicate.inverse,
        **{name: getattr(predicate, name) for name in PREDICATE_CHARACTERISTICS},
        "external_references": _serialize_external_references(predicate.external_references),
    }


def _check_not_derived(cls: Class) -> None:
    """Refuse to make an individual of a derived class: its client computes them."""
    if cls.derived:
        raise DerivedTypeError(
            f"Class {cls.title!r} is derived: its individuals are computed from other"
            " data, not created directly"
        )


def _blank_to_none(text: str | None) -> str | None:
    """Treat empty or whitespace-only text as absent."""
    return text if text and text.strip() else None


class OntologyService:
    """
    Service implementing all business rules for ontology management.

    This service accepts repository, embedding, and event publisher ports
    via constructor injection, enforcing the dependency rule (no infrastructure
    imports in this domain layer).
    """

    def __init__(
        self,
        repository: OntologyRepository,
        embedding_service: EmbeddingService,
        event_publisher: EventPublisher,
        schema_index: SchemaVectorIndex | None = None,
        individual_index: IndividualVectorIndex | None = None,
        transaction_scope: TransactionScope | None = None,
    ) -> None:
        """
        Initialize the service with port dependencies.

        Args:
            repository: Port for persisting and retrieving entities
            embedding_service: Port for generating semantic embeddings
            event_publisher: Port for publishing domain events
            schema_index: Optional vector index kept in sync on write so schema
                nodes are immediately searchable. No-op when not provided.
            individual_index: Optional vector index kept in sync on write so
                individuals are recognizable across documents (#1142). No-op
                when not provided.
            transaction_scope: Optional; makes a dataset delete atomic (all of its
                individuals, relationships and change events go, or none)
        """
        self._repository = repository
        self._embedding_service = embedding_service
        self._event_publisher = event_publisher
        self._schema_index = schema_index
        self._individual_index = individual_index
        self._transaction_scope = transaction_scope

    def _sync_vector_index(self, entity_id: str, title: str, description: str | None) -> None:
        """
        Keep the schema vector index in sync after a title/description write.

        Best-effort secondary side-effect: a failure here (e.g. embedding model
        unavailable, index DB locked) must NOT fail the already-persisted
        create/update — that would surface a spurious error for a succeeded
        write and cause confusing duplicate-on-retry. Mirrors how event-publish
        failures are treated as non-fatal. The entity is saved but unsearchable
        until the next reindex.

        Inside a transaction scope (a proposal apply, a revert) the index writes
        through the scope's session. An embedding failure is still swallowed
        here, but a failure writing the vectors (a flush error) leaves that
        session unusable, so the scope's commit fails and the whole operation
        rolls back: it fails atomically rather than being swallowed.
        """
        if self._schema_index is None:
            return
        try:
            self._schema_index.index_entity(entity_id, title, description)
        except Exception:  # noqa: BLE001 - index sync must not fail the primary write
            _logger.error(
                "Vector index sync failed for entity %s; entity saved but not "
                "searchable until reindex.",
                entity_id,
                exc_info=True,
            )

    def _sync_individual_index(
        self, individual_id: str, title: str, description: str | None
    ) -> None:
        """
        Keep the individual vector index in sync after an individual write (#1142).

        Best-effort secondary side-effect with the same contract as
        `_sync_vector_index` (including the inside-a-transaction exception: a
        flush failure fails the operation atomically): a failure here must NOT
        fail the already-persisted create/update. The individual is saved but
        not recognizable across documents until the next reindex. No delete handling is needed — the
        embedding lives on the entity row, so `delete_individual` drops it with
        the row.
        """
        if self._individual_index is None:
            return
        try:
            self._individual_index.index_individual(individual_id, title, description)
        except Exception:  # noqa: BLE001 - index sync must not fail the primary write
            _logger.error(
                "Individual index sync failed for %s; individual saved but not "
                "recognizable until reindex.",
                individual_id,
                exc_info=True,
            )

    # Taxonomy operations

    def create_taxonomy(
        self,
        title: str,
        description: str | None = None,
        color: str | None = None,
        identifier: str | None = None,
        vision: str | None = None,
    ) -> Taxonomy:
        """
        Create a new taxonomy.

        Validates that the identifier is unique across all schema-tier entities
        and that the title is unique across taxonomies.

        Args:
            title: Display name for the taxonomy
            description: Optional one-paragraph summary
            color: Optional hex color string for the swatch
            identifier: (Optional) globally-unique slug identifier;
                auto-generated from title if not provided
            vision: Optional full vision statement (markdown); blank is stored as None

        Returns:
            The created Taxonomy

        Raises:
            IdentifierConflictError: If the identifier is already in use
            DuplicateEntityError: If a taxonomy with this title already exists
            ValueError: If title is empty or identifier/color are invalid
        """
        if not title or not title.strip():
            raise ValueError("Title cannot be empty")

        # Check for duplicate title first
        existing = self._repository.list_taxonomies(limit=None)
        if any(t.title == title for t in existing):
            raise DuplicateEntityError(f"Taxonomy with title '{title}' already exists")

        # Check identifier uniqueness only if provided
        if identifier is not None and self._repository.get_by_identifier(identifier) is not None:
            raise IdentifierConflictError(identifier)

        taxonomy_id = str(uuid4())
        now = datetime.now(timezone.utc)
        taxonomy = Taxonomy(
            id=taxonomy_id,
            title=title,
            identifier=identifier,
            description=description,
            vision=_blank_to_none(vision),
            color=color,
            created_at=now,
            last_modified=now,
        )
        taxonomy = self._repository.save_taxonomy(taxonomy)

        failures = self._event_publisher.publish(
            TaxonomyCreated(
                taxonomy_id=taxonomy_id,
                title=title if title else "",
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for TaxonomyCreated (taxonomy_id=%s): %s. "
                "Taxonomy is created but audit trail may have gaps.",
                taxonomy_id,
                handler_names,
            )

        return taxonomy

    def get_taxonomy(self, taxonomy_id: str) -> Taxonomy:
        """
        Retrieve a taxonomy by ID.

        Args:
            taxonomy_id: The ID of the taxonomy

        Returns:
            The Taxonomy

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)
        return taxonomy

    def list_taxonomies(
        self,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: str | None = None,
    ) -> list[Taxonomy]:
        """
        Retrieve taxonomies with optional pagination, sorting, and text search.

        Args:
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            List of Taxonomy entities
        """
        return self._repository.list_taxonomies(
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=query,
        )

    def count_taxonomies(self, query: str | None = None) -> int:
        """
        Count taxonomies, optionally filtered by text search.

        Args:
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            Total count of taxonomies
        """
        return self._repository.count_taxonomies(query=query)

    def update_taxonomy(
        self,
        taxonomy_id: str,
        title: str | None = None,
        description: str | None = None,
        color: str | None = None,
        vision: str | None = None,
        external_references: list[ExternalReference] | None = None,
    ) -> Taxonomy:
        """
        Update a taxonomy's title, summary (description), vision, color, and/or
        external references.

        Identifier is immutable post-create and cannot be updated.

        Args:
            taxonomy_id: The taxonomy ID
            title: New title (optional)
            description: New one-paragraph summary (optional)
            color: New hex color string (optional, '' or None clears)
            vision: New vision statement (optional; None leaves it, '' clears it)
            external_references: The whole new list of references (optional;
                None leaves them)

        Returns:
            The updated Taxonomy

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
            DuplicateEntityError: If the title already exists
            ValueError: If the title is empty or color is invalid
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

        # Capture old values before modification
        old_title = taxonomy.title
        old_description = taxonomy.description
        old_vision = taxonomy.vision
        old_color = taxonomy.color
        old_references = list(taxonomy.external_references)

        # Check if new title is unique
        if title is not None and title != taxonomy.title:
            if not title or not title.strip():
                raise ValueError("Title cannot be empty")
            existing = self._repository.list_taxonomies(limit=None)
            if any(t.id != taxonomy_id and t.title == title for t in existing):
                raise DuplicateEntityError(f"Taxonomy with title '{title}' already exists")
            taxonomy.title = title

        if description is not None:
            taxonomy.description = description

        if vision is not None:
            taxonomy.vision = _blank_to_none(vision)

        if color is not None:
            # Re-validate via the entity's helper by reassigning + post-init equivalent.
            taxonomy.color = validate_hex_color(color)

        if external_references is not None:
            taxonomy.external_references = list(external_references)

        # Guard against no-op updates
        title_changed = title is not None and title != old_title
        desc_changed = description is not None and description != old_description
        vision_changed = vision is not None and taxonomy.vision != old_vision
        color_changed = color is not None and taxonomy.color != old_color
        refs_changed = external_references is not None and (
            taxonomy.external_references != old_references
        )

        if not (title_changed or desc_changed or vision_changed or color_changed or refs_changed):
            return taxonomy

        taxonomy.last_modified = datetime.now(timezone.utc)
        taxonomy = self._repository.save_taxonomy(taxonomy)

        # Emit event only if there were actual changes
        changed = tuple(
            f
            for f, was_changed in [
                ("title", title_changed),
                ("description", desc_changed),
                ("vision", vision_changed),
                ("color", color_changed),
                ("external_references", refs_changed),
            ]
            if was_changed
        )

        old_values: dict[str, object] = {}
        new_values: dict[str, object] = {}
        if title_changed:
            old_values["title"] = old_title
            new_values["title"] = title
        if desc_changed:
            old_values["description"] = old_description
            new_values["description"] = description
        if vision_changed:
            old_values["vision"] = old_vision
            new_values["vision"] = taxonomy.vision
        if color_changed:
            old_values["color"] = old_color
            new_values["color"] = taxonomy.color
        if refs_changed:
            old_values["external_references"] = [ref.to_dict() for ref in old_references]
            new_values["external_references"] = [
                ref.to_dict() for ref in taxonomy.external_references
            ]

        failures = self._event_publisher.publish(
            TaxonomyUpdated(
                taxonomy_id=taxonomy_id,
                changed_fields=changed,
                old_values=old_values,
                new_values=new_values,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for TaxonomyUpdated (taxonomy_id=%s): %s. "
                "Taxonomy is updated but audit trail may have gaps.",
                taxonomy_id,
                handler_names,
            )

        return taxonomy

    def set_taxonomy_mirrored(self, taxonomy_id: str, mirrored: bool) -> Taxonomy:
        """
        Mark a taxonomy as mirroring an external source of truth, or not.

        A governance setting like the approval policy: it changes no ontology
        content, so it records no change event and a revert never touches it.

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)
        if taxonomy.mirrored is mirrored:
            return taxonomy
        taxonomy.mirrored = mirrored
        return self._repository.save_taxonomy(taxonomy)

    def set_taxonomy_source_revision(
        self, taxonomy_id: str, revision: SourceRevision | None
    ) -> Taxonomy:
        """
        Record the source revision a taxonomy was imported at (None clears it).
        Like `set_taxonomy_mirrored`, it records no change event.

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)
        if taxonomy.source_revision == revision:
            return taxonomy
        taxonomy.source_revision = revision
        return self._repository.save_taxonomy(taxonomy)

    def rename_taxonomy(self, taxonomy_id: str, new_title: str) -> Taxonomy:
        """
        Rename a taxonomy.

        Validates that the new title is unique across all taxonomies.

        Args:
            taxonomy_id: The ID of the taxonomy to rename
            new_title: The new title for the taxonomy

        Returns:
            The updated Taxonomy

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
            DuplicateEntityError: If a taxonomy with the new title already exists
            ValueError: If new_title is empty or whitespace
        """
        if not new_title or not new_title.strip():
            raise ValueError("Title cannot be empty")

        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

        # Check for duplicate title (excluding the current taxonomy)
        existing = self._repository.list_taxonomies(limit=None)
        if any(t.title == new_title and t.id != taxonomy_id for t in existing):
            raise DuplicateEntityError(f"Taxonomy with title '{new_title}' already exists")

        # Guard against no-op updates
        if new_title == taxonomy.title:
            return taxonomy

        # Capture old value before modification
        old_title = taxonomy.title

        taxonomy.rename(new_title)
        taxonomy = self._repository.save_taxonomy(taxonomy)

        failures = self._event_publisher.publish(
            TaxonomyUpdated(
                taxonomy_id=taxonomy_id,
                changed_fields=("title",),
                old_values={"title": old_title},
                new_values={"title": new_title},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for TaxonomyUpdated (taxonomy_id=%s): %s. "
                "Taxonomy is updated but audit trail may have gaps.",
                taxonomy_id,
                handler_names,
            )

        return taxonomy

    def delete_taxonomy(self, taxonomy_id: str) -> None:
        """
        Delete a taxonomy.

        Validates that the taxonomy has no concept schemes before deletion.

        Args:
            taxonomy_id: The ID of the taxonomy to delete

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
            OntologyError: If the taxonomy has concept schemes
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

        # Check for concept schemes
        schemes = self._repository.list_concept_schemes(taxonomy_id=taxonomy_id, limit=None)
        if schemes:
            raise OntologyError(
                f"Cannot delete taxonomy {taxonomy_id}: it has {len(schemes)} concept" " scheme(s)"
            )

        in_use = self._repository.count_property_definitions(taxonomy_id=taxonomy_id)
        if in_use:
            raise EntityInUseError(
                f"Cannot delete taxonomy {taxonomy_id}: {in_use} relationship type(s) use"
                " its predicates"
            )

        self._repository.delete_taxonomy(taxonomy_id)

        failures = self._event_publisher.publish(
            TaxonomyDeleted(
                taxonomy_id=taxonomy_id,
                title=taxonomy.title,
                snapshot=entity_snapshot(taxonomy),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for TaxonomyDeleted (taxonomy_id=%s): %s. "
                "Taxonomy is deleted but audit trail may have gaps.",
                taxonomy_id,
                handler_names,
            )

    def publish_taxonomy(self, taxonomy_id: str, commit_message: str | None = None) -> Taxonomy:
        """
        Publish a taxonomy, transitioning status from draft to published.

        Args:
            taxonomy_id: The ID of the taxonomy to publish
            commit_message: Optional commit message for the publication

        Returns:
            The updated Taxonomy with status=published

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

        if taxonomy.status == Status.PUBLISHED:
            return taxonomy

        old_status = taxonomy.status
        taxonomy.status = Status.PUBLISHED
        taxonomy.last_modified = datetime.now(timezone.utc)
        taxonomy = self._repository.save_taxonomy(taxonomy)

        failures = self._event_publisher.publish(
            TaxonomyUpdated(
                taxonomy_id=taxonomy_id,
                changed_fields=("status",),
                old_values={"status": old_status},
                new_values={"status": Status.PUBLISHED.value},
                commit_message=commit_message,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for TaxonomyUpdated publish (taxonomy_id=%s):"
                " %s. Taxonomy is published but audit trail may have gaps.",
                taxonomy_id,
                handler_names,
            )

        return taxonomy

    def get_publish_diff_stats(self, taxonomy_id: str) -> dict[str, int]:
        """
        Calculate diff statistics for publishing a taxonomy.

        Returns counts of classes that will be affected by the publish action.

        Args:
            taxonomy_id: The ID of the taxonomy to get publish diff stats for

        Returns:
            Dictionary with keys: 'added', 'modified', 'removed' (counts)

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

        # For a draft taxonomy, count all classes as "added" (they will be published)
        # In a full version history system, we would compare with the last published version
        schemes = self._repository.list_concept_schemes(taxonomy_id=taxonomy_id, limit=None)
        total_classes = 0
        for scheme in schemes:
            total_classes += self.count_classes(concept_scheme_id=scheme.id)

        return {
            "added": total_classes if taxonomy.status == Status.DRAFT else 0,
            "modified": 0,
            "removed": 0,
        }

    # ConceptScheme operations

    def create_scheme(
        self,
        taxonomy_id: str,
        title: str,
        description: str | None = None,
        color: str | None = None,
        identifier: str | None = None,
    ) -> ConceptScheme:
        """
        Create a new concept scheme within a taxonomy.

        Validates that:
        - The parent taxonomy exists
        - The identifier is globally unique
        - The title is unique within the taxonomy

        Args:
            taxonomy_id: ID of the parent taxonomy
            title: Display name for the scheme
            description: Optional longer description
            color: Optional hex color string for the swatch
            identifier: (Optional) globally-unique slug identifier;
                auto-generated from title if not provided

        Returns:
            The created ConceptScheme

        Raises:
            EntityNotFoundError: If the parent taxonomy does not exist
            IdentifierConflictError: If the identifier is already in use
            DuplicateEntityError: If a scheme with this title already exists in this taxonomy
            ValueError: If title is empty or identifier/color are invalid
        """
        if not title or not title.strip():
            raise ValueError("Title cannot be empty")

        # Validate taxonomy exists
        taxonomy = self._repository.get_taxonomy(taxonomy_id)
        if taxonomy is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)

        # Check for duplicate title within this taxonomy
        existing_schemes = self._repository.list_concept_schemes(
            taxonomy_id=taxonomy_id, limit=None
        )
        if any(s.title == title for s in existing_schemes):
            raise DuplicateEntityError(
                f"ConceptScheme with title '{title}' already exists in this taxonomy"
            )

        # Check identifier uniqueness only if provided
        if identifier is not None and self._repository.get_by_identifier(identifier) is not None:
            raise IdentifierConflictError(identifier)

        scheme_id = str(uuid4())
        now = datetime.now(timezone.utc)
        scheme = ConceptScheme(
            id=scheme_id,
            taxonomy_id=taxonomy_id,
            title=title,
            identifier=identifier,
            description=description,
            color=color,
            created_at=now,
            last_modified=now,
        )
        scheme = self._repository.save_concept_scheme(scheme)

        failures = self._event_publisher.publish(
            SchemeCreated(
                concept_scheme_id=scheme_id,
                title=title,
                taxonomy_id=taxonomy_id,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for SchemeCreated (concept_scheme_id=%s): %s. "
                "Scheme is created but audit trail may have gaps.",
                scheme_id,
                handler_names,
            )

        return scheme

    def get_scheme_counts(
        self, taxonomy_id: str, dataset_id: str | None = None
    ) -> list[SchemeCounts]:
        """
        Count the classes, individuals and property definitions of each scheme in a taxonomy.

        Args:
            taxonomy_id: The ID of the taxonomy
            dataset_id: Optional dataset whose individuals to count (all if None)

        Returns:
            One SchemeCounts per concept scheme in the taxonomy

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        self.get_taxonomy(taxonomy_id)
        return self._repository.count_by_scheme(taxonomy_id, dataset_id=dataset_id)

    def get_class_counts(
        self, concept_scheme_id: str, dataset_id: str | None = None
    ) -> list[ClassCounts]:
        """
        Count the individuals, domain property definitions and outgoing relationships per class.

        Args:
            concept_scheme_id: The ID of the concept scheme
            dataset_id: Optional dataset whose individuals and relationships to count

        Returns:
            One ClassCounts per class in the scheme

        Raises:
            EntityNotFoundError: If the scheme does not exist
        """
        self.get_concept_scheme(concept_scheme_id)
        return self._repository.count_by_class(concept_scheme_id, dataset_id=dataset_id)

    def get_concept_scheme(self, concept_scheme_id: str) -> ConceptScheme:
        """
        Retrieve a concept scheme by ID.

        Args:
            concept_scheme_id: The ID of the concept scheme

        Returns:
            The ConceptScheme

        Raises:
            EntityNotFoundError: If the scheme does not exist
        """
        scheme = self._repository.get_concept_scheme(concept_scheme_id)
        if scheme is None:
            raise EntityNotFoundError("ConceptScheme", concept_scheme_id)
        return scheme

    def list_concept_schemes(
        self,
        taxonomy_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: str | None = None,
    ) -> list[ConceptScheme]:
        """
        Retrieve concept schemes with optional filtering, pagination, sorting, and text search.

        Args:
            taxonomy_id: Optional ID to filter schemes to a specific taxonomy
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            List of ConceptScheme entities
        """
        return self._repository.list_concept_schemes(
            taxonomy_id=taxonomy_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=query,
        )

    def count_concept_schemes(
        self, taxonomy_id: str | None = None, query: str | None = None
    ) -> int:
        """
        Count concept schemes, optionally filtered by taxonomy and text search.

        Args:
            taxonomy_id: Optional taxonomy ID to filter by
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            Total count of concept schemes
        """
        return self._repository.count_concept_schemes(taxonomy_id=taxonomy_id, query=query)

    def rename_scheme(self, concept_scheme_id: str, new_title: str) -> ConceptScheme:
        """
        Rename a concept scheme.

        Validates that the new title is unique within the scheme's parent taxonomy.

        Args:
            concept_scheme_id: The ID of the concept scheme to rename
            new_title: The new title for the scheme

        Returns:
            The updated ConceptScheme

        Raises:
            EntityNotFoundError: If the scheme does not exist
            DuplicateEntityError: If a scheme with the new title already exists in this taxonomy
            ValueError: If new_title is empty or whitespace
        """
        if not new_title or not new_title.strip():
            raise ValueError("Title cannot be empty")

        scheme = self._repository.get_concept_scheme(concept_scheme_id)
        if scheme is None:
            raise EntityNotFoundError("ConceptScheme", concept_scheme_id)

        # Check for duplicate title within this taxonomy (excluding the current scheme)
        existing_schemes = self._repository.list_concept_schemes(
            taxonomy_id=scheme.taxonomy_id, limit=None
        )
        if any(s.title == new_title and s.id != concept_scheme_id for s in existing_schemes):
            raise DuplicateEntityError(
                f"ConceptScheme with title '{new_title}' already exists in this" " taxonomy"
            )

        # Guard against no-op updates
        if new_title == scheme.title:
            return scheme

        # Capture old value before modification
        old_title = scheme.title

        scheme.rename(new_title)
        scheme = self._repository.save_concept_scheme(scheme)

        failures = self._event_publisher.publish(
            SchemeUpdated(
                concept_scheme_id=concept_scheme_id,
                taxonomy_id=scheme.taxonomy_id,
                changed_fields=("title",),
                old_values={"title": old_title},
                new_values={"title": new_title},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for SchemeUpdated (concept_scheme_id=%s): %s. "
                "Scheme is updated but audit trail may have gaps.",
                concept_scheme_id,
                handler_names,
            )

        return scheme

    def delete_scheme(self, concept_scheme_id: str) -> None:
        """
        Delete a concept scheme.

        Validates that the scheme has no classes before deletion.

        Args:
            concept_scheme_id: The ID of the concept scheme to delete

        Raises:
            EntityNotFoundError: If the scheme does not exist
            OntologyError: If the scheme has classes
        """
        scheme = self._repository.get_concept_scheme(concept_scheme_id)
        if scheme is None:
            raise EntityNotFoundError("ConceptScheme", concept_scheme_id)

        # Check for classes
        classes = self._repository.list_classes(concept_scheme_id=concept_scheme_id, limit=None)
        if classes:
            raise OntologyError(
                f"Cannot delete concept scheme {concept_scheme_id}: it has"
                f" {len(classes)} class(es)"
            )

        self._repository.delete_concept_scheme(concept_scheme_id)

        failures = self._event_publisher.publish(
            SchemeDeleted(
                concept_scheme_id=concept_scheme_id,
                taxonomy_id=scheme.taxonomy_id,
                title=scheme.title,
                snapshot=entity_snapshot(scheme),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for SchemeDeleted (concept_scheme_id=%s): %s. "
                "Scheme is deleted but audit trail may have gaps.",
                concept_scheme_id,
                handler_names,
            )

    # Class operations

    def create_class(
        self,
        concept_scheme_id: str,
        title: str,
        description: str | None = None,
        color: str | None = None,
        parent_class_id: str | None = None,
        identifier: str | None = None,
        source_run_id: str | None = None,
        external_references: list[ExternalReference] | None = None,
        derived: bool = False,
        distinguish_from: list[dict[str, str]] | None = None,
        evidence_signals: list[str] | None = None,
        standard_reference: str | None = None,
    ) -> Class:
        """
        Create a new class within a concept scheme.

        Validates that:
        - The parent scheme exists
        - The identifier is globally unique
        - The title is unique within the scheme
        - If a parent class is provided, it exists and is in the same scheme
        - The parent class ID is not the class ID (prevented in create, but checked)

        Args:
            concept_scheme_id: ID of the parent concept scheme
            title: Display name for the class
            description: Optional longer description
            color: Optional hex color string for the swatch
            parent_class_id: Optional ID of the parent class for hierarchy
            identifier: (Optional) globally-unique slug identifier;
                auto-generated from title if not provided
            source_run_id: Optional ID of the pipeline run that produced this
                class, for provenance tracking
            external_references: Optional references to external sources (e.g. the
                bundle the class was loaded from)
            derived: Whether the client computes its individuals from other data
                (then none is created directly; see Class.derived)
            distinguish_from: When to use another class of the taxonomy instead
                ([{"class_id", "when"}]; see Class.distinguish_from)
            evidence_signals: Observable signals of an instance
            standard_reference: The standard the class follows

        Returns:
            The created Class with generated embedding

        Raises:
            EntityNotFoundError: If scheme or parent class does not exist
            IdentifierConflictError: If the identifier is already in use
            DuplicateEntityError: If a class with this title already exists in this scheme
            ValueError: If title is empty, identifier/color are invalid, or
                distinguish_from names a class outside the taxonomy
        """
        if not title or not title.strip():
            raise ValueError("Title cannot be empty")

        # Validate scheme exists
        scheme = self._repository.get_concept_scheme(concept_scheme_id)
        if scheme is None:
            raise EntityNotFoundError("ConceptScheme", concept_scheme_id)
        distinguish_from = self._distinguish_from(distinguish_from, scheme.taxonomy_id)

        # Check for duplicate title within this scheme
        existing_classes = self._repository.list_classes(
            concept_scheme_id=concept_scheme_id, limit=None
        )
        if any(c.title == title for c in existing_classes):
            raise DuplicateEntityError(f"Class with title '{title}' already exists in this scheme")

        # Check identifier uniqueness only if provided
        if identifier is not None and self._repository.get_by_identifier(identifier) is not None:
            raise IdentifierConflictError(identifier)

        # Validate parent class if provided
        if parent_class_id is not None:
            parent_class = self._repository.get_class(parent_class_id)
            if parent_class is None:
                raise EntityNotFoundError("Class", parent_class_id)
            # Verify parent is in the same scheme
            if parent_class.concept_scheme_id != concept_scheme_id:
                raise ValueError(f"Parent class {parent_class_id} is not in the same scheme")

        class_id = str(uuid4())

        # Generate embedding for the class
        embed_text = f"{title} {description or ''}".strip()
        embedding = self._embedding_service.embed(embed_text)

        now = datetime.now(timezone.utc)
        cls = Class(
            id=class_id,
            concept_scheme_id=concept_scheme_id,
            taxonomy_id=scheme.taxonomy_id,
            title=title,
            identifier=identifier,
            description=description,
            color=color,
            parent_class_id=parent_class_id,
            embedding=embedding,
            created_at=now,
            last_modified=now,
            source_run_id=source_run_id,
            external_references=list(external_references or []),
            derived=bool(derived),
            distinguish_from=distinguish_from,
            evidence_signals=normalize_evidence_signals(evidence_signals),
            standard_reference=standard_reference,
        )
        cls = self._repository.save_class(cls)
        self._sync_vector_index(cls.id, cls.title, cls.description)

        failures = self._event_publisher.publish(
            ClassCreated(
                class_id=class_id,
                title=title,
                concept_scheme_id=concept_scheme_id,
                taxonomy_id=scheme.taxonomy_id,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for ClassCreated (class_id=%s): %s. "
                "Class is created but audit trail may have gaps.",
                class_id,
                handler_names,
            )

        return cls

    def get_class(self, class_id: str) -> Class:
        """
        Retrieve a class by ID.

        Args:
            class_id: The ID of the class

        Returns:
            The Class

        Raises:
            EntityNotFoundError: If the class does not exist
        """
        cls = self._repository.get_class(class_id)
        if cls is None:
            raise EntityNotFoundError("Class", class_id)
        return cls

    def list_classes(
        self,
        concept_scheme_id: str | None = None,
        parent_class_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: str | None = None,
        ids: list[str] | None = None,
    ) -> list[Class]:
        """
        Retrieve classes with optional filtering, sorting, text search and pagination.

        Args:
            concept_scheme_id: Optional concept scheme ID to filter by
            parent_class_id: Optional parent class ID to filter by (for hierarchy)
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of class IDs to restrict results to

        Returns:
            List of Class entities
        """
        return self._repository.list_classes(
            concept_scheme_id=concept_scheme_id,
            parent_class_id=parent_class_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=query,
            ids=ids,
        )

    def list_taxonomy_classes(self, taxonomy_id: str) -> list[Class]:
        """
        Every class of one taxonomy, across its concept schemes, by title.

        A taxonomy's classes are its schema, a bounded set, so this is not paginated.

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        self.get_taxonomy(taxonomy_id)
        return self._repository.list_classes(taxonomy_id=taxonomy_id, limit=None, sort_by="title")

    def update_class(
        self,
        class_id: str,
        title: str | None = None,
        description: str | None = None,
        color: str | None = None,
        external_references: list[ExternalReference] | None = None,
        derived: bool | None = None,
        distinguish_from: list[dict[str, str]] | None = None,
        evidence_signals: list[str] | None = None,
        standard_reference: str | None = None,
        identifier: str | None = None,
    ) -> Class:
        """
        Update a class's identifier, title, description, color, external
        references, derived flag and/or operational definition
        (distinguish_from, evidence_signals, standard_reference).

        A new identifier is checked as a create checks it: unused across the
        ontology (taxonomies, schemes, classes and relationship types share one
        namespace). The class keeps its id, so its individuals, attributes and
        relationship types keep pointing at it (a bundle rename, #1893).

        Validates that:
        - The class exists
        - If a new title is provided, it is unique within the scheme (excluding the current class)
        - If a new identifier is provided, no other entity has it

        If either title or description changed, regenerates the embedding.
        If only color changed, the embedding is left unchanged.

        Args:
            class_id: The ID of the class to update
            title: New title (optional)
            description: New description (optional)
            color: New hex color string (optional)
            external_references: New list of external references, replacing the
                existing list (optional)
            derived: New derived flag (optional; see Class.derived)
            distinguish_from: New distinguish_from, replacing it ([] clears it)
            evidence_signals: New evidence signals, replacing them ([] clears them)
            standard_reference: New standard reference ("" clears it)
            identifier: New identifier (optional)

        Returns:
            The updated Class

        Raises:
            EntityNotFoundError: If the class does not exist
            DuplicateEntityError: If a class with the new title already exists in this scheme
            IdentifierConflictError: If another entity already has the new identifier
            ValueError: If the color is invalid, the new identifier is blank, or
                distinguish_from names the class itself or a class outside its taxonomy
        """
        cls = self._repository.get_class(class_id)
        if cls is None:
            raise EntityNotFoundError("Class", class_id)

        old_identifier = cls.identifier
        if identifier is not None:
            identifier = validate_identifier(identifier)
        identifier_changed = identifier is not None and identifier != cls.identifier
        if identifier is not None and identifier_changed:
            self._check_identifier_free(identifier)

        # Capture old values before modification
        old_title = cls.title
        old_description = cls.description
        old_color = cls.color
        old_references = list(cls.external_references)

        title_changed = title is not None and title != cls.title
        desc_changed = description is not None and description != cls.description

        # Check for empty title first if title is changing
        if title_changed:
            if not title or not title.strip():
                raise ValueError("Title cannot be empty")
            existing_classes = self._repository.list_classes(
                concept_scheme_id=cls.concept_scheme_id, limit=None
            )
            if any(c.title == title and c.id != class_id for c in existing_classes):
                raise DuplicateEntityError(
                    f"Class with title '{title}' already exists in this scheme"
                )
            cls.title = title

        if desc_changed:
            cls.description = description

        if color is not None:
            cls.color = validate_hex_color(color)

        color_changed = color is not None and cls.color != old_color

        refs_changed = external_references is not None and list(external_references) != list(
            old_references
        )
        if refs_changed and external_references is not None:
            cls.external_references = list(external_references)

        old_derived = cls.derived
        derived_changed = derived is not None and bool(derived) != cls.derived
        if derived_changed:
            cls.derived = bool(derived)

        # The operational definition: each given field replaces the old value
        definition_changes: dict[str, tuple[object, object]] = {}
        if distinguish_from is not None:
            new_distinguish = self._distinguish_from(
                distinguish_from, cls.taxonomy_id, cls.id, kept=cls.distinguish_from
            )
            if new_distinguish != cls.distinguish_from:
                definition_changes["distinguish_from"] = (cls.distinguish_from, new_distinguish)
                cls.distinguish_from = new_distinguish
        if evidence_signals is not None:
            new_signals = normalize_evidence_signals(evidence_signals)
            if new_signals != cls.evidence_signals:
                definition_changes["evidence_signals"] = (cls.evidence_signals, new_signals)
                cls.evidence_signals = new_signals
        if standard_reference is not None:
            new_standard = standard_reference.strip() or None
            if new_standard != cls.standard_reference:
                definition_changes["standard_reference"] = (cls.standard_reference, new_standard)
                cls.standard_reference = new_standard

        if identifier_changed:
            cls.identifier = identifier

        # Regenerate embedding only if title or description changed
        if title_changed or desc_changed:
            embed_text = f"{cls.title} {cls.description or ''}".strip()
            embedding = self._embedding_service.embed(embed_text)
            cls.embedding = embedding

        # Guard against no-op updates
        if not (
            identifier_changed
            or title_changed
            or desc_changed
            or color_changed
            or refs_changed
            or derived_changed
            or definition_changes
        ):
            return cls

        cls.last_modified = datetime.now(timezone.utc)
        cls = self._repository.save_class(cls)
        if title_changed or desc_changed:
            self._sync_vector_index(cls.id, cls.title, cls.description)

        changed = tuple(
            f
            for f, was_changed in [
                ("identifier", identifier_changed),
                ("title", title_changed),
                ("description", desc_changed),
                ("external_references", refs_changed),
                ("derived", derived_changed),
            ]
            if was_changed
        ) + tuple(definition_changes)

        old_values: dict[str, object] = {}
        new_values: dict[str, object] = {}
        if identifier_changed:
            old_values["identifier"] = old_identifier
            new_values["identifier"] = cls.identifier
        if title_changed:
            old_values["title"] = old_title
            new_values["title"] = cls.title
        if desc_changed:
            old_values["description"] = old_description
            new_values["description"] = cls.description
        if refs_changed:
            old_values["external_references"] = [ref.to_dict() for ref in old_references]
            new_values["external_references"] = [ref.to_dict() for ref in cls.external_references]
        if derived_changed:
            old_values["derived"] = old_derived
            new_values["derived"] = cls.derived
        for name, (old, new) in definition_changes.items():
            old_values[name] = old
            new_values[name] = new

        failures = self._event_publisher.publish(
            ClassUpdated(
                class_id=class_id,
                changed_fields=changed,
                old_values=old_values,
                new_values=new_values,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for ClassUpdated (class_id=%s): %s. "
                "Class is updated but audit trail may have gaps.",
                class_id,
                handler_names,
            )

        return cls

    def _distinguish_from(
        self,
        items: list[dict[str, str]] | None,
        taxonomy_id: str,
        class_id: str | None = None,
        kept: list[dict[str, str]] | None = None,
    ) -> list[dict[str, str]]:
        """
        A class's distinguish_from, checked: each entry names another class of
        the same taxonomy. Entries naming a class the current value (`kept`)
        already names aren't checked again, so a class deleted since doesn't
        block an edit of the others (and a revert of its delete restores it).

        Raises:
            ValueError: If an entry is malformed, names the class itself, or newly
                names a class that doesn't exist in the taxonomy
        """
        normalized = normalize_distinguish_from(items)
        already = {entry["class_id"] for entry in kept or []}
        for entry in normalized:
            other_id = entry["class_id"]
            if other_id in already:
                continue
            if other_id == class_id:
                raise ValueError("distinguish_from can't name the class itself")
            other = self._repository.get_class(other_id)
            if other is None or other.taxonomy_id != taxonomy_id:
                raise ValueError(f"distinguish_from names {other_id}, not a class of this taxonomy")
        return normalized

    def delete_class(self, class_id: str) -> None:
        """
        Delete a class.

        Validates that the class has no subclasses, individuals, or property
        definitions referencing it as domain/range before deletion. Cleans up
        any orphaned relationships where the class is source or target.

        Args:
            class_id: The ID of the class to delete

        Raises:
            EntityNotFoundError: If the class does not exist
            OntologyError: If the class has subclasses, individuals, or is
                referenced as a domain/range by a property definition
        """
        cls = self._repository.get_class(class_id)
        if cls is None:
            raise EntityNotFoundError("Class", class_id)

        # Check for subclasses
        subclasses = self._repository.list_classes(parent_class_id=class_id, limit=None)
        if subclasses:
            raise OntologyError(
                f"Cannot delete class {class_id}: it has {len(subclasses)} subclass(es)"
            )

        # Check for individuals referencing this class
        individuals = self._repository.count_individuals(class_id=class_id)
        if individuals:
            by_dataset = self._by_dataset(
                lambda d: self._repository.count_individuals(class_id=class_id, dataset_id=d)
            )
            raise OntologyError(
                f"Cannot delete class {class_id}: it has {individuals} individual(s){by_dataset}"
            )

        # Check for property definitions referencing this class as domain/range.
        # The foreign keys would SET NULL those references silently; refuse
        # instead so the user decides what happens to the properties.
        referencing_count = self._repository.count_property_definitions_referencing_class(class_id)
        if referencing_count:
            raise OntologyError(
                f"Cannot delete class {class_id}: it is referenced as domain/range by "
                f"{referencing_count} property definition(s)"
            )

        # Find and delete all relationships where this class is source or target
        orphaned_relationships = self._repository.list_relationships(
            source_id=class_id, limit=None
        ) + self._repository.list_relationships(target_id=class_id, limit=None)

        for relationship in orphaned_relationships:
            self._repository.delete_relationship(relationship.id)
            failures = self._event_publisher.publish(
                RelationshipDeleted(
                    relationship_id=relationship.id,
                    source_id=relationship.source_id,
                    target_id=relationship.target_id,
                    property_definition_id=relationship.property_definition_id,
                    snapshot=entity_snapshot(relationship),
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for RelationshipDeleted"
                    " (relationship_id=%s): %s. Relationship is deleted but audit trail"
                    " may have gaps.",
                    relationship.id,
                    handler_names,
                )

        # Find and delete all attribute definitions belonging to this class
        orphaned_attribute_definitions = self._repository.list_attribute_definitions(
            class_id=class_id, limit=None
        )

        for attr_def in orphaned_attribute_definitions:
            self._repository.delete_attribute_definition(attr_def.id)
            failures = self._event_publisher.publish(
                AttributeDefinitionDeleted(
                    attribute_definition_id=attr_def.id,
                    class_id=attr_def.class_id,
                    identifier=attr_def.identifier,
                    title=attr_def.title,
                    snapshot=entity_snapshot(attr_def),
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for AttributeDefinitionDeleted"
                    " (attribute_definition_id=%s): %s. Attribute definition is deleted but"
                    " audit trail may have gaps.",
                    attr_def.id,
                    handler_names,
                )

        self._repository.delete_class(class_id)

        failures = self._event_publisher.publish(
            ClassDeleted(
                class_id=class_id,
                title=cls.title,
                snapshot=entity_snapshot(cls),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for ClassDeleted (class_id=%s): %s. "
                "Class is deleted but audit trail may have gaps.",
                class_id,
                handler_names,
            )

        failures = self._event_publisher.publish(
            GraphInvalidated(
                taxonomy_id=cls.taxonomy_id,
                reason="class_deleted",
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for GraphInvalidated: %s. "
                "Graph invalidation event may not be recorded in audit trail.",
                handler_names,
            )

    def move_class(self, class_id: str, new_parent_id: str | None) -> Class:
        """
        Move a class in the hierarchy to a new parent.

        Validates that:
        - The class exists
        - The new parent (if provided) exists and is in the same scheme
        - Moving to the new parent would not create a circular reference
          by traversing the ancestor chain of the new parent.

        Algorithm:
        1. Load the class; raise EntityNotFoundError if not found
        2. Guard against no-op: if new_parent_id == cls.parent_class_id, return unchanged
        3. If new_parent_id is None, the class becomes a root; proceed
        4. If new_parent_id == class_id, raise CircularReferenceError
        5. Load the new parent; raise EntityNotFoundError if not found
        6. Verify new parent is in the same scheme; raise ValueError if not
        7. Traverse ancestors of new_parent_id; if any ancestor equals class_id, raise
        CircularReferenceError
        8. Set the parent and save; publish ClassMoved and GraphInvalidated

        Args:
            class_id: The ID of the class to move
            new_parent_id: The ID of the new parent class, or None to make it a root

        Returns:
            The updated Class

        Raises:
            EntityNotFoundError: If the class, new parent, or any ancestor in the chain does not
            exist
            CircularReferenceError: If the move would create a circular reference
            ValueError: If new parent is in a different scheme
        """
        cls = self._repository.get_class(class_id)
        if cls is None:
            raise EntityNotFoundError("Class", class_id)

        # Guard against no-op updates
        if new_parent_id == cls.parent_class_id:
            return cls

        if new_parent_id is not None:
            # Check self-reference
            if new_parent_id == class_id:
                raise CircularReferenceError("Cannot set a class as its own parent")

            # Verify new parent exists and is in the same scheme
            new_parent = self._repository.get_class(new_parent_id)
            if new_parent is None:
                raise EntityNotFoundError("Class", new_parent_id)
            if new_parent.concept_scheme_id != cls.concept_scheme_id:
                raise ValueError(f"Parent class {new_parent_id} is not in the same scheme")

            # Traverse ancestor chain of new_parent_id looking for class_id
            current_id: str | None = new_parent_id
            while current_id is not None:
                ancestor = self._repository.get_class(current_id)
                if ancestor is None:
                    raise EntityNotFoundError(
                        "Class",
                        current_id,
                    )
                if ancestor.id == class_id:
                    raise CircularReferenceError("Move would create a circular reference")
                current_id = ancestor.parent_class_id

        # Safe to proceed
        old_parent_id = cls.parent_class_id

        if new_parent_id is None:
            cls.remove_subclass_of()
        else:
            cls.add_subclass_of(new_parent_id)

        cls = self._repository.save_class(cls)

        failures = self._event_publisher.publish(
            ClassMoved(
                class_id=class_id,
                old_parent_id=old_parent_id,
                new_parent_id=new_parent_id,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for ClassMoved (class_id=%s): %s. "
                "Class move is recorded but audit trail may have gaps.",
                class_id,
                handler_names,
            )

        failures = self._event_publisher.publish(
            GraphInvalidated(
                taxonomy_id=cls.taxonomy_id,
                reason="class_moved",
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for GraphInvalidated: %s. "
                "Graph invalidation event may not be recorded in audit trail.",
                handler_names,
            )

        return cls

    def move_class_to_scheme(self, class_id: str, target_scheme_id: str) -> Class:
        """
        Move a class to a different concept scheme within the same taxonomy.

        Validates that:
        - The class exists
        - The target concept scheme exists
        - Both the class and target scheme belong to the same taxonomy

        Args:
            class_id: The ID of the class to move
            target_scheme_id: The ID of the target concept scheme

        Returns:
            The updated Class

        Raises:
            EntityNotFoundError: If the class or target scheme does not exist
            ValueError: If the target scheme is in a different taxonomy than the class
        """
        cls = self._repository.get_class(class_id)
        if cls is None:
            raise EntityNotFoundError("Class", class_id)

        target_scheme = self._repository.get_concept_scheme(target_scheme_id)
        if target_scheme is None:
            raise EntityNotFoundError("ConceptScheme", target_scheme_id)

        if cls.taxonomy_id != target_scheme.taxonomy_id:
            raise ValueError(
                "Cannot move class to scheme in different taxonomy. Class taxonomy:"
                f" {cls.taxonomy_id}, target scheme taxonomy:"
                f" {target_scheme.taxonomy_id}"
            )

        # Capture old scheme ID before mutation
        old_scheme_id = cls.concept_scheme_id

        # Update the class's concept scheme
        cls.concept_scheme_id = target_scheme_id
        cls = self._repository.save_class(cls)

        # Emit event for audit trail and graph invalidation
        failures = self._event_publisher.publish(
            ClassUpdated(
                class_id=class_id,
                changed_fields=("concept_scheme_id",),
                old_values={"concept_scheme_id": old_scheme_id},
                new_values={"concept_scheme_id": target_scheme_id},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for ClassUpdated (class_id=%s): %s. "
                "Class moved but audit trail may have gaps.",
                class_id,
                handler_names,
            )

        return cls

    # Relationship operations

    def create_relationship(
        self,
        source_id: str,
        target_id: str,
        property_definition_id: str,
        source_run_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> Relationship:
        """
        Create a new typed relationship between two entities (Classes or Individuals).

        Validates that:
        - source_id != target_id (no self-loops)
        - Both source and target entities exist (can be Classes or Individuals)
        - The property definition exists
        - The ends fit its domain and range: an end of the class or a subclass
          of it, open where either is untyped (#1574; see
          domain.ontology.relationship_fit)
        - The relationship triple (source_id, target_id, property_definition_id) is unique

        Args:
            source_id: ID of the source entity (Class or Individual)
            target_id: ID of the target entity (Class or Individual)
            property_definition_id: ID of the property definition (relationship type)
            source_run_id: Optional ID of the pipeline run that produced this
                relationship, for provenance tracking
            attributes: Values carried on the edge, checked against the relationship
                type's attribute definitions (a missing required one takes its default)

        Returns:
            The created Relationship

        Raises:
            ValueError: If source_id == target_id, or an attribute is not allowed
                or not a JSON scalar
            DuplicateEntityError: If the relationship triple already exists
            EntityNotFoundError: If source, target, or property definition does not exist
            DomainRangeMismatchError: If an end doesn't fit the type's domain or range
        """
        if source_id == target_id:
            raise ValueError("A relationship cannot have the same source and target")

        # Validate property definition exists
        prop_def = self._repository.get_property_definition(property_definition_id)
        if prop_def is None:
            raise EntityNotFoundError("PropertyDefinition", property_definition_id)
        if prop_def.derived:
            raise DerivedTypeError(
                f"Relationship type {prop_def.identifier!r} is derived: its relationships"
                " are computed from other data, not created directly"
            )
        attributes = self._edge_attributes(prop_def, dict(attributes or {}))

        # Validate source entity exists (try Class first, then Individual)
        source_class = self._repository.get_class(source_id)
        taxonomy_id = None
        if source_class:
            taxonomy_id = source_class.taxonomy_id
            source_class_ids: tuple[str, ...] = (source_id,)
        else:
            source_individual = self._repository.get_individual(source_id)
            if source_individual:
                # Get taxonomy from first parent class
                individual_class = self._repository.get_class(source_individual.class_ids[0])
                if individual_class:
                    taxonomy_id = individual_class.taxonomy_id
                source_class_ids = tuple(source_individual.class_ids)
            else:
                raise EntityNotFoundError("Entity", source_id)

        # Validate target entity exists (try Class first, then Individual)
        target_class = self._repository.get_class(target_id)
        if target_class:
            target_class_ids: tuple[str, ...] = (target_id,)
        else:
            target_individual = self._repository.get_individual(target_id)
            if not target_individual:
                raise EntityNotFoundError("Entity", target_id)
            target_class_ids = tuple(target_individual.class_ids)

        misfit = RelationshipFit(self._repository).misfit(
            prop_def, source_class_ids, target_class_ids
        )
        if misfit is not None:
            raise DomainRangeMismatchError(prop_def.identifier, misfit)

        # Check if this relationship triple already exists
        existing_relationships = self._repository.list_relationships(
            source_id=source_id,
            target_id=target_id,
            property_id=property_definition_id,
            limit=None,
        )
        if existing_relationships:
            raise DuplicateEntityError(
                f"A relationship with triple (source_id={source_id},"
                f" target_id={target_id},"
                f" property_definition_id={property_definition_id}) already exists"
            )

        relationship_id = str(uuid4())
        relationship = Relationship(
            id=relationship_id,
            source_id=source_id,
            target_id=target_id,
            property_definition_id=property_definition_id,
            source_run_id=source_run_id,
            attributes=attributes,
        )
        relationship = self._repository.save_relationship(relationship)

        failures = self._event_publisher.publish(
            RelationshipCreated(
                relationship_id=relationship_id,
                source_id=source_id,
                target_id=target_id,
                property_definition_id=property_definition_id,
                attributes=dict(attributes),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for RelationshipCreated (relationship_id=%s):"
                " %s. Relationship is created but audit trail may have gaps.",
                relationship_id,
                handler_names,
            )

        # Only emit GraphInvalidated if we found a valid taxonomy
        if taxonomy_id:
            failures = self._event_publisher.publish(
                GraphInvalidated(
                    taxonomy_id=taxonomy_id,
                    reason="relationship_created",
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated: %s. "
                    "Graph invalidation event may not be recorded in audit trail.",
                    handler_names,
                )

        return relationship

    def update_relationship(self, relationship_id: str, attributes: dict[str, Any]) -> Relationship:
        """
        Replace a relationship's attributes; its ends and type can't change.

        Writes and emits RelationshipUpdated (with the old and new attributes,
        so the change can be reverted) only when the attributes differ.

        Args:
            relationship_id: The relationship
            attributes: The complete new attributes ({} clears them)

        Returns:
            The relationship as it now stands

        Raises:
            EntityNotFoundError: If the relationship or its property definition does not exist
            ValueError: If an attribute is not allowed or not a JSON scalar
        """
        relationship = self._repository.get_relationship(relationship_id)
        if relationship is None:
            raise EntityNotFoundError("Relationship", relationship_id)
        prop_def = self._repository.get_property_definition(relationship.property_definition_id)
        if prop_def is None:
            raise EntityNotFoundError("PropertyDefinition", relationship.property_definition_id)
        attributes = self._edge_attributes(prop_def, dict(attributes))
        old = dict(relationship.attributes)
        if same_attributes(old, attributes):
            return relationship

        relationship.attributes = attributes
        relationship = self._repository.save_relationship(relationship)
        failures = self._event_publisher.publish(
            RelationshipUpdated(
                relationship_id=relationship_id,
                changed_fields=("attributes",),
                old_values={"attributes": old},
                new_values={"attributes": dict(attributes)},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for RelationshipUpdated (relationship_id=%s):"
                " %s. Relationship is updated but audit trail may have gaps.",
                relationship_id,
                handler_names,
            )
        return relationship

    def reverse_relationships(self, property_definition_id: str) -> list[str]:
        """
        Swap the source and target of every relationship of a type, in place.

        Each keeps its id, type, attributes, provenance (source_run_id) and
        created_at, so reverting the run that made it still removes it. Each swap
        emits RelationshipUpdated with the old and new ends, which revert
        inverts. A pair running both ways (a -> b and b -> a) can't swap in
        place without colliding with itself, so one of the two is deleted, the
        other swapped, and the first re-made with the same id and values
        (RelationshipDeleted, then RelationshipCreated): revert removes it,
        swaps the other back, then restores it. Run it inside a transaction.

        Args:
            property_definition_id: The type whose relationships swap ends

        Returns:
            The ids of the relationships swapped
        """
        relationships = self._repository.list_relationships(
            property_id=property_definition_id, limit=None
        )
        by_ends = {(r.source_id, r.target_id): r for r in relationships}
        remade: list[Relationship] = []
        set_aside: set[str] = set()
        for relationship in relationships:
            if relationship.id in set_aside:
                continue  # its mirror swapped in place; it is re-made below
            mirror = by_ends.get((relationship.target_id, relationship.source_id))
            if mirror is not None:
                self.delete_relationship(mirror.id)
                set_aside.add(mirror.id)
                remade.append(mirror)
            self._swap_ends(relationship)
        for relationship in remade:
            swapped = replace(
                relationship, source_id=relationship.target_id, target_id=relationship.source_id
            )
            self._repository.save_relationship(swapped)
            self._publish_or_warn(
                RelationshipCreated(
                    relationship_id=swapped.id,
                    source_id=swapped.source_id,
                    target_id=swapped.target_id,
                    property_definition_id=swapped.property_definition_id,
                    attributes=dict(swapped.attributes),
                )
            )
        return [r.id for r in relationships]

    def _swap_ends(self, relationship: Relationship) -> None:
        old = {"source_id": relationship.source_id, "target_id": relationship.target_id}
        new = {"source_id": relationship.target_id, "target_id": relationship.source_id}
        self._repository.save_relationship(
            replace(
                relationship, source_id=relationship.target_id, target_id=relationship.source_id
            )
        )
        self._publish_or_warn(
            RelationshipUpdated(
                relationship_id=relationship.id,
                changed_fields=("source_id", "target_id"),
                old_values=old,
                new_values=new,
            )
        )

    def repoint_relationship(
        self,
        relationship_id: str,
        source_id: str | None = None,
        target_id: str | None = None,
    ) -> Relationship:
        """
        Move one or both ends of a relationship to other entities, in place: it
        keeps its id, type, attributes and provenance, so reverting the run that
        made it still removes it. Emits RelationshipUpdated with the old and new
        ends, which revert inverts. The caller checks that the new ends fit the
        type and that no relationship of the same triple is there already.

        Raises:
            EntityNotFoundError: If the relationship does not exist
        """
        relationship = self._repository.get_relationship(relationship_id)
        if relationship is None:
            raise EntityNotFoundError("Relationship", relationship_id)
        new: dict[str, str] = {
            "source_id": source_id or relationship.source_id,
            "target_id": target_id or relationship.target_id,
        }
        old: dict[str, str] = {
            "source_id": relationship.source_id,
            "target_id": relationship.target_id,
        }
        changed = tuple(name for name in new if new[name] != old[name])
        if not changed:
            return relationship
        saved = self._repository.save_relationship(
            replace(relationship, source_id=new["source_id"], target_id=new["target_id"])
        )
        self._publish_or_warn(
            RelationshipUpdated(
                relationship_id=relationship_id,
                changed_fields=changed,
                old_values={name: old[name] for name in changed},
                new_values={name: new[name] for name in changed},
            )
        )
        return saved

    def _publish_or_warn(self, event: Any) -> None:
        failures = self._event_publisher.publish(event)
        if failures:
            _logger.warning(
                "Event handlers failed for %s: %s; the audit trail may have gaps.",
                type(event).__name__,
                ", ".join(name for name, _ in failures),
            )

    def _check_identifier_free(self, identifier: str) -> None:
        """
        A new identifier for a taxonomy, scheme, class or relationship type: not
        blank, and no entity of the shared namespace has it.

        Raises:
            ValueError: If it is blank
            IdentifierConflictError: If an entity already has it
        """
        if not identifier.strip():
            raise ValueError("Identifier cannot be empty")
        if (
            self._repository.get_by_identifier(identifier) is not None
            or self._repository.get_property_definition_by_identifier(identifier) is not None
        ):
            raise IdentifierConflictError(identifier)

    def check_relationship_attributes(
        self, property_identifier: str, attributes: dict[str, Any]
    ) -> None:
        """
        Refuse attributes the named relationship type does not allow, before anything
        is created (a type that does not exist yet allows none).

        Raises:
            ValueError: If the type does not exist, or an attribute is not allowed
                or not a JSON scalar
        """
        prop_def = self._repository.get_property_definition_by_identifier(property_identifier)
        if prop_def is None:
            raise ValueError(
                f"Relationship type {property_identifier!r} does not exist yet, so it allows"
                " no attributes"
            )
        self._edge_attributes(prop_def, dict(attributes))

    def _edge_attributes(
        self, prop_def: PropertyDefinition, attributes: dict[str, Any]
    ) -> dict[str, Any]:
        """A relationship's attributes, checked against its type's edge attributes."""
        definitions = self._repository.list_attribute_definitions(
            property_definition_id=prop_def.id, limit=None
        )
        return edge_attribute_values(prop_def.identifier, definitions, attributes)

    def get_relationship(self, relationship_id: str) -> Relationship:
        """
        Retrieve a relationship by ID.

        Args:
            relationship_id: The ID of the relationship

        Returns:
            The Relationship

        Raises:
            EntityNotFoundError: If the relationship does not exist
        """
        relationship = self._repository.get_relationship(relationship_id)
        if relationship is None:
            raise EntityNotFoundError("Relationship", relationship_id)
        return relationship

    def list_relationships(
        self,
        source_id: str | None = None,
        target_id: str | None = None,
        property_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: str | None = None,
        dataset_id: str | None = None,
    ) -> list[Relationship]:
        """
        Retrieve relationships with optional filtering, pagination, sorting, and text search.

        Args:
            source_id: Optional source entity ID to filter by
            target_id: Optional target entity ID to filter by
            property_id: Optional property definition ID to filter by (relationship type)
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (created_at); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive text matched against the source title, target title,
                or property definition title/identifier
            dataset_id: Optional dataset to filter by (the source individual's)

        Returns:
            List of Relationship entities
        """
        return self._repository.list_relationships(
            source_id=source_id,
            target_id=target_id,
            property_id=property_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=query,
            dataset_id=dataset_id,
        )

    def count_relationships(
        self,
        source_id: str | None = None,
        target_id: str | None = None,
        property_id: str | None = None,
        query: str | None = None,
        dataset_id: str | None = None,
    ) -> int:
        """
        Count relationships, optionally filtered by source, target, property, or text.

        Args:
            source_id: Optional source entity ID to filter by
            target_id: Optional target entity ID to filter by
            property_id: Optional property definition ID to filter by (relationship type)
            query: Case-insensitive text matched against the source title, target title,
                or property definition title/identifier
            dataset_id: Optional dataset to filter by (the source individual's)

        Returns:
            Total count of relationships
        """
        return self._repository.count_relationships(
            source_id=source_id,
            target_id=target_id,
            property_id=property_id,
            query=query,
            dataset_id=dataset_id,
        )

    def delete_relationship(self, relationship_id: str) -> None:
        """
        Delete a relationship.

        Args:
            relationship_id: The ID of the relationship to delete

        Raises:
            EntityNotFoundError: If the relationship does not exist
        """
        relationship = self._repository.get_relationship(relationship_id)
        if relationship is None:
            raise EntityNotFoundError("Relationship", relationship_id)

        self._repository.delete_relationship(relationship_id)

        failures = self._event_publisher.publish(
            RelationshipDeleted(
                relationship_id=relationship_id,
                source_id=relationship.source_id,
                target_id=relationship.target_id,
                property_definition_id=relationship.property_definition_id,
                snapshot=entity_snapshot(relationship),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for RelationshipDeleted (relationship_id=%s):"
                " %s. Relationship is deleted but audit trail may have gaps.",
                relationship_id,
                handler_names,
            )

        # Determine which taxonomy this relationship belonged to (for graph invalidation)
        # Try source: first as a Class, then as an Individual (get its class then taxonomy)
        taxonomy_id = None

        # Try source as a Class
        source_class = self._repository.get_class(relationship.source_id)
        if source_class:
            taxonomy_id = source_class.taxonomy_id
        else:
            # Try source as an Individual - resolve its parent class to find taxonomy
            source_individual = self._repository.get_individual(relationship.source_id)
            if source_individual and source_individual.class_ids:
                individual_class = self._repository.get_class(source_individual.class_ids[0])
                if individual_class:
                    taxonomy_id = individual_class.taxonomy_id

        # If source didn't yield taxonomy, try target the same way
        if not taxonomy_id:
            target_class = self._repository.get_class(relationship.target_id)
            if target_class:
                taxonomy_id = target_class.taxonomy_id
            else:
                # Try target as an Individual - resolve its parent class to find taxonomy
                target_individual = self._repository.get_individual(relationship.target_id)
                if target_individual and target_individual.class_ids:
                    individual_class = self._repository.get_class(target_individual.class_ids[0])
                    if individual_class:
                        taxonomy_id = individual_class.taxonomy_id

        # Only emit GraphInvalidated if we found a valid taxonomy
        if taxonomy_id:
            failures = self._event_publisher.publish(
                GraphInvalidated(
                    taxonomy_id=taxonomy_id,
                    reason="relationship_deleted",
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated: %s. "
                    "Graph invalidation event may not be recorded in audit trail.",
                    handler_names,
                )
        else:
            _logger.warning(
                "Could not determine taxonomy for relationship deletion"
                " (relationship_id=%s): source_id=%s and target_id=%s could not be"
                " resolved. Graph cache may be stale. Consider investigating deleted"
                " classes or individuals.",
                relationship_id,
                relationship.source_id,
                relationship.target_id,
            )

    # PropertyDefinition operations

    # ------------------------------------------------------------ predicates

    def list_predicates(self, taxonomy_id: str) -> list[Predicate]:
        """
        The taxonomy's predicate catalog, by identifier.

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
        """
        if self._repository.get_taxonomy(taxonomy_id) is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)
        return self._repository.list_predicates(taxonomy_id)

    def get_predicate(self, predicate_id: str) -> Predicate:
        """
        A predicate by ID.

        Raises:
            EntityNotFoundError: If there's none
        """
        predicate = self._repository.get_predicate(predicate_id)
        if predicate is None:
            raise EntityNotFoundError("Predicate", predicate_id)
        return predicate

    def create_predicate(
        self,
        taxonomy_id: str,
        identifier: str,
        title: str | None = None,
        description: str | None = None,
        external_references: list[ExternalReference] | None = None,
        inverse: str | None = None,
        transitive: bool = False,
        symmetric: bool = False,
        reflexive: bool = False,
        functional: bool = False,
    ) -> Predicate:
        """
        Add a predicate to the taxonomy's catalog.

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
            DuplicateEntityError: If the taxonomy already has the predicate
            ValueError: If the identifier or inverse isn't a predicate verb
        """
        if self._repository.get_taxonomy(taxonomy_id) is None:
            raise EntityNotFoundError("Taxonomy", taxonomy_id)
        now = datetime.now(timezone.utc)
        predicate = Predicate(
            id=str(uuid4()),
            taxonomy_id=taxonomy_id,
            identifier=identifier,
            title=title or "",
            description=description,
            inverse=inverse,
            transitive=bool(transitive),
            symmetric=bool(symmetric),
            reflexive=bool(reflexive),
            functional=bool(functional),
            external_references=list(external_references or []),
            created_at=now,
            last_modified=now,
        )
        if self._repository.get_predicate_by_identifier(taxonomy_id, predicate.identifier):
            raise DuplicateEntityError(
                f"Taxonomy {taxonomy_id} already has the predicate {predicate.identifier!r}"
            )
        predicate = self._repository.save_predicate(predicate)
        self._publish_or_warn(
            PredicateCreated(
                predicate_id=predicate.id,
                taxonomy_id=taxonomy_id,
                identifier=predicate.identifier,
            )
        )
        return predicate

    def update_predicate(
        self,
        predicate_id: str,
        title: str | None = None,
        description: str | None = None,
        external_references: list[ExternalReference] | None = None,
        inverse: str | None = None,
        transitive: bool | None = None,
        symmetric: bool | None = None,
        reflexive: bool | None = None,
        functional: bool | None = None,
        identifier: str | None = None,
    ) -> Predicate:
        """
        Change a predicate's identifier, title, description, inverse,
        characteristics or references (None: unchanged; an empty description or
        inverse clears it).

        A new identifier is checked as a create checks it: a verb the taxonomy's
        catalog doesn't have yet. Relationship types point at the predicate by
        id, so they keep it and read the new verb (a bundle rename, #1893).

        Raises:
            EntityNotFoundError: If there's no such predicate
            DuplicateEntityError: If the taxonomy already has the new identifier
            ValueError: If the identifier or inverse isn't a predicate verb
        """
        predicate = self.get_predicate(predicate_id)
        before = _predicate_event_values(predicate)
        if identifier is not None:
            identifier = validate_predicate_identifier(identifier)
            if identifier != predicate.identifier:
                if self._repository.get_predicate_by_identifier(predicate.taxonomy_id, identifier):
                    raise DuplicateEntityError(
                        f"Taxonomy {predicate.taxonomy_id} already has the predicate {identifier!r}"
                    )
                predicate.identifier = identifier
        if title is not None and title.strip():
            predicate.title = title
        if description is not None:
            predicate.description = description or None
        if inverse is not None:
            predicate.inverse = validate_predicate_identifier(inverse) if inverse.strip() else None
        flags = dict(zip(PREDICATE_CHARACTERISTICS, (transitive, symmetric, reflexive, functional)))
        for name, value in flags.items():
            if value is not None:
                setattr(predicate, name, bool(value))
        if external_references is not None:
            predicate.external_references = list(external_references)
        after = _predicate_event_values(predicate)
        changed = tuple(name for name in before if before[name] != after[name])
        if not changed:
            return predicate
        predicate.last_modified = datetime.now(timezone.utc)
        predicate = self._repository.save_predicate(predicate)
        self._publish_or_warn(
            PredicateUpdated(
                predicate_id=predicate.id,
                changed_fields=changed,
                old_values={name: before[name] for name in changed},
                new_values={name: after[name] for name in changed},
            )
        )
        return predicate

    def delete_predicate(self, predicate_id: str) -> None:
        """
        Remove a predicate from its taxonomy's catalog.

        Raises:
            EntityNotFoundError: If there's no such predicate
            EntityInUseError: If a relationship type still uses it (move them to
                another predicate first)
        """
        predicate = self.get_predicate(predicate_id)
        users = [
            p.identifier
            for p in self._repository.list_property_definitions(
                taxonomy_id=predicate.taxonomy_id, limit=None
            )
            if p.predicate_id == predicate_id
        ]
        if users:
            raise EntityInUseError(
                f"Predicate {predicate.identifier!r} is used by {len(users)} relationship"
                f" type(s): {', '.join(sorted(users)[:5])}"
            )
        self._repository.delete_predicate(predicate_id)
        self._publish_or_warn(
            PredicateDeleted(
                predicate_id=predicate_id,
                taxonomy_id=predicate.taxonomy_id,
                identifier=predicate.identifier,
                snapshot=entity_snapshot(predicate),
            )
        )

    def relationship_types_using(self, predicate_id: str) -> list[PropertyDefinition]:
        """The relationship types whose predicate this is."""
        predicate = self.get_predicate(predicate_id)
        return [
            p
            for p in self._repository.list_property_definitions(
                taxonomy_id=predicate.taxonomy_id, limit=None
            )
            if p.predicate_id == predicate_id
        ]

    def _type_taxonomy(
        self,
        domain_class_id: str | None,
        range_class_id: str | None,
        current: Predicate | None,
        fallback: str | None,
    ) -> str | None:
        """
        The taxonomy whose catalog a relationship type's predicate comes from: its
        domain class's, else its range class's, else its current predicate's, else
        the fallback (the proposal's or pipeline's taxonomy).
        """
        for class_id in (domain_class_id, range_class_id):
            cls = self._repository.get_class(class_id) if class_id else None
            if cls is not None and cls.taxonomy_id:
                return cls.taxonomy_id
        if current is not None:
            return current.taxonomy_id
        return fallback

    def _resolve_predicate(
        self, identifier: str, taxonomy_id: str | None, create_missing: bool
    ) -> Predicate:
        """
        The taxonomy's predicate with this identifier. Context Studio's own
        editors (create_missing) add one that's missing; anyone else must use a
        predicate the catalog already has.

        Raises:
            ValueError: If there's no taxonomy to look in, or the identifier isn't
                a predicate verb
            ValueError: Also if the catalog lacks it and create_missing is off
        """
        if taxonomy_id is None:
            raise ValueError(
                f"The predicate {identifier!r} needs a taxonomy: give the relationship type"
                " a domain or range class"
            )
        found = self._repository.get_predicate_by_identifier(taxonomy_id, identifier.strip())
        if found is not None:
            return found
        if not create_missing:
            raise ValueError(
                f"predicate {identifier.strip()!r} isn't in taxonomy {taxonomy_id}'s predicate"
                " catalog; add it first"
            )
        return self.create_predicate(taxonomy_id, identifier)

    def _property_definition_with_title(
        self, title: str, exclude_id: str | None = None
    ) -> PropertyDefinition | None:
        """
        Return a property definition whose title exactly equals ``title``, if any.

        Narrows with the repository's "title or identifier contains" text query,
        then compares exactly, so the check stays cheap as the table grows.
        """
        for prop in self._repository.list_property_definitions(query=title, limit=None):
            if prop.title == title and prop.id != exclude_id:
                return prop
        return None

    def create_property_definition(
        self,
        identifier: str,
        title: str,
        description: str | None = None,
        canonical_predicate: str | None = None,
        domain_class_id: str | None = None,
        range_class_id: str | None = None,
        external_references: list[ExternalReference] | None = None,
        source_run_id: str | None = None,
        derived: bool = False,
        taxonomy_id: str | None = None,
        create_missing_predicate: bool = False,
        min_per_source: int = 0,
        max_per_source: int | None = None,
        max_per_target: int | None = None,
        hierarchy: bool = False,
        symmetric: bool = False,
    ) -> PropertyDefinition:
        """
        Create a new property definition (relationship type), with its structure
        (cardinality, hierarchy, symmetric; see PropertyDefinition), which must
        be well formed.

        A derived one (see PropertyDefinition.derived) gets no relationships
        created directly.

        Validates that:
        - The identifier is unique across all property definitions
        - The title is unique across all property definitions
        - domain_class_id/range_class_id, if provided, reference existing classes

        Args:
            identifier: Machine-readable identifier for the property
            title: Display name for the property
            description: Optional longer description
            canonical_predicate: Optional bare canonical relation verb (e.g.
                "navigates-to") the property represents — the form predicate
                grounding clamps to
            domain_class_id: Optional ID of the Class this property's source must
                belong to (rdfs:domain)
            range_class_id: Optional ID of the Class this property's target must
                belong to (rdfs:range)
            external_references: Optional list of references to external knowledge bases
            source_run_id: Optional ID of the pipeline run that produced this
                property definition, for provenance tracking
            taxonomy_id: The taxonomy to find the predicate in when the type has
                neither a domain nor a range class
            create_missing_predicate: Add the predicate to the taxonomy's catalog
                when it's missing (Context Studio's own editors); otherwise a
                predicate the catalog lacks is refused

        Returns:
            The created PropertyDefinition

        Raises:
            DuplicateEntityError: If a property with this identifier or title already exists
            EntityNotFoundError: If domain_class_id or range_class_id does not reference
                an existing Class
            ValueError: If identifier or title is empty, or the predicate isn't in the
                taxonomy's catalog (and create_missing_predicate is off)
        """
        if not identifier or not identifier.strip():
            raise ValueError("Identifier cannot be empty")
        if not title or not title.strip():
            raise ValueError("Title cannot be empty")

        # Check for duplicate identifier and title with targeted lookups rather than
        # listing every property definition (which made bulk imports quadratic).
        if self._repository.get_property_definition_by_identifier(identifier) is not None:
            raise DuplicateEntityError(
                f"PropertyDefinition with identifier '{identifier}' already exists"
            )
        if self._property_definition_with_title(title) is not None:
            raise DuplicateEntityError(f"PropertyDefinition with title '{title}' already exists")

        if domain_class_id is not None and self._repository.get_class(domain_class_id) is None:
            raise EntityNotFoundError("Class", domain_class_id)
        if range_class_id is not None and self._repository.get_class(range_class_id) is None:
            raise EntityNotFoundError("Class", range_class_id)

        predicate = None
        if canonical_predicate:
            taxonomy = self._type_taxonomy(domain_class_id, range_class_id, None, taxonomy_id)
            predicate = self._resolve_predicate(
                canonical_predicate, taxonomy, create_missing_predicate
            )

        property_id = str(uuid4())
        now = datetime.now(timezone.utc)
        prop_def = PropertyDefinition(
            id=property_id,
            identifier=identifier,
            title=title,
            description=description,
            canonical_predicate=predicate.identifier if predicate else None,
            predicate_id=predicate.id if predicate else None,
            domain_class_id=domain_class_id,
            range_class_id=range_class_id,
            external_references=external_references or [],
            created_at=now,
            last_modified=now,
            source_run_id=source_run_id,
            derived=bool(derived),
            min_per_source=min_per_source,
            max_per_source=max_per_source,
            max_per_target=max_per_target,
            hierarchy=bool(hierarchy),
            symmetric=bool(symmetric),
        )
        _check_structure(prop_def)
        prop_def = self._repository.save_property_definition(prop_def)
        self._sync_vector_index(prop_def.id, prop_def.title, prop_def.description)

        failures = self._event_publisher.publish(
            PropertyDefinitionCreated(
                property_id=property_id,
                identifier=identifier,
                title=title,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for PropertyDefinitionCreated (property_id=%s):"
                " %s. Property definition is created but audit trail may have gaps.",
                property_id,
                handler_names,
            )

        return prop_def

    def get_property_definition(self, property_id: str) -> PropertyDefinition:
        """
        Retrieve a property definition by ID.

        Args:
            property_id: The ID of the property definition

        Returns:
            The PropertyDefinition

        Raises:
            EntityNotFoundError: If the property does not exist
        """
        prop_def = self._repository.get_property_definition(property_id)
        if prop_def is None:
            raise EntityNotFoundError("PropertyDefinition", property_id)
        return prop_def

    def get_or_create_property_definition_by_identifier(
        self,
        identifier: str,
        title: str | None = None,
        description: str | None = None,
        domain_class_id: str | None = None,
        range_class_id: str | None = None,
        external_references: list[ExternalReference] | None = None,
    ) -> PropertyDefinition:
        """
        Get an existing property definition by identifier, or create it if not found.

        This method provides idempotent creation: if a property definition with this
        identifier already exists, it is returned; otherwise a new one is created with
        the provided title and description.

        Args:
            identifier: Machine-readable identifier to lookup/create
            title: Display name for the property (required if creating new)
            description: Optional longer description (for creation only)
            domain_class_id: Optional ID of the Class this property's source must
                belong to (for creation only)
            range_class_id: Optional ID of the Class this property's target must
                belong to (for creation only)
            external_references: Optional list of references to external knowledge
                bases (for creation only)

        Returns:
            The PropertyDefinition (either existing or newly created)

        Raises:
            ValueError: If identifier is empty, or if creating and title is empty
            DuplicateEntityError: If a property with this identifier exists but title
                conflicts with an existing different property (title uniqueness constraint)

        Note:
            Atomicity relies on the repository implementation providing transaction
            semantics. If the caller operation fails after this method returns,
            the caller is responsible for cleanup or explicit rollback.
        """
        if not identifier or not identifier.strip():
            raise ValueError("Identifier cannot be empty")

        # Check if property definition already exists by identifier
        existing = self._repository.get_property_definition_by_identifier(identifier)
        if existing:
            return existing

        # Create new property definition with provided title
        if not title or not title.strip():
            raise ValueError("Title cannot be empty when creating a new property definition")

        return self.create_property_definition(
            identifier=identifier,
            title=title,
            description=description,
            domain_class_id=domain_class_id,
            range_class_id=range_class_id,
            external_references=external_references,
        )

    def list_property_definitions(
        self,
        is_relevant: bool | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: str | None = None,
        ids: list[str] | None = None,
        domain_class_id: str | None = None,
    ) -> list[PropertyDefinition]:
        """
        Retrieve property definitions with optional filtering, pagination, sorting, and text search.

        Args:
            is_relevant: Optional filter for relevant property definitions
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of property definition IDs to restrict results to
            domain_class_id: Optional class ID the property's domain must equal

        Returns:
            List of PropertyDefinition entities
        """
        return self._repository.list_property_definitions(
            is_relevant=is_relevant,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=query,
            ids=ids,
            domain_class_id=domain_class_id,
        )

    def count_property_definitions(
        self,
        is_relevant: bool | None = None,
        query: str | None = None,
        ids: list[str] | None = None,
        domain_class_id: str | None = None,
    ) -> int:
        """
        Count property definitions, optionally filtered by relevance, text search, ids or domain.

        Args:
            is_relevant: Optional filter for relevant property definitions
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of property definition IDs to restrict the count to
            domain_class_id: Optional class ID the property's domain must equal

        Returns:
            Total count of property definitions
        """
        return self._repository.count_property_definitions(
            is_relevant=is_relevant, query=query, ids=ids, domain_class_id=domain_class_id
        )

    def update_property_definition(
        self,
        property_id: str,
        title: str | None = None,
        description: str | None = None,
        canonical_predicate: str | None = None,
        update_canonical_predicate: bool = False,
        is_relevant: bool | None = None,
        update_is_relevant: bool = False,
        domain_class_id: str | None = None,
        range_class_id: str | None = None,
        update_domain_class_id: bool = False,
        update_range_class_id: bool = False,
        external_references: list[ExternalReference] | None = None,
        identifier: str | None = None,
        derived: bool | None = None,
        taxonomy_id: str | None = None,
        create_missing_predicate: bool = False,
        structure: dict[str, Any] | None = None,
    ) -> PropertyDefinition:
        """
        Update a property definition's identifier, wording, predicate, relevance,
        domain/range, references or derived flag (None: unchanged), and the
        structure fields `structure` names (STRUCTURE_FIELDS; a max of None
        clears it). The result must be well formed.

        The predicate is looked up again (by identifier) when it or the type's
        domain or range changes, in the taxonomy they give (see
        create_property_definition, whose taxonomy_id and
        create_missing_predicate it shares). A type's predicate can't be cleared.

        Relationships typed by the property keep pointing at it whatever changes,
        so a rename, reversal or retarget of an in-use relationship type keeps its
        relationships.

        Args:
            property_id: The property definition ID
            title: New title (optional)
            description: New description (optional)
            canonical_predicate: New bare canonical relation verb, or ``None`` to
                clear it; only applied when ``update_canonical_predicate=True`` —
                passing ``canonical_predicate=None`` alone has no effect
            update_canonical_predicate: Set to True to apply the
                ``canonical_predicate`` value (including clearing it to ``None``);
                defaults to False so callers that do not intend to change it are
                unaffected
            is_relevant: New relevance flag (optional); only applied when
                ``update_is_relevant=True`` — passing ``is_relevant=False``
                alone has no effect
            update_is_relevant: Set to True to apply the ``is_relevant`` value;
                defaults to False so callers that do not intend to change
                relevance are unaffected
            domain_class_id: New domain Class ID, or ``None`` to clear it; only
                applied when ``update_domain_class_id=True`` — passing
                ``domain_class_id=None`` alone has no effect
            range_class_id: New range Class ID, or ``None`` to clear it; only
                applied when ``update_range_class_id=True`` — passing
                ``range_class_id=None`` alone has no effect
            update_domain_class_id: Set to True to apply the ``domain_class_id``
                value (including clearing it to ``None``); defaults to False so
                callers that do not intend to change it are unaffected
            update_range_class_id: Set to True to apply the ``range_class_id``
                value (including clearing it to ``None``); defaults to False so
                callers that do not intend to change it are unaffected
            external_references: New list of external references, replacing the
                existing list wholesale (optional)
            identifier: New identifier slug (optional); it must be unused by any
                other ontology entity

        Returns:
            The updated PropertyDefinition

        Raises:
            EntityNotFoundError: If the property does not exist, or if
                domain_class_id/range_class_id does not reference an existing Class
            DuplicateEntityError: If the new title already exists
            IdentifierConflictError: If another entity already has the new identifier
            ValueError: If the new title is empty or the new identifier is not a valid slug
        """
        prop_def = self._repository.get_property_definition(property_id)
        if prop_def is None:
            raise EntityNotFoundError("PropertyDefinition", property_id)
        before = _property_event_values(prop_def)

        title_changed = title is not None and title != prop_def.title
        desc_changed = description is not None and description != prop_def.description

        if identifier is not None and identifier != prop_def.identifier:
            identifier = validate_identifier(identifier)
            holder = self._repository.get_property_definition_by_identifier(identifier)
            if (holder is not None and holder.id != property_id) or (
                self._repository.get_by_identifier(identifier) is not None
            ):
                raise IdentifierConflictError(identifier)
            prop_def.identifier = identifier

        # Check if new title is unique
        if title_changed:
            if not title or not title.strip():
                raise ValueError("Title cannot be empty")
            if self._property_definition_with_title(title, exclude_id=property_id) is not None:
                raise DuplicateEntityError(
                    f"PropertyDefinition with title '{title}' already exists"
                )
            prop_def.title = title

        if desc_changed:
            prop_def.description = description

        wanted_predicate = prop_def.canonical_predicate
        if update_canonical_predicate:
            if not canonical_predicate and prop_def.predicate_id is not None:
                raise ValueError("A relationship type's predicate can't be cleared")
            wanted_predicate = canonical_predicate or None

        if update_is_relevant:
            prop_def.is_relevant = is_relevant

        if update_domain_class_id:
            if domain_class_id is not None and self._repository.get_class(domain_class_id) is None:
                raise EntityNotFoundError("Class", domain_class_id)
            prop_def.domain_class_id = domain_class_id

        if update_range_class_id:
            if range_class_id is not None and self._repository.get_class(range_class_id) is None:
                raise EntityNotFoundError("Class", range_class_id)
            prop_def.range_class_id = range_class_id

        if external_references is not None:
            prop_def.external_references = external_references

        if derived is not None:
            prop_def.derived = bool(derived)

        unknown = sorted(set(structure or {}) - set(STRUCTURE_FIELDS))
        if unknown:
            raise ValueError(f"Not structure fields of a relationship type: {unknown}")
        for name, value in (structure or {}).items():
            setattr(prop_def, name, value)
        if structure or update_domain_class_id or update_range_class_id:
            _check_structure(prop_def)

        retyped = update_canonical_predicate or update_domain_class_id or update_range_class_id
        if wanted_predicate and retyped:
            current = (
                self._repository.get_predicate(prop_def.predicate_id)
                if prop_def.predicate_id
                else None
            )
            taxonomy = self._type_taxonomy(
                prop_def.domain_class_id, prop_def.range_class_id, current, taxonomy_id
            )
            if current is None or (current.identifier, current.taxonomy_id) != (
                wanted_predicate,
                taxonomy,
            ):
                predicate = self._resolve_predicate(
                    wanted_predicate, taxonomy, create_missing_predicate
                )
                prop_def.predicate_id = predicate.id
                prop_def.canonical_predicate = predicate.identifier

        after = _property_event_values(prop_def)
        changed_fields = tuple(name for name in before if before[name] != after[name])
        if not changed_fields:
            return prop_def

        prop_def.last_modified = datetime.now(timezone.utc)
        prop_def = self._repository.save_property_definition(prop_def)
        # Only re-embed when the embedded text actually changed; updating just
        # is_relevant must not trigger a needless title+description re-embed.
        if title_changed or desc_changed:
            self._sync_vector_index(prop_def.id, prop_def.title, prop_def.description)

        failures = self._event_publisher.publish(
            PropertyDefinitionUpdated(
                property_id=property_id,
                changed_fields=changed_fields,
                old_values={name: before[name] for name in changed_fields},
                new_values={name: after[name] for name in changed_fields},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for PropertyDefinitionUpdated (property_id=%s):"
                " %s. Property definition is updated but audit trail may have gaps.",
                property_id,
                handler_names,
            )

        return prop_def

    def delete_property_definition(self, property_id: str) -> None:
        """
        Delete a property definition.

        Args:
            property_id: The property definition ID

        Raises:
            EntityNotFoundError: If the property does not exist
            EntityInUseError: If the property is in use by relationships
        """
        prop_def = self._repository.get_property_definition(property_id)
        if prop_def is None:
            raise EntityNotFoundError("PropertyDefinition", property_id)

        # Check if property is in use
        relationships = self._repository.list_relationships(property_id=property_id, limit=None)
        if relationships:
            by_dataset = self._by_dataset(
                lambda d: self._repository.count_relationships(
                    property_id=property_id, dataset_id=d
                )
            )
            raise EntityInUseError(
                f"PropertyDefinition '{property_id}' is in use by {len(relationships)}"
                f" relationship(s){by_dataset}"
            )

        # Its edge attributes go first, each with its event, so a revert restores them.
        for attr_def in self._repository.list_attribute_definitions(
            property_definition_id=property_id, limit=None
        ):
            self._repository.delete_attribute_definition(attr_def.id)
            self._publish_or_warn(
                AttributeDefinitionDeleted(
                    attribute_definition_id=attr_def.id,
                    class_id=None,
                    identifier=attr_def.identifier,
                    title=attr_def.title,
                    snapshot=entity_snapshot(attr_def),
                )
            )

        self._repository.delete_property_definition(property_id)

        failures = self._event_publisher.publish(
            PropertyDefinitionDeleted(
                property_id=property_id,
                identifier=prop_def.identifier,
                title=prop_def.title,
                snapshot=entity_snapshot(prop_def),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for PropertyDefinitionDeleted (property_id=%s):"
                " %s. Property definition is deleted but audit trail may have gaps.",
                property_id,
                handler_names,
            )

    def update_concept_scheme(
        self,
        concept_scheme_id: str,
        title: str | None = None,
        description: str | None = None,
        color: str | None = None,
        taxonomy_id: str | None = None,
    ) -> ConceptScheme:
        """
        Update a concept scheme's title, description, color, and/or parent taxonomy.

        Identifier is immutable post-create and cannot be updated.

        Args:
            concept_scheme_id: The concept scheme ID
            title: New title (optional)
            description: New description (optional)
            color: New hex color string (optional)
            taxonomy_id: Move scheme to this taxonomy ID (optional)

        Returns:
            The updated ConceptScheme

        Raises:
            EntityNotFoundError: If the concept scheme or target taxonomy does not exist
            DuplicateEntityError: If the title already exists in the target taxonomy
            ValueError: If the title is empty or color is invalid
            DatasetMismatchError: If it moves to another taxonomy while its classes
                have individuals (the repository refuses it)
        """
        scheme = self._repository.get_concept_scheme(concept_scheme_id)
        if scheme is None:
            raise EntityNotFoundError("ConceptScheme", concept_scheme_id)

        original_taxonomy_id = scheme.taxonomy_id
        old_values: dict[str, str | None] = {
            "title": scheme.title,
            "description": scheme.description,
            "color": scheme.color,
            "taxonomy_id": scheme.taxonomy_id,
        }

        # Resolve the effective taxonomy for uniqueness checks
        effective_taxonomy_id = taxonomy_id if taxonomy_id is not None else scheme.taxonomy_id

        # Validate target taxonomy exists before any mutation
        if taxonomy_id is not None and taxonomy_id != scheme.taxonomy_id:
            target_taxonomy = self._repository.get_taxonomy(taxonomy_id)
            if target_taxonomy is None:
                raise EntityNotFoundError("Taxonomy", taxonomy_id)
            scheme.taxonomy_id = taxonomy_id

        # Check if new title is unique within the effective taxonomy
        if title is not None and title != scheme.title:
            if not title or not title.strip():
                raise ValueError("Title cannot be empty")
            existing_schemes = self._repository.list_concept_schemes(
                taxonomy_id=effective_taxonomy_id, limit=None
            )
            if any(s.id != concept_scheme_id and s.title == title for s in existing_schemes):
                raise DuplicateEntityError(
                    f"ConceptScheme with title '{title}' already exists in this taxonomy"
                )
            scheme.title = title
        elif taxonomy_id is not None and taxonomy_id != original_taxonomy_id:
            # Moving without changing title — verify existing title is unique in target taxonomy
            existing_schemes = self._repository.list_concept_schemes(
                taxonomy_id=taxonomy_id, limit=None
            )
            if any(s.id != concept_scheme_id and s.title == scheme.title for s in existing_schemes):
                raise DuplicateEntityError(
                    f"ConceptScheme with title '{scheme.title}' already exists in this taxonomy"
                )

        if description is not None:
            scheme.description = description

        if color is not None:
            scheme.color = validate_hex_color(color)

        current_values: dict[str, str | None] = {
            "title": scheme.title,
            "description": scheme.description,
            "color": scheme.color,
            "taxonomy_id": scheme.taxonomy_id,
        }
        if all(current_values[f] == old_values[f] for f in old_values):
            return scheme

        scheme.last_modified = datetime.now(timezone.utc)
        scheme = self._repository.save_concept_scheme(scheme)

        # Record what the repository actually stored, so the change history never
        # claims a change (such as a move it does not persist) that did not happen.
        saved_values: dict[str, str | None] = {
            "title": scheme.title,
            "description": scheme.description,
            "color": scheme.color,
            "taxonomy_id": scheme.taxonomy_id,
        }
        changed = tuple(f for f in old_values if saved_values[f] != old_values[f])
        if not changed:
            return scheme

        failures = self._event_publisher.publish(
            SchemeUpdated(
                concept_scheme_id=concept_scheme_id,
                taxonomy_id=scheme.taxonomy_id,
                changed_fields=changed,
                old_values={f: old_values[f] for f in changed},
                new_values={f: saved_values[f] for f in changed},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for SchemeUpdated (concept_scheme_id=%s):"
                " %s. Scheme is updated but audit trail may have gaps.",
                concept_scheme_id,
                handler_names,
            )

        if "taxonomy_id" in changed:
            # The scheme and its classes left one taxonomy's graph and joined another's
            self._publish_graph_invalidated(
                [str(old_values["taxonomy_id"]), scheme.taxonomy_id], "concept_scheme_moved"
            )

        return scheme

    def _publish_graph_invalidated(self, taxonomy_ids: list[str], reason: str) -> None:
        """Publish GraphInvalidated for each taxonomy, logging any handler failures."""
        for taxonomy_id in taxonomy_ids:
            failures = self._event_publisher.publish(
                GraphInvalidated(taxonomy_id=taxonomy_id, reason=reason)
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated (taxonomy_id=%s): %s. "
                    "Graph caches may be stale until the next invalidation.",
                    taxonomy_id,
                    handler_names,
                )

    def count_classes(
        self,
        concept_scheme_id: str | None = None,
        parent_class_id: str | None = None,
        query: str | None = None,
        ids: list[str] | None = None,
    ) -> int:
        """
        Count the number of classes, optionally filtered by scheme, parent, text or ids.

        Args:
            concept_scheme_id: Optional concept scheme ID to filter by
            parent_class_id: Optional parent class ID to filter by (direct subclasses)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of class IDs to restrict the count to

        Returns:
            The count of classes
        """
        return self._repository.count_classes(
            concept_scheme_id=concept_scheme_id,
            parent_class_id=parent_class_id,
            query=query,
            ids=ids,
        )

    # Individual operations

    def create_individual(
        self,
        class_ids: str | list[str],
        title: str,
        description: str | None = None,
        source_run_id: str | None = None,
        external_references: list[ExternalReference] | None = None,
        data_properties: list[DataPropertyValue] | None = None,
        dataset_id: str | None = None,
    ) -> Individual:
        """
        Create a new individual instance of one or more classes.

        Validates that:
        - All classes exist, in the dataset's taxonomy
        - The title is unique within each class, in the dataset
        - At least one class is provided

        Args:
            class_ids: ID(s) of the class(es) this individual instantiates (string or list)
            title: Display name for the individual
            description: Optional longer description
            source_run_id: Optional ID of the pipeline run that produced this
                individual, for provenance tracking
            external_references: Optional links to the individual in external
                sources (e.g. an importer's idempotency key)
            data_properties: Optional attribute values (not checked against
                the classes' attribute definitions here; callers validate)
            dataset_id: The dataset to create it in; may be omitted while the
                classes' taxonomy has at most one (see resolve_dataset_id)

        Returns:
            The created Individual

        Raises:
            EntityNotFoundError: If any class, or the named dataset, does not exist
            DuplicateEntityError: If an individual with this title already exists in any
                class, in the dataset
            DatasetRequiredError: If none is named and the taxonomy has several datasets
            DatasetMismatchError: If a class is outside the dataset's taxonomy
            ValueError: If title is empty, whitespace, or no classes provided
        """
        if not title or not title.strip():
            raise ValueError("Title cannot be empty")

        # Normalize class_ids to a list
        if isinstance(class_ids, str):
            class_ids_list = [class_ids]
        else:
            class_ids_list = class_ids

        if not class_ids_list:
            raise ValueError("Individual must belong to at least one class")

        # Verify all classes exist and get taxonomy from first class
        parent_classes = []
        for class_id in class_ids_list:
            cls = self._repository.get_class(class_id)
            if cls is None:
                raise EntityNotFoundError("Class", class_id)
            _check_not_derived(cls)
            parent_classes.append(cls)

        taxonomy_id = parent_classes[0].taxonomy_id
        outside = [c.title for c in parent_classes if c.taxonomy_id != taxonomy_id]
        if outside:
            raise DatasetMismatchError(
                f"Classes {outside} are in another taxonomy than '{parent_classes[0].title}';"
                " an individual's classes must all be in its dataset's taxonomy"
            )
        # A taxonomy without datasets has no individuals to clash with: its
        # `default` is made only once nothing else can refuse the create.
        if dataset_id is not None or self._repository.list_datasets(taxonomy_id=taxonomy_id):
            dataset_id = resolve_dataset_id(self._repository, taxonomy_id, dataset_id)
            # Check for duplicate title within each class, in the dataset
            for class_id in class_ids_list:
                existing = self._repository.list_individuals(
                    class_id=class_id, limit=None, dataset_id=dataset_id
                )
                if any(ind.title == title for ind in existing):
                    raise DuplicateEntityError(
                        f"Individual with title '{title}' already exists in class" f" '{class_id}'"
                    )
        else:
            dataset_id = resolve_dataset_id(self._repository, taxonomy_id)

        individual_id = str(uuid4())
        now = datetime.now(timezone.utc)
        individual = Individual(
            id=individual_id,
            class_ids=class_ids_list,
            title=title,
            description=description,
            created_at=now,
            last_modified=now,
            source_run_id=source_run_id,
            external_references=list(external_references or []),
            data_properties=list(data_properties or []),
            dataset_id=dataset_id,
        )
        individual = self._repository.save_individual(individual)
        self._sync_individual_index(individual_id, title, description)
        self._sync_vector_index(individual_id, title, description)

        # Emit IndividualCreated event
        failures = self._event_publisher.publish(
            IndividualCreated(
                individual_id=individual_id,
                title=title,
                class_ids=class_ids_list,
                external_references=_serialize_external_references(individual.external_references),
                data_properties=_serialize_data_properties(individual.data_properties),
                dataset_id=dataset_id,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for IndividualCreated (individual_id=%s): %s. "
                "Individual is created but audit trail may have gaps.",
                individual_id,
                handler_names,
            )

        # Emit GraphInvalidated event using taxonomy from first parent class
        taxonomy_id = parent_classes[0].taxonomy_id
        failures = self._event_publisher.publish(
            GraphInvalidated(
                taxonomy_id=taxonomy_id,
                reason="individual_created",
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for GraphInvalidated: %s. "
                "Graph invalidation event may not be recorded in audit trail.",
                handler_names,
            )

        return individual

    def get_individual(self, individual_id: str) -> Individual:
        """
        Retrieve an individual by ID.

        Args:
            individual_id: The ID of the individual

        Returns:
            The Individual

        Raises:
            EntityNotFoundError: If the individual does not exist
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)
        return individual

    def list_individuals(
        self,
        class_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: str | None = None,
        ids: list[str] | None = None,
        dataset_id: str | None = None,
    ) -> list[Individual]:
        """
        Retrieve individuals with optional filtering, sorting, text search and pagination.

        Args:
            class_id: Optional class ID to filter by
            limit: Maximum number of results (None for unlimited)
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of individual IDs to restrict results to
            dataset_id: Optional dataset to filter by

        Returns:
            List of individuals matching the filter
        """
        return self._repository.list_individuals(
            class_id=class_id,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order,
            query=query,
            ids=ids,
            dataset_id=dataset_id,
        )

    def count_individuals(
        self,
        class_id: str | None = None,
        query: str | None = None,
        ids: list[str] | None = None,
        dataset_id: str | None = None,
    ) -> int:
        """
        Count individuals, optionally filtered by class, text search, ids or dataset.

        Args:
            class_id: Optional class ID to filter by
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of individual IDs to restrict the count to
            dataset_id: Optional dataset to filter by

        Returns:
            The count of individuals
        """
        return self._repository.count_individuals(
            class_id=class_id, query=query, ids=ids, dataset_id=dataset_id
        )

    def update_individual(
        self,
        individual_id: str,
        title: str | None = None,
        description: str | None = None,
        external_references: list[ExternalReference] | None = None,
        data_properties: list[DataPropertyValue] | None = None,
        alternative_labels: list[str] | None = None,
    ) -> Individual:
        """
        Update an individual's title, description, external references,
        alternative labels and/or data property (attribute) values.

        Validates that:
        - The individual exists
        - If title is updated, it is unique within all of the individual's parent classes

        Args:
            individual_id: The ID of the individual to update
            title: New title (optional)
            description: New description (optional)
            external_references: Replacement list of external references
                (optional). The list *replaces* the current references; to add
                one, pass the existing references plus the new one. None leaves
                them untouched.
            data_properties: Replacement list of attribute values (optional),
                like external_references; not checked against the classes'
                attribute definitions here (callers validate)
            alternative_labels: Replacement list of other names (optional),
                like external_references

        Returns:
            The updated Individual

        Raises:
            EntityNotFoundError: If the individual does not exist
            DuplicateEntityError: If title is updated to a value that already exists in any parent
            class
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)

        # Capture old values
        old_title = individual.title
        old_description = individual.description
        old_external_references = list(individual.external_references)
        old_data_properties = list(individual.data_properties)
        old_alternative_labels = list(individual.alternative_labels)

        # Track what actually changed
        title_changed = title is not None and title != individual.title
        desc_changed = description is not None and description != individual.description
        refs_changed = (
            external_references is not None
            and list(external_references) != individual.external_references
        )
        data_changed = (
            data_properties is not None and list(data_properties) != individual.data_properties
        )
        labels_changed = (
            alternative_labels is not None
            and list(alternative_labels) != individual.alternative_labels
        )

        # If title is provided, validate emptiness first, then uniqueness
        if title is not None:
            if not title or not title.strip():
                raise ValueError("Title cannot be empty")
            if title_changed:
                # Check uniqueness within each parent class
                for class_id in individual.class_ids:
                    existing = self._repository.list_individuals(
                        class_id=class_id, limit=None, dataset_id=individual.dataset_id
                    )
                    if any(ind.title == title and ind.id != individual_id for ind in existing):
                        raise DuplicateEntityError(
                            f"Individual with title '{title}' already exists in class"
                            f" '{class_id}'"
                        )
                individual.title = title

        # Update description if provided
        if description is not None:
            individual.description = description

        if refs_changed:
            individual.external_references = list(external_references or [])
        if data_changed:
            individual.data_properties = list(data_properties or [])
        if labels_changed:
            individual.alternative_labels = list(alternative_labels or [])

        # Guard against no-op updates
        if not (title_changed or desc_changed or refs_changed or data_changed or labels_changed):
            return individual

        # Update timestamp and save only if something actually changed
        individual.last_modified = datetime.now(timezone.utc)

        individual = self._repository.save_individual(individual)
        if title_changed or desc_changed:
            self._sync_individual_index(individual_id, individual.title, individual.description)
            self._sync_vector_index(individual_id, individual.title, individual.description)

        # Emit IndividualUpdated event
        changed_fields = tuple(
            f
            for f, was_changed in [
                ("title", title_changed),
                ("description", desc_changed),
                ("external_references", refs_changed),
                ("data_properties", data_changed),
                ("alternative_labels", labels_changed),
            ]
            if was_changed
        )
        old_values: dict[str, object] = {}
        new_values: dict[str, object] = {}
        if title_changed:
            old_values["title"] = old_title
            new_values["title"] = individual.title
        if desc_changed:
            old_values["description"] = old_description
            new_values["description"] = individual.description
        if refs_changed:
            old_values["external_references"] = _serialize_external_references(
                old_external_references
            )
            new_values["external_references"] = _serialize_external_references(
                individual.external_references
            )

        if data_changed:
            old_values["data_properties"] = _serialize_data_properties(old_data_properties)
            new_values["data_properties"] = _serialize_data_properties(individual.data_properties)
        if labels_changed:
            old_values["alternative_labels"] = old_alternative_labels
            new_values["alternative_labels"] = list(individual.alternative_labels)

        failures = self._event_publisher.publish(
            IndividualUpdated(
                individual_id=individual_id,
                changed_fields=changed_fields,
                old_values=old_values,
                new_values=new_values,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for IndividualUpdated (individual_id=%s): %s. "
                "Individual is updated but audit trail may have gaps.",
                individual_id,
                handler_names,
            )

        # Emit GraphInvalidated event using taxonomy from first parent class
        parent_class = self._repository.get_class(individual.class_ids[0])
        if parent_class:
            failures = self._event_publisher.publish(
                GraphInvalidated(
                    taxonomy_id=parent_class.taxonomy_id,
                    reason="individual_updated",
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated: %s. "
                    "Graph invalidation event may not be recorded in audit trail.",
                    handler_names,
                )

        return individual

    def merge_individuals(self, survivor_id: str, merged_ids: list[str]) -> IndividualMerge:
        """
        Merge individuals into one that survives, as one atomic change that
        records each step like any other, so reverting its run restores them all:

        - each relationship of a merged individual runs to or from the survivor
          instead (in place, keeping its id);
        - one that would then equal a relationship the survivor has (same source,
          type and target) is deleted, the survivor's kept;
        - one that would then run from the survivor to itself is deleted;
        - the survivor gains each merged title and alternative label (its own
          title and repeats left out, compared ignoring case and surrounding
          space; the first spelling is kept), each external reference it lacks,
          each attribute value it lacks that its classes allow (its own value
          wins a conflict) and, if it has no description, the first merged one;
        - the merged individuals are deleted.

        Nothing changes unless every moved relationship fits its type's domain and range.

        Args:
            survivor_id: The individual that stays
            merged_ids: The individuals merged into it: at least one, distinct,
                none the survivor, all in its dataset

        Raises:
            EntityNotFoundError: If an individual does not exist
            ValueError: If merged_ids is empty, repeats an individual or names the survivor
            DatasetMismatchError: If a merged individual is in another dataset
            DomainRangeMismatchError: If the survivor doesn't fit a moved relationship's type
        """
        survivor = self.get_individual(survivor_id)
        if not merged_ids:
            raise ValueError("A merge needs at least one individual to merge")
        if len(set(merged_ids)) != len(merged_ids) or survivor_id in merged_ids:
            raise ValueError("The merged individuals must be distinct and not the survivor")
        merged = [self.get_individual(individual_id) for individual_id in merged_ids]
        for individual in merged:
            if individual.dataset_id != survivor.dataset_id:
                raise DatasetMismatchError(
                    f"'{individual.title}' is in another dataset than '{survivor.title}'; only"
                    " individuals of one dataset merge"
                )
        scope = self._transaction_scope.atomic() if self._transaction_scope else nullcontext()
        with scope:
            return self._merge(survivor, merged)

    def _merge(self, survivor: Individual, merged: list[Individual]) -> IndividualMerge:
        """`merge_individuals`, once its individuals are checked, inside its transaction."""
        gone = {individual.id for individual in merged}
        fit = RelationshipFit(self._repository)
        moves: dict[str, Relationship] = {}
        for individual in merged:
            for relationship in self._repository.list_relationships(
                source_id=individual.id, limit=None
            ) + self._repository.list_relationships(target_id=individual.id, limit=None):
                moves[relationship.id] = relationship
        repointed: list[str] = []
        folded: list[str] = []
        dropped: list[str] = []
        taken: set[tuple[str, str, str]] = set()  # triples the moves leave on the survivor
        for relationship in moves.values():
            source = survivor.id if relationship.source_id in gone else relationship.source_id
            target = survivor.id if relationship.target_id in gone else relationship.target_id
            triple = (source, target, relationship.property_definition_id)
            if source == target:
                dropped.append(relationship.id)
            elif triple in taken or self._repository.list_relationships(
                source_id=source,
                target_id=target,
                property_id=relationship.property_definition_id,
                limit=None,
            ):
                folded.append(relationship.id)
            else:
                taken.add(triple)
                repointed.append(relationship.id)
                prop_def = self._repository.get_property_definition(
                    relationship.property_definition_id
                )
                if prop_def is not None:
                    misfit = fit.misfit(
                        prop_def,
                        (
                            tuple(survivor.class_ids)
                            if source == survivor.id
                            else fit.end_class_ids(source) or ()
                        ),
                        (
                            tuple(survivor.class_ids)
                            if target == survivor.id
                            else fit.end_class_ids(target) or ()
                        ),
                    )
                    if misfit is not None:
                        raise DomainRangeMismatchError(prop_def.identifier, misfit)
        for relationship_id in [*dropped, *folded]:
            self.delete_relationship(relationship_id)
        for relationship_id in repointed:
            relationship = moves[relationship_id]
            self.repoint_relationship(
                relationship_id,
                source_id=survivor.id if relationship.source_id in gone else None,
                target_id=survivor.id if relationship.target_id in gone else None,
            )
        labels = list(survivor.alternative_labels)
        known = {survivor.title.strip().casefold(), *(label.strip().casefold() for label in labels)}
        references = list(survivor.external_references)
        allowed = self._attribute_identifiers(survivor.class_ids)
        values = list(survivor.data_properties)
        held = {value.property_identifier for value in values if value.value is not None}
        description = survivor.description
        for individual in merged:
            for label in [individual.title, *individual.alternative_labels]:
                if label.strip().casefold() not in known:
                    known.add(label.strip().casefold())
                    labels.append(label)
            for reference in individual.external_references:
                if all(
                    (reference.source, reference.identifier) != (r.source, r.identifier)
                    for r in references
                ):
                    references.append(reference)
            for value in individual.data_properties:
                if (
                    value.value is not None
                    and value.property_identifier in allowed
                    and value.property_identifier not in held
                ):
                    values = [
                        v for v in values if v.property_identifier != value.property_identifier
                    ]
                    values.append(value)
                    held.add(value.property_identifier)
            if not (description or "").strip() and (individual.description or "").strip():
                description = individual.description
        self.update_individual(
            survivor.id,
            description=description if description != survivor.description else None,
            external_references=references,
            data_properties=values,
            alternative_labels=labels,
        )
        for individual in merged:
            self.delete_individual(individual.id)
        return IndividualMerge(
            survivor_id=survivor.id,
            merged_ids=tuple(individual.id for individual in merged),
            repointed=tuple(repointed),
            folded=tuple(folded),
            dropped=tuple(dropped),
            alternative_labels=tuple(labels[len(survivor.alternative_labels) :]),
        )

    def _attribute_identifiers(self, class_ids: Iterable[str]) -> set[str]:
        """The identifiers of the attributes an individual of these classes may have (inherited ones too)."""
        found: set[str] = set()
        for class_id in class_ids:
            current: str | None = class_id
            seen: set[str] = set()
            while current and current not in seen:
                seen.add(current)
                found.update(
                    attribute.identifier
                    for attribute in self._repository.list_attribute_definitions(
                        class_id=current, limit=None
                    )
                )
                parent = self._repository.get_class(current)
                current = parent.parent_class_id if parent is not None else None
        return found

    def delete_individual(self, individual_id: str) -> None:
        """
        Delete an individual.

        Args:
            individual_id: The ID of the individual to delete

        Raises:
            EntityNotFoundError: If the individual does not exist
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)
        self._delete_individual(individual)

    def _delete_individual(self, individual: Individual) -> int:
        """Delete an individual and its relationships, recording each; return the edge count."""
        individual_id = individual.id
        # Find and delete all relationships where this individual is source or target
        orphaned_relationships = self._repository.list_relationships(
            source_id=individual_id, limit=None
        ) + self._repository.list_relationships(target_id=individual_id, limit=None)

        for relationship in orphaned_relationships:
            self._repository.delete_relationship(relationship.id)
            failures = self._event_publisher.publish(
                RelationshipDeleted(
                    relationship_id=relationship.id,
                    source_id=relationship.source_id,
                    target_id=relationship.target_id,
                    property_definition_id=relationship.property_definition_id,
                    snapshot=entity_snapshot(relationship),
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for RelationshipDeleted"
                    " (relationship_id=%s): %s. Relationship is deleted but audit trail"
                    " may have gaps.",
                    relationship.id,
                    handler_names,
                )

        self._repository.delete_individual(individual_id)

        # Emit IndividualDeleted event
        failures = self._event_publisher.publish(
            IndividualDeleted(
                individual_id=individual_id,
                title=individual.title,
                snapshot=entity_snapshot(individual),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for IndividualDeleted (individual_id=%s): %s. "
                "Individual is deleted but audit trail may have gaps.",
                individual_id,
                handler_names,
            )

        # Emit GraphInvalidated event using taxonomy from first parent class
        parent_class = self._repository.get_class(individual.class_ids[0])
        if parent_class:
            failures = self._event_publisher.publish(
                GraphInvalidated(
                    taxonomy_id=parent_class.taxonomy_id,
                    reason="individual_deleted",
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated: %s. "
                    "Graph invalidation event may not be recorded in audit trail.",
                    handler_names,
                )
        return len(orphaned_relationships)

    # Dataset operations

    def _by_dataset(self, count: Any) -> str:
        """`count(dataset_id)` for each dataset with any, as ": a 12, b 3" (or "")."""
        parts = []
        for dataset in self._repository.list_datasets():
            n = count(dataset.id)
            if n:
                parts.append(f"{dataset.identifier} {n}")
        return f": {', '.join(parts)}" if parts else ""

    def list_datasets(self, taxonomy_id: str | None = None) -> list[Dataset]:
        """
        List datasets, optionally those of one taxonomy, by title.

        Args:
            taxonomy_id: Optional taxonomy to filter by

        Returns:
            List of datasets
        """
        return self._repository.list_datasets(taxonomy_id=taxonomy_id)

    def get_dataset(self, dataset_id: str) -> Dataset:
        """
        Retrieve a dataset by ID.

        Raises:
            EntityNotFoundError: If the dataset does not exist
        """
        dataset = self._repository.get_dataset(dataset_id)
        if dataset is None:
            raise EntityNotFoundError("Dataset", dataset_id)
        return dataset

    def create_dataset(self, taxonomy_id: str, identifier: str, title: str) -> Dataset:
        """
        Create a dataset over a taxonomy's schema. A direct action, not a proposal.

        Args:
            taxonomy_id: The taxonomy whose schema the dataset's data uses
            identifier: Slug, unique within the taxonomy
            title: Display name

        Returns:
            The created Dataset

        Raises:
            EntityNotFoundError: If the taxonomy does not exist
            DuplicateEntityError: If the taxonomy already has a dataset with this identifier
            ValueError: If the identifier or title is invalid
        """
        self.get_taxonomy(taxonomy_id)
        now = datetime.now(timezone.utc)
        return self._repository.save_dataset(
            Dataset(
                id=str(uuid4()),
                taxonomy_id=taxonomy_id,
                identifier=identifier,
                title=title,
                created_at=now,
                last_modified=now,
            )
        )

    def delete_dataset(self, dataset_id: str) -> DatasetDeletion:
        """
        Delete a dataset with its individuals and their relationships. A direct
        action, not a proposal: each individual and relationship it removes is
        recorded like any delete, but the dataset itself can't be restored.

        Args:
            dataset_id: The dataset to delete

        Returns:
            What was removed

        Raises:
            EntityNotFoundError: If the dataset does not exist
        """
        self.get_dataset(dataset_id)
        individual_count = relationship_count = 0
        scope = self._transaction_scope.atomic() if self._transaction_scope else nullcontext()
        with scope:
            for individual in self._repository.list_individuals(limit=None, dataset_id=dataset_id):
                relationship_count += self._delete_individual(individual)
                individual_count += 1
            self._repository.delete_dataset(dataset_id)
        return DatasetDeletion(
            dataset_id=dataset_id,
            individual_count=individual_count,
            relationship_count=relationship_count,
        )

    def add_class_to_individual(self, individual_id: str, class_id: str) -> Individual:
        """
        Add a parent class to an individual (appended to the end).

        Validates that:
        - The individual exists
        - The class exists
        - The class is not already a parent of the individual
        - The individual's title is unique within the target class

        Args:
            individual_id: The ID of the individual
            class_id: The ID of the class to add

        Returns:
            The updated Individual

        Raises:
            EntityNotFoundError: If the individual or class does not exist
            ValueError: If the class is already a parent of the individual
            DuplicateEntityError: If an individual with this title already exists in the target
            class
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)

        # Verify class exists
        cls = self._repository.get_class(class_id)
        if cls is None:
            raise EntityNotFoundError("Class", class_id)
        _check_not_derived(cls)

        # Check if class is already a parent (will raise ValueError if present)
        if class_id in individual.class_ids:
            raise ValueError(f"Class {class_id} is already a parent of this individual")

        # Check for duplicate title within the target class, in the individual's
        # dataset, before modifying the individual
        existing = self._repository.list_individuals(
            class_id=class_id, limit=None, dataset_id=individual.dataset_id
        )
        if any(ind.title == individual.title for ind in existing):
            raise DuplicateEntityError(
                f"Individual with title '{individual.title}' already exists in class"
                f" '{class_id}'"
            )

        # Capture old state for event (before mutation)
        old_class_ids = list(individual.class_ids)

        # Add the class to the individual and save
        individual.add_parent_class(class_id)
        individual = self._repository.save_individual(individual)

        # Emit IndividualUpdated event
        failures = self._event_publisher.publish(
            IndividualUpdated(
                individual_id=individual_id,
                changed_fields=("class_ids",),
                old_values={"class_ids": old_class_ids},
                new_values={"class_ids": individual.class_ids},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for IndividualUpdated (individual_id=%s): %s. "
                "Class added to individual but audit trail may have gaps.",
                individual_id,
                handler_names,
            )

        # Emit GraphInvalidated event
        failures = self._event_publisher.publish(
            GraphInvalidated(
                taxonomy_id=cls.taxonomy_id,
                reason="individual_class_added",
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for GraphInvalidated: %s. "
                "Graph invalidation event may not be recorded in audit trail.",
                handler_names,
            )

        return individual

    def remove_class_from_individual(self, individual_id: str, class_id: str) -> Individual:
        """
        Remove a parent class from an individual.

        Args:
            individual_id: The ID of the individual
            class_id: The ID of the class to remove

        Returns:
            The updated Individual

        Raises:
            EntityNotFoundError: If the individual does not exist
            ValueError: If the class is not a parent, or if it's the last parent class
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)

        # Capture old state for event
        old_class_ids = list(individual.class_ids)

        # Remove the class (will raise ValueError if not present or if last)
        individual.remove_parent_class(class_id)
        individual = self._repository.save_individual(individual)

        # Emit IndividualUpdated event (unconditionally - it records individual state change)
        failures = self._event_publisher.publish(
            IndividualUpdated(
                individual_id=individual_id,
                changed_fields=("class_ids",),
                old_values={"class_ids": old_class_ids},
                new_values={"class_ids": individual.class_ids},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for IndividualUpdated (individual_id=%s): %s. "
                "Class removed from individual but audit trail may have gaps.",
                individual_id,
                handler_names,
            )

        # Get the taxonomy from the removed class for GraphInvalidated event
        cls = self._repository.get_class(class_id)
        if cls:
            # Emit GraphInvalidated event
            failures = self._event_publisher.publish(
                GraphInvalidated(
                    taxonomy_id=cls.taxonomy_id,
                    reason="individual_class_removed",
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated: %s. "
                    "Graph invalidation event may not be recorded in audit trail.",
                    handler_names,
                )
        else:
            _logger.warning(
                "Could not determine taxonomy for class removal (individual_id=%s,"
                " class_id=%s): class could not be resolved. Graph cache may be stale."
                " Consider investigating deleted classes.",
                individual_id,
                class_id,
            )

        return individual

    def reorder_individual_classes(
        self, individual_id: str, ordered_class_ids: list[str]
    ) -> Individual:
        """
        Reorder the parent classes for an individual.

        The order matters for property attribute inheritance: when two parent Classes
        declare a property with the same name but conflicting type/constraints, the
        first parent (by class membership order) wins.

        Args:
            individual_id: The ID of the individual
            ordered_class_ids: The new ordered list of class IDs

        Returns:
            The updated Individual

        Raises:
            EntityNotFoundError: If the individual does not exist
            ValueError: If the list is empty, contains duplicates, or doesn't match current classes
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)

        # Capture old state for event
        old_class_ids = list(individual.class_ids)

        # Reorder (will raise ValueError if invalid)
        individual.reorder_parent_classes(ordered_class_ids)
        individual = self._repository.save_individual(individual)

        # Emit IndividualUpdated event
        failures = self._event_publisher.publish(
            IndividualUpdated(
                individual_id=individual_id,
                changed_fields=("class_ids",),
                old_values={"class_ids": old_class_ids},
                new_values={"class_ids": individual.class_ids},
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for IndividualUpdated (individual_id=%s): %s. "
                "Individual classes reordered but audit trail may have gaps.",
                individual_id,
                handler_names,
            )

        # Emit GraphInvalidated event using taxonomy from first parent class
        parent_class = self._repository.get_class(individual.class_ids[0])
        if parent_class:
            failures = self._event_publisher.publish(
                GraphInvalidated(
                    taxonomy_id=parent_class.taxonomy_id,
                    reason="individual_classes_reordered",
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for GraphInvalidated: %s. "
                    "Graph invalidation event may not be recorded in audit trail.",
                    handler_names,
                )

        return individual

    def get_individual_properties(self, individual_id: str) -> list[DataPropertyValue]:
        """
        Get the deduplicated property attribute list for an individual.

        Returns the superset of data_properties declared on all parent Classes,
        with first-class-wins precedence on name collisions: when two parent Classes
        declare a property with the same name but conflicting type/constraints,
        the property from the first parent (by class membership order) wins.

        Args:
            individual_id: The ID of the individual

        Returns:
            Deduplicated list of DataPropertyValue with first-class-wins for conflicts

        Raises:
            EntityNotFoundError: If the individual does not exist
        """
        individual = self._repository.get_individual(individual_id)
        if individual is None:
            raise EntityNotFoundError("Individual", individual_id)

        # Collect properties from all parent classes in order
        seen_property_names: set[str] = set()
        deduplicated_properties: list[DataPropertyValue] = []

        for class_id in individual.class_ids:
            cls = self._repository.get_class(class_id)
            if cls is None:
                # Skip if class was deleted (should rarely happen due to FK constraints)
                continue

            for prop in cls.data_properties:
                # First definition of this property name wins
                if prop.property_identifier not in seen_property_names:
                    deduplicated_properties.append(prop)
                    seen_property_names.add(prop.property_identifier)

        return deduplicated_properties

    # AttributeDefinition operations

    def create_attribute_definition(
        self,
        class_id: str | None,
        identifier: str,
        title: str,
        datatype: str,
        description: str | None = None,
        is_required: bool = False,
        allowed_values: list[str] | None = None,
        default_value: str | None = None,
        sort_order: int = 0,
        external_references: list[ExternalReference] | None = None,
        source_run_id: str | None = None,
        property_definition_id: str | None = None,
    ) -> AttributeDefinition:
        """
        Create a new attribute definition (TBox data property declaration), on a
        class or, with property_definition_id instead of class_id, on a
        relationship type (an edge attribute: a scalar its relationships carry).

        Validates that:
        - The class_id references an existing Class
        - The identifier is unique within the class scope (different classes
          can share the same identifier)

        Args:
            class_id: ID of the class this attribute is scoped to (required)
            identifier: Machine-readable identifier for the attribute
            title: Display name for the attribute
            datatype: The data type ("string", "integer", "number", "date", "boolean", "array" or "object")
            description: Optional longer description
            is_required: Whether this attribute must be present on class instances
            allowed_values: Optional enum constraint (list of allowed string values)
            default_value: Optional default value (as string)
            sort_order: Display order within the class's attribute list
            external_references: Optional list of references to external knowledge bases
            source_run_id: Optional ID of the run that produced this attribute
                definition, for provenance tracking

        Returns:
            The created AttributeDefinition

        Raises:
            EntityNotFoundError: If class_id does not reference an existing Class
            DuplicateEntityError: If an attribute with this identifier already exists
                in the same class
            ValueError: If identifier, title, or datatype is empty
        """
        if bool(class_id) == bool(property_definition_id):
            raise ValueError(
                "An attribute definition belongs to exactly one class or one relationship type"
            )
        if not identifier or not identifier.strip():
            raise ValueError("Identifier cannot be empty")
        if not title or not title.strip():
            raise ValueError("Title cannot be empty")
        if not datatype or not datatype.strip():
            raise ValueError("Datatype cannot be empty")

        # Validate cross-field constraint: default_value must be in allowed_values
        validate_default_value_against_allowed_values(default_value, allowed_values)

        if class_id:
            if self._repository.get_class(class_id) is None:
                raise EntityNotFoundError("Class", class_id)
            owner = f"class {class_id}"
        else:
            if self._repository.get_property_definition(property_definition_id) is None:  # type: ignore[arg-type]
                raise EntityNotFoundError("PropertyDefinition", property_definition_id)  # type: ignore[arg-type]
            if datatype in (DataType.ARRAY.value, DataType.OBJECT.value):
                raise ValueError(
                    f"An edge attribute holds a single value, so it can't be {datatype}"
                )
            owner = f"relationship type {property_definition_id}"

        # Check for duplicate identifier within its owner
        existing_attrs = self._repository.list_attribute_definitions(
            class_id=class_id or None,
            property_definition_id=None if class_id else property_definition_id,
            limit=None,
        )
        if any(a.identifier == identifier for a in existing_attrs):
            raise DuplicateEntityError(
                f"AttributeDefinition with identifier '{identifier}' already exists in {owner}"
            )

        attribute_definition_id = str(uuid4())
        now = datetime.now(timezone.utc)
        attr_def = AttributeDefinition(
            id=attribute_definition_id,
            class_id=class_id or None,
            property_definition_id=None if class_id else property_definition_id,
            identifier=identifier,
            title=title,
            datatype=DataType(datatype),
            description=description,
            is_required=is_required,
            allowed_values=allowed_values,
            default_value=default_value,
            sort_order=sort_order,
            external_references=external_references or [],
            created_at=now,
            last_modified=now,
            source_run_id=source_run_id,
        )
        attr_def = self._repository.save_attribute_definition(attr_def)

        failures = self._event_publisher.publish(
            AttributeDefinitionCreated(
                attribute_definition_id=attribute_definition_id,
                class_id=class_id or None,
                property_definition_id=None if class_id else property_definition_id,
                identifier=identifier,
                title=title,
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for AttributeDefinitionCreated (attribute_definition_id=%s):"
                " %s. Attribute definition is created but audit trail may have gaps.",
                attribute_definition_id,
                handler_names,
            )

        return attr_def

    def get_attribute_definition(self, attribute_definition_id: str) -> AttributeDefinition:
        """
        Retrieve an attribute definition by ID.

        Args:
            attribute_definition_id: The ID of the attribute definition

        Returns:
            The AttributeDefinition

        Raises:
            EntityNotFoundError: If the attribute definition does not exist
        """
        attr_def = self._repository.get_attribute_definition(attribute_definition_id)
        if attr_def is None:
            raise EntityNotFoundError("AttributeDefinition", attribute_definition_id)
        return attr_def

    def list_attribute_definitions(
        self,
        class_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        property_definition_id: str | None = None,
    ) -> list[AttributeDefinition]:
        """
        Retrieve attribute definitions with optional filtering and pagination.

        Args:
            class_id: Optional class ID to filter by (filter to this class's attributes)
            property_definition_id: Optional relationship type whose edge attributes to list
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip

        Returns:
            List of AttributeDefinition entities
        """
        return self._repository.list_attribute_definitions(
            class_id=class_id,
            limit=limit,
            offset=offset,
            property_definition_id=property_definition_id,
        )

    def update_attribute_definition(
        self,
        attribute_definition_id: str,
        title: str | None = None,
        description: str | None = None,
        datatype: str | None = None,
        is_required: bool | None = None,
        allowed_values: list[str] | None = None,
        default_value: str | None = None,
        sort_order: int | None = None,
        external_references: list[ExternalReference] | None = None,
        identifier: str | None = None,
    ) -> AttributeDefinition:
        """
        Update an attribute definition (partial update).

        A new identifier is checked as a create checks it: unique within the
        attribute's class or relationship type. The values stored under the old
        identifier (on the class's individuals and its subclasses' that don't
        define their own, or on the relationship type's relationships) move to
        the new one, so a rename (a bundle's, #1893) keeps them.

        Args:
            attribute_definition_id: The ID of the attribute definition
            identifier: New identifier (or None to leave unchanged)
            title: New title (or None to leave unchanged)
            description: New description (or None to leave unchanged)
            datatype: New datatype (or None to leave unchanged)
            is_required: New required flag (or None to leave unchanged)
            allowed_values: New allowed values list (or None to leave unchanged; pass [] to clear)
            default_value: New default value (or None to leave unchanged; pass "" to clear)
            sort_order: New sort order (or None to leave unchanged)
            external_references: The whole new list of references (or None to
                leave unchanged)

        Returns:
            The updated AttributeDefinition

        Raises:
            EntityNotFoundError: If the attribute definition does not exist
            DuplicateEntityError: If its owner already has an attribute with the new identifier
            ValueError: If an updated field is empty/invalid
        """
        attr_def = self._repository.get_attribute_definition(attribute_definition_id)
        if attr_def is None:
            raise EntityNotFoundError("AttributeDefinition", attribute_definition_id)

        # Track changes for event
        changed_fields: list[str] = []
        old_values: dict[str, object] = {}
        new_values: dict[str, object] = {}

        old_identifier = attr_def.identifier
        if identifier is not None:
            identifier = validate_identifier(identifier)
        if identifier is not None and identifier != attr_def.identifier:
            siblings = self._repository.list_attribute_definitions(
                class_id=attr_def.class_id or None,
                property_definition_id=(
                    None if attr_def.class_id else attr_def.property_definition_id
                ),
                limit=None,
            )
            if any(a.identifier == identifier and a.id != attr_def.id for a in siblings):
                owner = attr_def.class_id or attr_def.property_definition_id
                raise DuplicateEntityError(
                    f"AttributeDefinition with identifier '{identifier}' already exists in {owner}"
                )
            changed_fields.append("identifier")
            old_values["identifier"] = old_identifier
            new_values["identifier"] = identifier
            attr_def.identifier = identifier

        if title is not None:
            if not title.strip():
                raise ValueError("Title cannot be empty")
            if title != attr_def.title:
                changed_fields.append("title")
                old_values["title"] = attr_def.title
                new_values["title"] = title
                attr_def.title = title

        if description is not None and description != attr_def.description:
            changed_fields.append("description")
            old_values["description"] = attr_def.description
            new_values["description"] = description
            attr_def.description = description

        if datatype is not None:
            if not datatype.strip():
                raise ValueError("Datatype cannot be empty")
            try:
                validated_datatype = DataType(datatype.strip())
            except ValueError:
                raise ValueError(
                    f"Invalid datatype '{datatype}'. Must be one of: "
                    f"{', '.join(dt.value for dt in DataType)}"
                )
            if attr_def.property_definition_id and validated_datatype in (
                DataType.ARRAY,
                DataType.OBJECT,
            ):
                raise ValueError(
                    f"An edge attribute holds a single value, so it can't be"
                    f" {validated_datatype.value}"
                )
            if validated_datatype != attr_def.datatype:
                changed_fields.append("datatype")
                old_values["datatype"] = attr_def.datatype
                new_values["datatype"] = validated_datatype
                attr_def.datatype = validated_datatype

        if is_required is not None and is_required != attr_def.is_required:
            changed_fields.append("is_required")
            old_values["is_required"] = attr_def.is_required
            new_values["is_required"] = is_required
            attr_def.is_required = is_required

        # Handle allowed_values: None means "don't change", [] means "clear"
        if allowed_values is not None:
            new_allowed_values = None if allowed_values == [] else allowed_values
            if new_allowed_values != attr_def.allowed_values:
                changed_fields.append("allowed_values")
                old_values["allowed_values"] = attr_def.allowed_values
                new_values["allowed_values"] = new_allowed_values
                attr_def.allowed_values = new_allowed_values

        # Handle default_value: None means "don't change", "" means "clear"
        if default_value is not None:
            new_default_value = None if default_value == "" else default_value
            if new_default_value != attr_def.default_value:
                changed_fields.append("default_value")
                old_values["default_value"] = attr_def.default_value
                new_values["default_value"] = new_default_value
                attr_def.default_value = new_default_value

        if sort_order is not None and sort_order != attr_def.sort_order:
            changed_fields.append("sort_order")
            old_values["sort_order"] = attr_def.sort_order
            new_values["sort_order"] = sort_order
            attr_def.sort_order = sort_order

        if external_references is not None and external_references != list(
            attr_def.external_references
        ):
            changed_fields.append("external_references")
            old_values["external_references"] = [r.to_dict() for r in attr_def.external_references]
            new_values["external_references"] = [r.to_dict() for r in external_references]
            attr_def.external_references = list(external_references)

        # Validate cross-field constraint after all updates are applied
        validate_default_value_against_allowed_values(
            attr_def.default_value, attr_def.allowed_values
        )

        # Update last_modified timestamp if any changes were made
        if changed_fields:
            attr_def.last_modified = datetime.now(timezone.utc)
            attr_def = self._repository.save_attribute_definition(attr_def)
            if attr_def.identifier != old_identifier:
                move_attribute_values(self._repository, attr_def, old_identifier)

            # Emit event
            failures = self._event_publisher.publish(
                AttributeDefinitionUpdated(
                    attribute_definition_id=attribute_definition_id,
                    changed_fields=tuple(changed_fields),
                    old_values=old_values,
                    new_values=new_values,
                )
            )
            if failures:
                handler_names = ", ".join(name for name, _ in failures)
                _logger.warning(
                    "Event handlers failed for AttributeDefinitionUpdated "
                    "(attribute_definition_id=%s): %s. Attribute definition is updated but "
                    "audit trail may have gaps.",
                    attribute_definition_id,
                    handler_names,
                )

        return attr_def

    def delete_attribute_definition(self, attribute_definition_id: str) -> None:
        """
        Delete an attribute definition by ID.

        Args:
            attribute_definition_id: The ID of the attribute definition to delete

        Raises:
            EntityNotFoundError: If the attribute definition does not exist
        """
        attr_def = self._repository.get_attribute_definition(attribute_definition_id)
        if attr_def is None:
            raise EntityNotFoundError("AttributeDefinition", attribute_definition_id)

        self._repository.delete_attribute_definition(attribute_definition_id)

        failures = self._event_publisher.publish(
            AttributeDefinitionDeleted(
                attribute_definition_id=attribute_definition_id,
                class_id=attr_def.class_id,
                identifier=attr_def.identifier,
                title=attr_def.title,
                snapshot=entity_snapshot(attr_def),
            )
        )
        if failures:
            handler_names = ", ".join(name for name, _ in failures)
            _logger.warning(
                "Event handlers failed for AttributeDefinitionDeleted (attribute_definition_id=%s):"
                " %s. Attribute definition is deleted but audit trail may have gaps.",
                attribute_definition_id,
                handler_names,
            )

    def count_attribute_definitions(self, class_id: str | None = None) -> int:
        """
        Count attribute definitions, optionally filtered by class.

        Args:
            class_id: Optional class ID to count attributes within

        Returns:
            Total count of attribute definitions
        """
        return self._repository.count_attribute_definitions(class_id=class_id)
