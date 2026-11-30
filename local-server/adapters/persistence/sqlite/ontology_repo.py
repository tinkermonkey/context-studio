"""
SQLite adapter implementing the OntologyRepository port.

Provides persistence for all ontology entities: Taxonomy, ConceptScheme, Class,
Individual, Relationship, and PropertyDefinition. Uses SQLAlchemy ORM and
single-table inheritance with a node_type discriminator.

Key responsibilities:
- CRUD operations on all entity types
- Relationship management (including validation)
- Full-text and semantic search
- Hierarchical queries (parent-child relationships)
"""

from datetime import datetime, timezone
from typing import Any, Literal, Optional, Sequence, cast

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased
from sqlalchemy.orm.attributes import flag_modified

from adapters.persistence.sqlite.mappers import (
    deserialize_data_properties,
    deserialize_external_references,
    map_domain_to_orm,
    map_orm_to_domain,
    map_orm_to_predicate,
    map_predicate_to_orm,
    map_relationship_domain_to_orm,
    map_relationship_orm_to_domain,
    serialize_external_references,
)
from adapters.persistence.sqlite.models import (
    AttributeDefinition as AttributeDefinitionORM,
)
from adapters.persistence.sqlite.models import (
    Dataset as DatasetORM,
)
from adapters.persistence.sqlite.models import (
    IndividualClass,
    MappingRecord,
    OntologyEntity,
)
from adapters.persistence.sqlite.models import (
    Predicate as PredicateORM,
)
from adapters.persistence.sqlite.models import (
    PropertyDefinition as PropertyDefinitionORM,
)
from adapters.persistence.sqlite.models import (
    Relationship as RelationshipORM,
)
from adapters.persistence.sqlite.transaction import SessionFactory
from domain.ontology.entities import (
    AttributeDefinition,
    Class,
    ConceptScheme,
    Dataset,
    Individual,
    Predicate,
    PropertyDefinition,
    Relationship,
    Taxonomy,
)
from domain.ontology.exceptions import (
    DatasetMismatchError,
    DuplicateEntityError,
    EntityInUseError,
    IdentifierConflictError,
)
from domain.ontology.ports import EntityReference
from domain.ontology.value_objects import (
    ClassCounts,
    DataType,
    NodeType,
    SchemeCounts,
    SearchCriteria,
    SourceRevision,
    Status,
)
from utils.async_executor import run_sync_in_executor
from utils.logger import get_logger

logger = get_logger(__name__)

# ontology_entities columns that are foreign keys to ontology_entities.id
_ENTITY_REFERENCE_COLUMNS = (
    "taxonomy_id",
    "concept_scheme_id",
    "class_id",
    "parent_class_id",
    "structural_property_id",
    "domain_class_id",
    "range_class_id",
)
# Stay well under SQLite's bound-parameter limit in IN (...) clauses
_SQLITE_IN_CHUNK = 500


def _revision_json(revision: Optional[SourceRevision]) -> Optional[dict[str, Any]]:
    """A source revision as stored JSON, or None."""
    return revision.to_dict() if revision is not None else None


def _text_match(query: str) -> Any:
    """
    Build a case-insensitive "title or identifier contains" filter clause.

    LIKE wildcards in the query are escaped so ``%`` and ``_`` match literally.

    Args:
        query: Text to search for

    Returns:
        SQLAlchemy boolean clause
    """
    return or_(
        OntologyEntity.title.icontains(query, autoescape=True),
        OntologyEntity.identifier.icontains(query, autoescape=True),
    )


def _dataset_member_ids(session: Session, dataset_id: str) -> Any:
    """Subquery of the ids of a dataset's individuals."""
    return session.query(OntologyEntity.id).filter(OntologyEntity.dataset_id == dataset_id)


def _apply_entity_sort(q: Any, sort_by: Optional[str], sort_order: str) -> Any:
    """
    Order an ontology entity query by title, created_at or last_modified (default created_at).

    The entity id is a tiebreaker so offset pagination is stable across equal sort values.

    Args:
        q: SQLAlchemy query over OntologyEntity
        sort_by: Field to sort by; None for created_at
        sort_order: Sort direction (asc or desc)

    Returns:
        The ordered query
    """
    if sort_by == "title":
        col: Any = OntologyEntity.title
    elif sort_by == "last_modified":
        col = OntologyEntity.last_modified
    else:
        col = OntologyEntity.created_at
    if sort_order.lower() == "desc":
        return q.order_by(col.desc(), OntologyEntity.id.desc())
    return q.order_by(col.asc(), OntologyEntity.id.asc())


def _extract_constraint_name_from_integrity_error(error: IntegrityError) -> str | None:
    """
    Extract the constraint name from an SQLAlchemy IntegrityError.

    SQLite includes constraint names in error messages like:
    - "UNIQUE constraint failed: ontology_entities.identifier"
    - "UNIQUE constraint failed: relationships.uk_relationship_triple"
    - "UNIQUE constraint failed: attribute_definitions.uk_attribute_class_identifier"
    - "UNIQUE constraint failed: attribute_definitions.property_definition_id,
      attribute_definitions.identifier"
    - "UNIQUE constraint failed: predicates.taxonomy_id, predicates.identifier"
    - "NOT NULL constraint failed: ..."
    - "FOREIGN KEY constraint failed"

    Args:
        error: The IntegrityError to inspect

    Returns:
        The constraint name if found, None otherwise
    """
    error_str = str(error).lower()
    if "unique constraint" in error_str:
        if "uk_relationship_triple" in error_str:
            return "uk_relationship_triple"
        if "uk_attribute_class_identifier" in error_str or (
            "attribute_definitions.class_id" in error_str
            and "attribute_definitions.identifier" in error_str
        ):
            return "uk_attribute_class_identifier"
        if "uk_attribute_property_identifier" in error_str or (
            "attribute_definitions.property_definition_id" in error_str
            and "attribute_definitions.identifier" in error_str
        ):
            return "uk_attribute_property_identifier"
        if "uk_predicate_taxonomy_identifier" in error_str or (
            "predicates.taxonomy_id" in error_str and "predicates.identifier" in error_str
        ):
            return "uk_predicate_taxonomy_identifier"
        if "datasets.taxonomy_id" in error_str:
            # SQLite names the columns, not the constraint, for a multi-column UNIQUE.
            return "uk_dataset_taxonomy_identifier"
        if "identifier" in error_str:
            return "identifier"
    return None


def _dataset_from_orm(orm_dataset: DatasetORM) -> Dataset:
    return Dataset(
        id=cast(str, orm_dataset.id),
        taxonomy_id=cast(str, orm_dataset.taxonomy_id),
        identifier=cast(str, orm_dataset.identifier),
        title=cast(str, orm_dataset.title),
        yields_to_schema=bool(orm_dataset.yields_to_schema),
        created_at=cast(datetime | None, orm_dataset.created_at),
        last_modified=cast(datetime | None, orm_dataset.last_modified),
    )


class SQLiteOntologyRepository:
    """
    SQLAlchemy-based implementation of the OntologyRepository port (structural subtyping).

    Manages persistence of all ontology entities using a unified single-table
    inheritance pattern with node_type discriminator. Enforces invariants
    and maintains referential integrity.

    Attributes:
        session_factory: SQLAlchemy sessionmaker for creating isolated sessions
    """

    def __init__(self, session_factory: SessionFactory) -> None:
        """
        Initialize the repository with a database session factory.

        Args:
            session_factory: SQLAlchemy sessionmaker for creating isolated sessions
        """
        self.session_factory = session_factory

    def _get_session(self) -> Session:
        """
        Create and return a new isolated session.

        Returns:
            SQLAlchemy Session instance
        """
        return self.session_factory()

    # ==================== Taxonomy CRUD ====================

    def get_taxonomy(self, taxonomy_id: str, session: Session | None = None) -> Optional[Taxonomy]:
        """
        Retrieve a taxonomy by ID.

        Args:
            taxonomy_id: UUID of the taxonomy
            session: Optional session to reuse (for internal calls from save_* methods)

        Returns:
            Taxonomy entity if found, None otherwise
        """
        close_session = False
        if session is None:
            session = self._get_session()
            close_session = True

        try:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == taxonomy_id,
                    OntologyEntity.node_type == NodeType.TAXONOMY,
                )
                .first()
            )
            if orm_entity is None:
                return None
            return cast(Taxonomy, map_orm_to_domain(orm_entity))
        finally:
            if close_session:
                session.close()

    def list_taxonomies(
        self,
        limit: Optional[int] = 100,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: Optional[str] = None,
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
            Sequence of Taxonomy entities
        """
        with self.session_factory() as session:
            q = session.query(OntologyEntity).filter(OntologyEntity.node_type == NodeType.TAXONOMY)

            if query:
                q = q.filter(_text_match(query))

            q = _apply_entity_sort(q, sort_by, sort_order)

            if limit is not None:
                q = q.limit(limit)
            orm_entities = q.offset(offset).all()
            return [cast(Taxonomy, map_orm_to_domain(e)) for e in orm_entities]

    def count_taxonomies(self, query: Optional[str] = None) -> int:
        """
        Count taxonomies, optionally filtered by text search.

        Args:
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            Total count of taxonomies
        """
        with self.session_factory() as session:
            q = session.query(OntologyEntity).filter(OntologyEntity.node_type == NodeType.TAXONOMY)

            if query:
                q = q.filter(_text_match(query))

            return q.count()

    def save_taxonomy(self, taxonomy: Taxonomy) -> Taxonomy:
        """
        Create or update a taxonomy.

        Args:
            taxonomy: Taxonomy entity to save

        Returns:
            Saved Taxonomy entity (with timestamps set)

        Raises:
            ValueError: If title is empty
        """
        if not taxonomy.title or not taxonomy.title.strip():
            raise ValueError("Taxonomy title cannot be empty")

        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == taxonomy.id,
                    OntologyEntity.node_type == NodeType.TAXONOMY,
                )
                .first()
            )

            if orm_entity is None:
                # Create new
                orm_entity = OntologyEntity(
                    id=taxonomy.id,
                    node_type=NodeType.TAXONOMY,
                    identifier=taxonomy.identifier,
                    title=taxonomy.title,
                    description=taxonomy.description,
                    vision=taxonomy.vision,
                    color=taxonomy.color,
                    external_references=serialize_external_references(taxonomy.external_references),
                    mirrored=taxonomy.mirrored,
                    source_revision=_revision_json(taxonomy.source_revision),
                    created_at=taxonomy.created_at or datetime.now(timezone.utc),
                    last_modified=datetime.now(timezone.utc),
                    version=1,
                )
                session.add(orm_entity)
            else:
                # Update existing — identifier is immutable post-create
                orm_entity.title = taxonomy.title  # type: ignore[assignment]
                orm_entity.description = taxonomy.description  # type: ignore[assignment]
                orm_entity.vision = taxonomy.vision  # type: ignore[assignment]
                orm_entity.color = taxonomy.color  # type: ignore[assignment]
                refs = serialize_external_references(taxonomy.external_references)
                orm_entity.external_references = refs  # type: ignore[assignment]
                orm_entity.status = taxonomy.status.value  # type: ignore[assignment]
                orm_entity.mirrored = taxonomy.mirrored  # type: ignore[assignment]
                revision = _revision_json(taxonomy.source_revision)
                orm_entity.source_revision = revision  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = orm_entity.version + 1  # type: ignore[assignment]

            session.commit()
            return cast(Taxonomy, map_orm_to_domain(orm_entity))

    def delete_taxonomy(self, taxonomy_id: str) -> bool:
        """
        Delete a taxonomy and all its children (cascade), its predicate catalog included.

        Args:
            taxonomy_id: UUID of the taxonomy

        Returns:
            True if deleted, False if not found

        Raises:
            EntityInUseError: If relationship types still use the taxonomy's
                predicates (ontology_entities.predicate_id is ON DELETE RESTRICT)
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == taxonomy_id,
                    OntologyEntity.node_type == NodeType.TAXONOMY,
                )
                .first()
            )

            if orm_entity is None:
                return False

            # Mappings from or to it would go with it (ON DELETE CASCADE) with no
            # change event recorded, so a revert couldn't bring them back.
            mappings = (
                session.query(MappingRecord.identifier)
                .filter(
                    or_(
                        MappingRecord.source_taxonomy_id == taxonomy_id,
                        MappingRecord.target_taxonomy_id == taxonomy_id,
                    )
                )
                .all()
            )
            if mappings:
                names = ", ".join(sorted(str(row[0]) for row in mappings))
                raise EntityInUseError(
                    f"Taxonomy '{taxonomy_id}' is mapped from or to by {len(mappings)}"
                    f" mapping(s) ({names}): delete those mappings first"
                )

            session.delete(orm_entity)
            try:
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise EntityInUseError(
                    f"Taxonomy '{taxonomy_id}' has predicates that relationship types still use"
                ) from exc
            return True

    # ==================== ConceptScheme CRUD ====================

    def get_concept_scheme(
        self, concept_scheme_id: str, session: Session | None = None
    ) -> Optional[ConceptScheme]:
        """
        Retrieve a concept scheme by ID.

        Args:
            concept_scheme_id: UUID of the concept scheme
            session: Optional session to reuse (for internal calls from save_* methods)

        Returns:
            ConceptScheme entity if found, None otherwise
        """
        close_session = False
        if session is None:
            session = self._get_session()
            close_session = True

        try:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == concept_scheme_id,
                    OntologyEntity.node_type == NodeType.CONCEPT_SCHEME,
                )
                .first()
            )
            if orm_entity is None:
                return None
            return cast(ConceptScheme, map_orm_to_domain(orm_entity))
        finally:
            if close_session:
                session.close()

    def list_concept_schemes(
        self,
        taxonomy_id: Optional[str] = None,
        limit: Optional[int] = 100,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: Optional[str] = None,
    ) -> list[ConceptScheme]:
        """
        List concept schemes with optional filtering, pagination, sorting, and text search.

        Args:
            taxonomy_id: Optional taxonomy ID to filter by
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            Sequence of ConceptScheme entities
        """
        with self.session_factory() as session:
            q = session.query(OntologyEntity).filter(
                OntologyEntity.node_type == NodeType.CONCEPT_SCHEME
            )

            if taxonomy_id is not None:
                q = q.filter(OntologyEntity.taxonomy_id == taxonomy_id)

            if query:
                q = q.filter(_text_match(query))

            q = _apply_entity_sort(q, sort_by, sort_order)

            if limit is not None:
                q = q.limit(limit)
            orm_entities = q.offset(offset).all()
            return [cast(ConceptScheme, map_orm_to_domain(e)) for e in orm_entities]

    def count_concept_schemes(
        self, taxonomy_id: Optional[str] = None, query: Optional[str] = None
    ) -> int:
        """
        Count concept schemes, optionally filtered by taxonomy and text search.

        Args:
            taxonomy_id: Optional taxonomy ID to filter by
            query: Case-insensitive "title or identifier contains" text filter

        Returns:
            Total count of concept schemes
        """
        with self.session_factory() as session:
            q = session.query(OntologyEntity).filter(
                OntologyEntity.node_type == NodeType.CONCEPT_SCHEME
            )

            if taxonomy_id is not None:
                q = q.filter(OntologyEntity.taxonomy_id == taxonomy_id)

            if query:
                q = q.filter(_text_match(query))

            return q.count()

    def save_concept_scheme(self, scheme: ConceptScheme) -> ConceptScheme:
        """
        Create or update a concept scheme.

        Args:
            scheme: ConceptScheme entity to save

        Returns:
            Saved ConceptScheme entity

        Raises:
            ValueError: If title is empty or parent taxonomy doesn't exist
        """
        if not scheme.title or not scheme.title.strip():
            raise ValueError("ConceptScheme title cannot be empty")

        with self.session_factory() as session:
            # Verify parent taxonomy exists (same session)
            parent_taxonomy = self.get_taxonomy(scheme.taxonomy_id, session)
            if parent_taxonomy is None:
                raise ValueError(f"Parent taxonomy {scheme.taxonomy_id} does not exist")

            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == scheme.id,
                    OntologyEntity.node_type == NodeType.CONCEPT_SCHEME,
                )
                .first()
            )

            if orm_entity is None:
                # Create new
                orm_entity = OntologyEntity(
                    id=scheme.id,
                    node_type=NodeType.CONCEPT_SCHEME,
                    taxonomy_id=scheme.taxonomy_id,
                    identifier=scheme.identifier,
                    title=scheme.title,
                    description=scheme.description,
                    color=scheme.color,
                    created_at=scheme.created_at or datetime.now(timezone.utc),
                    last_modified=datetime.now(timezone.utc),
                    version=1,
                )
                session.add(orm_entity)
            else:
                # Update existing — identifier is immutable post-create
                if orm_entity.taxonomy_id != scheme.taxonomy_id:
                    if self._scheme_has_individuals(session, scheme.id):
                        # They live in datasets of the old taxonomy's schema.
                        raise DatasetMismatchError(
                            f"Scheme '{scheme.title}' has classes with individuals, which"
                            " belong to datasets of its taxonomy, so it can't move to"
                            " another taxonomy"
                        )
                    # A move: the scheme's classes belong to its taxonomy too
                    session.query(OntologyEntity).filter(
                        OntologyEntity.node_type == NodeType.CLASS,
                        OntologyEntity.concept_scheme_id == scheme.id,
                    ).update({OntologyEntity.taxonomy_id: scheme.taxonomy_id})
                    orm_entity.taxonomy_id = scheme.taxonomy_id  # type: ignore[assignment]
                orm_entity.title = scheme.title  # type: ignore[assignment]
                orm_entity.description = scheme.description  # type: ignore[assignment]
                orm_entity.color = scheme.color  # type: ignore[assignment]
                orm_entity.status = scheme.status.value  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = orm_entity.version + 1  # type: ignore[assignment]

            session.commit()
            return cast(ConceptScheme, map_orm_to_domain(orm_entity))

    @staticmethod
    def _scheme_has_individuals(session: Session, concept_scheme_id: str) -> bool:
        class_ids = session.query(OntologyEntity.id).filter(
            OntologyEntity.node_type == NodeType.CLASS,
            OntologyEntity.concept_scheme_id == concept_scheme_id,
        )
        return (
            session.query(IndividualClass.individual_id)
            .filter(IndividualClass.class_id.in_(class_ids))
            .first()
            is not None
        )

    def delete_concept_scheme(self, concept_scheme_id: str) -> bool:
        """
        Delete a concept scheme and all its classes (cascade).

        Args:
            concept_scheme_id: UUID of the concept scheme

        Returns:
            True if deleted, False if not found
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == concept_scheme_id,
                    OntologyEntity.node_type == NodeType.CONCEPT_SCHEME,
                )
                .first()
            )

            if orm_entity is None:
                return False

            session.delete(orm_entity)
            session.commit()
            return True

    # ==================== Class CRUD ====================

    def get_class(self, class_id: str, session: Session | None = None) -> Optional[Class]:
        """
        Retrieve a class by ID.

        Args:
            class_id: UUID of the class
            session: Optional session to reuse (for internal calls from save_* methods)

        Returns:
            Class entity if found, None otherwise
        """
        close_session = False
        if session is None:
            session = self._get_session()
            close_session = True

        try:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == class_id,
                    OntologyEntity.node_type == NodeType.CLASS,
                )
                .first()
            )
            if orm_entity is None:
                return None
            return cast(Class, map_orm_to_domain(orm_entity))
        finally:
            if close_session:
                session.close()

    def _class_query(
        self,
        session: Session,
        concept_scheme_id: Optional[str] = None,
        parent_class_id: Optional[str] = None,
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        taxonomy_id: Optional[str] = None,
    ) -> Any:
        """Build the filtered class query shared by list_classes and count_classes."""
        q = session.query(OntologyEntity).filter(OntologyEntity.node_type == NodeType.CLASS)
        if taxonomy_id is not None:
            q = q.filter(OntologyEntity.taxonomy_id == taxonomy_id)
        if concept_scheme_id is not None:
            q = q.filter(OntologyEntity.concept_scheme_id == concept_scheme_id)
        if parent_class_id is not None:
            q = q.filter(OntologyEntity.parent_class_id == parent_class_id)
        if query:
            q = q.filter(_text_match(query))
        if ids is not None:
            q = q.filter(OntologyEntity.id.in_(set(ids)))
        return q

    def list_classes(
        self,
        concept_scheme_id: Optional[str] = None,
        parent_class_id: Optional[str] = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        taxonomy_id: Optional[str] = None,
    ) -> list[Class]:
        """
        List classes, optionally filtered by taxonomy, concept scheme, parent class, text or ids.

        Args:
            concept_scheme_id: Optional concept scheme ID to filter by
            parent_class_id: Optional parent class ID to filter by
            limit: Maximum number of results to return (default 100)
            offset: Number of results to skip (default 0)
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of class IDs to restrict results to
            taxonomy_id: Optional taxonomy ID to filter by (every scheme of it)

        Returns:
            Sequence of Class entities
        """
        with self.session_factory() as session:
            q = self._class_query(
                session, concept_scheme_id, parent_class_id, query, ids, taxonomy_id
            )
            q = _apply_entity_sort(q, sort_by, sort_order)
            if limit is not None:
                q = q.limit(limit)
            orm_entities = q.offset(offset).all()
            return [cast(Class, map_orm_to_domain(e)) for e in orm_entities]

    def count_classes(
        self,
        concept_scheme_id: Optional[str] = None,
        parent_class_id: Optional[str] = None,
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
    ) -> int:
        """
        Count classes matching optional filters.

        Args:
            concept_scheme_id: Optional concept scheme ID to filter by
            parent_class_id: Optional parent class ID to filter by
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of class IDs to restrict the count to

        Returns:
            Number of matching Class entities
        """
        with self.session_factory() as session:
            q = self._class_query(session, concept_scheme_id, parent_class_id, query, ids)
            return int(q.count())

    def save_class(self, cls: Class) -> Class:
        """
        Create or update a class.

        Validates parent class hierarchy to prevent cycles.

        Args:
            cls: Class entity to save

        Returns:
            Saved Class entity

        Raises:
            ValueError: If title is empty, parent concept scheme doesn't exist,
                       parent class doesn't exist, or would create a cycle
        """
        if not cls.title or not cls.title.strip():
            raise ValueError("Class title cannot be empty")

        with self.session_factory() as session:
            # Verify parent concept scheme exists (same session)
            parent_scheme = self.get_concept_scheme(cls.concept_scheme_id, session)
            if parent_scheme is None:
                raise ValueError(f"Parent concept scheme {cls.concept_scheme_id} does not exist")

            # Verify parent taxonomy exists (same session)
            parent_taxonomy = self.get_taxonomy(cls.taxonomy_id, session)
            if parent_taxonomy is None:
                raise ValueError(f"Parent taxonomy {cls.taxonomy_id} does not exist")

            # If parent class is set, verify it exists and check for cycles
            if cls.parent_class_id is not None:
                if cls.parent_class_id == cls.id:
                    raise ValueError("A class cannot be its own parent")

                parent_class = self.get_class(cls.parent_class_id, session)
                if parent_class is None:
                    raise ValueError(f"Parent class {cls.parent_class_id} does not exist")

                # Check for cycles in hierarchy (same session)
                if self._would_create_cycle(cls.id, cls.parent_class_id, session):
                    raise ValueError(
                        f"Setting parent class {cls.parent_class_id} would create a" " cycle"
                    )

            # Verify structural property if set (same session)
            if cls.structural_property_id is not None:
                struct_prop = self.get_property_definition(cls.structural_property_id, session)
                if struct_prop is None:
                    raise ValueError(
                        f"Structural property {cls.structural_property_id} does not" " exist"
                    )

            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == cls.id,
                    OntologyEntity.node_type == NodeType.CLASS,
                )
                .first()
            )

            if orm_entity is None:
                # Create new
                orm_entity = map_domain_to_orm(cls)
                orm_entity.created_at = cls.created_at or datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = 1  # type: ignore[assignment]
                session.add(orm_entity)
            else:
                # Update existing — identifier is immutable post-create
                mapped_orm = map_domain_to_orm(cls)
                orm_entity.title = cls.title  # type: ignore[assignment]
                orm_entity.description = cls.description  # type: ignore[assignment]
                orm_entity.color = cls.color  # type: ignore[assignment]
                orm_entity.parent_class_id = cls.parent_class_id  # type: ignore[assignment]
                orm_entity.concept_scheme_id = cls.concept_scheme_id  # type: ignore[assignment]
                structural_property_id = cls.structural_property_id
                orm_entity.structural_property_id = (
                    structural_property_id  # type: ignore[assignment]
                )
                orm_entity.derived = cls.derived  # type: ignore[assignment]
                orm_entity.distinguish_from = mapped_orm.distinguish_from
                orm_entity.evidence_signals = mapped_orm.evidence_signals
                orm_entity.standard_reference = mapped_orm.standard_reference
                orm_entity.external_references = mapped_orm.external_references
                orm_entity.lexical_senses = mapped_orm.lexical_senses  # type: ignore[assignment]
                orm_entity.data_properties = mapped_orm.data_properties  # type: ignore[assignment]
                orm_entity.embedding = mapped_orm.embedding  # type: ignore[assignment]
                orm_entity.status = cls.status.value  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = orm_entity.version + 1  # type: ignore[assignment]

            session.commit()
            return cast(Class, map_orm_to_domain(orm_entity))

    def delete_class(self, class_id: str) -> bool:
        """
        Delete a class and all its children (cascade).

        Args:
            class_id: UUID of the class

        Returns:
            True if deleted, False if not found
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == class_id,
                    OntologyEntity.node_type == NodeType.CLASS,
                )
                .first()
            )

            if orm_entity is None:
                return False

            session.delete(orm_entity)
            session.commit()
            return True

    def search_classes(self, criteria: SearchCriteria) -> list[Class]:
        """
        Search classes by text and optional filters.

        Supports full-text search on title and description, filtering by
        type, taxonomy, concept scheme, parent, and pagination.

        Args:
            criteria: SearchCriteria with query, filters, and pagination

        Returns:
            Sequence of matching Class entities
        """
        with self.session_factory() as session:
            query = session.query(OntologyEntity).filter(OntologyEntity.node_type == NodeType.CLASS)

            # Text search
            if criteria.query:
                search_term = f"%{criteria.query}%"
                query = query.filter(
                    or_(
                        OntologyEntity.title.ilike(search_term),
                        OntologyEntity.description.ilike(search_term),
                    )
                )

            # Filter by node types (always CLASS for this method, but support future)
            if criteria.node_types:
                query = query.filter(
                    OntologyEntity.node_type.in_([nt.value for nt in criteria.node_types])
                )

            # Filter by taxonomy
            if criteria.taxonomy_id:
                query = query.filter(OntologyEntity.taxonomy_id == criteria.taxonomy_id)

            # Filter by concept scheme
            if criteria.concept_scheme_id:
                query = query.filter(OntologyEntity.concept_scheme_id == criteria.concept_scheme_id)

            # Filter by parent
            if criteria.parent_id:
                query = query.filter(OntologyEntity.parent_class_id == criteria.parent_id)

            # Apply pagination
            query = query.limit(criteria.limit).offset(criteria.offset)

            orm_entities = query.all()
            return [cast(Class, map_orm_to_domain(e)) for e in orm_entities]

    # ==================== Individual CRUD ====================

    def get_individual(
        self, individual_id: str, session: Session | None = None
    ) -> Optional[Individual]:
        """
        Retrieve an individual by ID.

        Args:
            individual_id: UUID of the individual
            session: Optional session to reuse (for internal calls from save_* methods)

        Returns:
            Individual entity if found, None otherwise
        """
        close_session = False
        if session is None:
            session = self._get_session()
            close_session = True

        try:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == individual_id,
                    OntologyEntity.node_type == NodeType.INDIVIDUAL,
                )
                .first()
            )
            if orm_entity is None:
                return None

            return self._build_individual_from_orm(orm_entity, session)
        finally:
            if close_session:
                session.close()

    def _individual_query(
        self,
        session: Session,
        class_id: Optional[str] = None,
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        dataset_id: Optional[str] = None,
    ) -> Any:
        """Build the filtered individual query shared by list_individuals and count_individuals."""
        q = session.query(OntologyEntity).filter(OntologyEntity.node_type == NodeType.INDIVIDUAL)
        if dataset_id is not None:
            q = q.filter(OntologyEntity.dataset_id == dataset_id)
        if class_id is not None:
            # Individuals that have this class as a parent
            subquery = (
                session.query(IndividualClass.individual_id)
                .filter(IndividualClass.class_id == class_id)
                .distinct()
            )
            q = q.filter(OntologyEntity.id.in_(subquery))
        if query:
            q = q.filter(_text_match(query))
        if ids is not None:
            q = q.filter(OntologyEntity.id.in_(set(ids)))
        return q

    def list_individuals(
        self,
        class_id: Optional[str] = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        dataset_id: Optional[str] = None,
    ) -> list[Individual]:
        """
        List individuals, optionally filtered by class, text, ids or dataset.

        Args:
            class_id: Optional class ID to filter by (rdf:type) - matches any parent class
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of individual IDs to restrict results to
            dataset_id: Optional dataset to filter by

        Returns:
            Sequence of Individual entities
        """
        with self.session_factory() as session:
            q = self._individual_query(session, class_id, query, ids, dataset_id)
            q = _apply_entity_sort(q, sort_by, sort_order).offset(offset)
            if limit is not None:
                q = q.limit(limit)

            orm_entities = q.all()

            # Build individuals from ORM entities using helper
            individuals = [
                self._build_individual_from_orm(orm_entity, session) for orm_entity in orm_entities
            ]

            return individuals

    def count_individuals(
        self,
        class_id: Optional[str] = None,
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        dataset_id: Optional[str] = None,
    ) -> int:
        """
        Count individuals, optionally filtered by class, text, ids or dataset.

        Args:
            class_id: Optional class ID to filter by (rdf:type) - matches any parent class
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of individual IDs to restrict the count to
            dataset_id: Optional dataset to filter by

        Returns:
            Number of matching Individual entities
        """
        with self.session_factory() as session:
            return int(self._individual_query(session, class_id, query, ids, dataset_id).count())

    def save_individual(self, individual: Individual) -> Individual:
        """
        Create or update an individual.

        Args:
            individual: Individual entity to save

        Returns:
            Saved Individual entity

        A new individual is stored in its dataset_id; an update keeps the stored one.

        Raises:
            ValueError: If title is empty, no parent classes, a parent class doesn't exist,
                or a new individual has no dataset_id or names one that doesn't exist
            DatasetMismatchError: If a parent class is outside the dataset's taxonomy
        """
        if not individual.title or not individual.title.strip():
            raise ValueError("Individual title cannot be empty")
        if not individual.class_ids:
            raise ValueError("Individual must have at least one parent class")

        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == individual.id,
                    OntologyEntity.node_type == NodeType.INDIVIDUAL,
                )
                .first()
            )
            dataset_id = (
                individual.dataset_id if orm_entity is None else cast(str, orm_entity.dataset_id)
            )
            if dataset_id is None:
                raise ValueError(f"Individual {individual.id} has no dataset")
            dataset = session.get(DatasetORM, dataset_id)
            if dataset is None:
                raise ValueError(f"Dataset {dataset_id} does not exist")

            # Verify all parent classes exist, in the dataset's taxonomy
            for class_id in individual.class_ids:
                parent_class = self.get_class(class_id, session)
                if parent_class is None:
                    raise ValueError(f"Parent class {class_id} does not exist")
                if parent_class.taxonomy_id != dataset.taxonomy_id:
                    raise DatasetMismatchError(
                        f"Class '{parent_class.title}' is not in the taxonomy of dataset"
                        f" '{dataset.identifier}'"
                    )

            if orm_entity is None:
                # Create new
                orm_entity = map_domain_to_orm(individual)
                orm_entity.created_at = individual.created_at or datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = 1  # type: ignore[assignment]
                session.add(orm_entity)
                session.flush()  # Ensure ORM entity exists before adding join table records

                # Add class memberships to join table
                for position, class_id in enumerate(individual.class_ids):
                    membership = IndividualClass(
                        individual_id=individual.id,
                        class_id=class_id,
                        position=position,
                    )
                    session.add(membership)
            else:
                # Update existing
                mapped_orm = map_domain_to_orm(individual)
                orm_entity.title = individual.title  # type: ignore[assignment]
                orm_entity.description = individual.description  # type: ignore[assignment]
                orm_entity.data_properties = mapped_orm.data_properties  # type: ignore[assignment]
                orm_entity.external_references = (
                    mapped_orm.external_references
                )  # type: ignore[assignment]
                orm_entity.status = individual.status.value  # type: ignore[assignment]
                orm_entity.source_run_id = individual.source_run_id  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = orm_entity.version + 1  # type: ignore[assignment]

                # Update class memberships in join table
                # Delete existing memberships
                session.query(IndividualClass).filter(
                    IndividualClass.individual_id == individual.id
                ).delete()

                # Add updated memberships
                for position, class_id in enumerate(individual.class_ids):
                    membership = IndividualClass(
                        individual_id=individual.id,
                        class_id=class_id,
                        position=position,
                    )
                    session.add(membership)

            session.commit()

            # Reload with populated class_ids
            result = self.get_individual(individual.id, session)
            if result is None:
                raise RuntimeError(f"Failed to reload individual {individual.id} after save")
            return result

    def delete_individual(self, individual_id: str) -> bool:
        """
        Delete an individual.

        Args:
            individual_id: UUID of the individual

        Returns:
            True if deleted, False if not found
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == individual_id,
                    OntologyEntity.node_type == NodeType.INDIVIDUAL,
                )
                .first()
            )

            if orm_entity is None:
                return False

            session.delete(orm_entity)
            session.commit()
            return True

    # ==================== Predicate CRUD ====================

    def list_predicates(self, taxonomy_id: str) -> list[Predicate]:
        """
        Retrieve a taxonomy's predicate catalog.

        Args:
            taxonomy_id: The taxonomy whose predicates to list

        Returns:
            The taxonomy's predicates, by identifier
        """
        with self.session_factory() as session:
            rows = (
                session.query(PredicateORM)
                .filter(PredicateORM.taxonomy_id == str(taxonomy_id))
                .order_by(PredicateORM.identifier)
                .all()
            )
            return [map_orm_to_predicate(row) for row in rows]

    def get_predicate(self, predicate_id: str) -> Optional[Predicate]:
        """
        Retrieve a predicate by ID.

        Args:
            predicate_id: UUID of the predicate

        Returns:
            Predicate entity if found, None otherwise
        """
        with self.session_factory() as session:
            row = session.get(PredicateORM, str(predicate_id))
            return map_orm_to_predicate(row) if row is not None else None

    def get_predicate_by_identifier(self, taxonomy_id: str, identifier: str) -> Optional[Predicate]:
        """
        Retrieve a taxonomy's predicate by its identifier.

        Args:
            taxonomy_id: The taxonomy whose catalog to look in
            identifier: The predicate identifier (e.g. "part_of")

        Returns:
            Predicate entity if found, None otherwise
        """
        with self.session_factory() as session:
            row = (
                session.query(PredicateORM)
                .filter(
                    PredicateORM.taxonomy_id == str(taxonomy_id),
                    PredicateORM.identifier == identifier,
                )
                .first()
            )
            return map_orm_to_predicate(row) if row is not None else None

    def save_predicate(self, predicate: Predicate) -> Predicate:
        """
        Create or update a predicate.

        Updates bump the version and last_modified. The taxonomy is fixed at create.

        Args:
            predicate: Predicate entity to save

        Returns:
            Saved Predicate entity (with timestamps set)

        Raises:
            DuplicateEntityError: If the taxonomy already has another predicate
                with the identifier
        """
        duplicate_message = (
            f"Predicate '{predicate.identifier}' already exists in taxonomy"
            f" {predicate.taxonomy_id}"
        )
        with self.session_factory() as session:
            orm_predicate = session.get(PredicateORM, str(predicate.id))
            taxonomy_id = (
                str(orm_predicate.taxonomy_id)
                if orm_predicate is not None
                else str(predicate.taxonomy_id)
            )
            clash = (
                session.query(PredicateORM.id)
                .filter(
                    PredicateORM.taxonomy_id == taxonomy_id,
                    PredicateORM.identifier == predicate.identifier,
                    PredicateORM.id != str(predicate.id),
                )
                .first()
            )
            if clash is not None:
                raise DuplicateEntityError(duplicate_message)

            now = datetime.now(timezone.utc)
            if orm_predicate is None:
                orm_predicate = map_predicate_to_orm(predicate)
                orm_predicate.created_at = predicate.created_at or now  # type: ignore[assignment]
                orm_predicate.last_modified = now  # type: ignore[assignment]
                orm_predicate.version = 1  # type: ignore[assignment]
                session.add(orm_predicate)
            else:
                orm_predicate.identifier = predicate.identifier  # type: ignore[assignment]
                orm_predicate.title = predicate.title  # type: ignore[assignment]
                orm_predicate.description = predicate.description  # type: ignore[assignment]
                orm_predicate.external_references = (  # type: ignore[assignment]
                    serialize_external_references(predicate.external_references)
                )
                orm_predicate.status = predicate.status.value  # type: ignore[assignment]
                orm_predicate.last_modified = now  # type: ignore[assignment]
                orm_predicate.version = orm_predicate.version + 1  # type: ignore[assignment]

            try:
                session.commit()
            except IntegrityError as e:
                session.rollback()
                if (
                    _extract_constraint_name_from_integrity_error(e)
                    == "uk_predicate_taxonomy_identifier"
                ):
                    raise DuplicateEntityError(duplicate_message) from e
                raise
            return map_orm_to_predicate(orm_predicate)

    def delete_predicate(self, predicate_id: str) -> bool:
        """
        Delete a predicate by ID.

        Returns:
            True if deleted, False if not found

        Raises:
            EntityInUseError: If a relationship type still uses it
        """
        with self.session_factory() as session:
            orm_predicate = session.get(PredicateORM, str(predicate_id))
            if orm_predicate is None:
                return False
            session.delete(orm_predicate)
            try:
                session.commit()
            except IntegrityError as e:
                session.rollback()
                raise EntityInUseError(
                    f"Predicate {predicate_id} is used by a relationship type"
                ) from e
            return True

    # ==================== PropertyDefinition CRUD ====================

    def get_property_definition(
        self, property_id: str, session: Session | None = None
    ) -> Optional[PropertyDefinition]:
        """
        Retrieve a property definition by ID.

        Args:
            property_id: UUID of the property definition
            session: Optional session to reuse (for internal calls from save_* methods)

        Returns:
            PropertyDefinition entity if found, None otherwise
        """
        close_session = False
        if session is None:
            session = self._get_session()
            close_session = True

        try:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == property_id,
                    OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION,
                )
                .first()
            )
            if orm_entity is None:
                return None
            return cast(PropertyDefinition, map_orm_to_domain(orm_entity))
        finally:
            if close_session:
                session.close()

    def list_property_definitions(
        self,
        is_relevant: Optional[bool] = None,
        limit: Optional[int] = 100,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        domain_class_id: Optional[str] = None,
        taxonomy_id: Optional[str] = None,
    ) -> list[PropertyDefinition]:
        """
        Retrieve property definitions with optional filtering, pagination, sorting, and text search.

        Args:
            is_relevant: Optional filter by relevance status
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (title, created_at, last_modified); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of property definition IDs to restrict results to
            domain_class_id: Optional class ID the property's domain must equal
            taxonomy_id: Optional taxonomy the property's predicate must belong to

        Returns:
            Sequence of PropertyDefinition entities
        """
        with self.session_factory() as session:
            q = self._property_definition_query(
                session, is_relevant, query, ids, domain_class_id, taxonomy_id
            )
            q = _apply_entity_sort(q, sort_by, sort_order)

            if limit is not None:
                q = q.limit(limit)
            orm_entities = q.offset(offset).all()
            return [cast(PropertyDefinition, map_orm_to_domain(e)) for e in orm_entities]

    @staticmethod
    def _property_definition_query(
        session: Session,
        is_relevant: Optional[bool],
        query: Optional[str],
        ids: Optional[list[str]],
        domain_class_id: Optional[str],
        taxonomy_id: Optional[str] = None,
    ) -> Any:
        """Base query for property definitions with the list/count filters applied."""
        q = session.query(OntologyEntity).filter(
            OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION
        )
        if is_relevant is not None:
            q = q.filter(OntologyEntity.is_relevant == is_relevant)
        if query:
            q = q.filter(_text_match(query))
        if ids is not None:
            q = q.filter(OntologyEntity.id.in_(set(ids)))
        if domain_class_id is not None:
            q = q.filter(OntologyEntity.domain_class_id == domain_class_id)
        if taxonomy_id is not None:
            q = q.join(PredicateORM, PredicateORM.id == OntologyEntity.predicate_id).filter(
                PredicateORM.taxonomy_id == str(taxonomy_id)
            )
        return q

    def count_property_definitions(
        self,
        is_relevant: Optional[bool] = None,
        query: Optional[str] = None,
        ids: Optional[list[str]] = None,
        domain_class_id: Optional[str] = None,
        taxonomy_id: Optional[str] = None,
    ) -> int:
        """
        Count property definitions, optionally filtered by relevance, text search, ids or domain.

        Args:
            is_relevant: Optional filter for relevant property definitions
            query: Case-insensitive "title or identifier contains" text filter
            ids: Optional list of property definition IDs to restrict the count to
            domain_class_id: Optional class ID the property's domain must equal
            taxonomy_id: Optional taxonomy the property's predicate must belong to

        Returns:
            Total count of property definitions
        """
        with self.session_factory() as session:
            q = self._property_definition_query(
                session, is_relevant, query, ids, domain_class_id, taxonomy_id
            )
            return int(q.count())

    def count_by_scheme(
        self, taxonomy_id: str, dataset_id: Optional[str] = None
    ) -> list[SchemeCounts]:
        """
        Count each concept scheme's classes, individuals and property definitions.

        Three grouped queries over the taxonomy's classes, independent of model size.

        Args:
            taxonomy_id: The taxonomy whose schemes to count
            dataset_id: Optional dataset whose individuals to count (all if None)

        Returns:
            One SchemeCounts per scheme in the taxonomy (zeros included), by title
        """
        cls = OntologyEntity
        prop = aliased(OntologyEntity)
        in_taxonomy = (cls.node_type == NodeType.CLASS, cls.taxonomy_id == taxonomy_id)
        with self.session_factory() as session:
            scheme_ids = [
                row[0]
                for row in (
                    session.query(cls.id)
                    .filter(
                        cls.node_type == NodeType.CONCEPT_SCHEME, cls.taxonomy_id == taxonomy_id
                    )
                    .order_by(cls.title)
                )
            ]
            class_counts = dict(
                session.query(cls.concept_scheme_id, func.count(cls.id))
                .filter(*in_taxonomy)
                .group_by(cls.concept_scheme_id)
                .all()
            )
            individual_query = (
                session.query(
                    cls.concept_scheme_id, func.count(func.distinct(IndividualClass.individual_id))
                )
                .join(IndividualClass, IndividualClass.class_id == cls.id)
                .filter(*in_taxonomy)
            )
            if dataset_id is not None:
                individual_query = individual_query.filter(
                    IndividualClass.individual_id.in_(_dataset_member_ids(session, dataset_id))
                )
            individual_counts = dict(individual_query.group_by(cls.concept_scheme_id).all())
            property_counts = dict(
                session.query(cls.concept_scheme_id, func.count(prop.id))
                .join(prop, prop.domain_class_id == cls.id)
                .filter(*in_taxonomy, prop.node_type == NodeType.PROPERTY_DEFINITION)
                .group_by(cls.concept_scheme_id)
                .all()
            )
        return [
            SchemeCounts(
                scheme_id=str(scheme_id),
                class_count=int(class_counts.get(scheme_id, 0)),
                individual_count=int(individual_counts.get(scheme_id, 0)),
                property_definition_count=int(property_counts.get(scheme_id, 0)),
            )
            for scheme_id in scheme_ids
        ]

    def count_by_class(
        self, concept_scheme_id: str, dataset_id: Optional[str] = None
    ) -> list[ClassCounts]:
        """
        Count each class's individuals, domain property definitions and outgoing relationships.

        Three grouped queries over the scheme's classes, independent of model size.

        Args:
            concept_scheme_id: The concept scheme whose classes to count
            dataset_id: Optional dataset whose individuals and relationships to count
                (all if None)

        Returns:
            One ClassCounts per class in the scheme (zeros included), by title
        """
        cls = OntologyEntity
        prop = aliased(OntologyEntity)
        in_scheme = (cls.node_type == NodeType.CLASS, cls.concept_scheme_id == concept_scheme_id)
        with self.session_factory() as session:
            class_ids = [
                row[0] for row in session.query(cls.id).filter(*in_scheme).order_by(cls.title)
            ]
            in_dataset = (
                ()
                if dataset_id is None
                else (IndividualClass.individual_id.in_(_dataset_member_ids(session, dataset_id)),)
            )
            individual_counts = dict(
                session.query(cls.id, func.count(IndividualClass.individual_id))
                .join(IndividualClass, IndividualClass.class_id == cls.id)
                .filter(*in_scheme, *in_dataset)
                .group_by(cls.id)
                .all()
            )
            relationship_counts = dict(
                session.query(cls.id, func.count(RelationshipORM.id))
                .join(IndividualClass, IndividualClass.class_id == cls.id)
                .join(RelationshipORM, RelationshipORM.source_id == IndividualClass.individual_id)
                .filter(*in_scheme, *in_dataset)
                .group_by(cls.id)
                .all()
            )
            property_counts = dict(
                session.query(cls.id, func.count(prop.id))
                .join(prop, prop.domain_class_id == cls.id)
                .filter(*in_scheme, prop.node_type == NodeType.PROPERTY_DEFINITION)
                .group_by(cls.id)
                .all()
            )
        return [
            ClassCounts(
                class_id=str(class_id),
                individual_count=int(individual_counts.get(class_id, 0)),
                property_definition_count=int(property_counts.get(class_id, 0)),
                relationship_count=int(relationship_counts.get(class_id, 0)),
            )
            for class_id in class_ids
        ]

    def find_references(self, entity_ids: Sequence[str]) -> list[EntityReference]:
        """
        Find rows that reference any of the given entities through a foreign key.

        Mirrors every foreign key into ontology_entities, so a caller can tell
        before a delete which rows CASCADE, SET NULL or RESTRICT would touch.

        Args:
            entity_ids: IDs of the entities that would be deleted

        Returns:
            One EntityReference per (dependent, referenced entity) pair
        """
        ids = list(dict.fromkeys(entity_ids))
        found: set[EntityReference] = set()
        with self.session_factory() as session:
            for start in range(0, len(ids), _SQLITE_IN_CHUNK):
                chunk = ids[start : start + _SQLITE_IN_CHUNK]
                for column in _ENTITY_REFERENCE_COLUMNS:
                    ref_col = getattr(OntologyEntity, column)
                    rows = session.query(
                        OntologyEntity.id, OntologyEntity.node_type, ref_col
                    ).filter(ref_col.in_(chunk), OntologyEntity.id != ref_col)
                    found.update(
                        EntityReference(ref, dep, str(getattr(kind, "value", kind)))
                        for dep, kind, ref in rows
                    )
                memberships = session.query(
                    IndividualClass.individual_id, IndividualClass.class_id
                ).filter(IndividualClass.class_id.in_(chunk))
                found.update(EntityReference(ref, dep, "individual") for dep, ref in memberships)
                for column in ("source_id", "target_id", "property_definition_id"):
                    ref_col = getattr(RelationshipORM, column)
                    rows = session.query(RelationshipORM.id, ref_col).filter(ref_col.in_(chunk))
                    found.update(EntityReference(ref, dep, "relationship") for dep, ref in rows)
                for column in ("domain_class_id", "range_class_id"):
                    ref_col = getattr(PropertyDefinitionORM, column)
                    rows = session.query(PropertyDefinitionORM.id, ref_col).filter(
                        ref_col.in_(chunk), PropertyDefinitionORM.id != ref_col
                    )
                    found.update(
                        EntityReference(ref, dep, "property_definition") for dep, ref in rows
                    )
                for column in ("class_id", "property_definition_id"):
                    ref_col = getattr(AttributeDefinitionORM, column)
                    rows = session.query(AttributeDefinitionORM.id, ref_col).filter(
                        ref_col.in_(chunk)
                    )
                    found.update(
                        EntityReference(ref, dep, "attribute_definition") for dep, ref in rows
                    )
        return sorted(found, key=lambda r: (r.referenced_id, r.dependent_kind, r.dependent_id))

    def count_property_definitions_referencing_class(self, class_id: str) -> int:
        """
        Count property definitions that reference a class as domain or range.

        Args:
            class_id: The ID of the class to check for references

        Returns:
            Count of property definitions with domain_class_id or range_class_id
            equal to class_id
        """
        with self.session_factory() as session:
            return (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION,
                    or_(
                        OntologyEntity.domain_class_id == class_id,
                        OntologyEntity.range_class_id == class_id,
                    ),
                )
                .count()
            )

    def get_by_identifier(self, identifier: str) -> Optional[Taxonomy | ConceptScheme | Class]:
        """
        Retrieve a Taxonomy, ConceptScheme, or Class by its globally-unique slug.

        Property definitions are intentionally excluded; use
        ``get_property_definition_by_identifier`` for those.

        Args:
            identifier: The slug-style identifier (e.g. 'tax_life')

        Returns:
            The matching domain entity, or None if no taxonomy/scheme/class owns it.
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.identifier == identifier,
                    OntologyEntity.node_type.in_(
                        (NodeType.TAXONOMY, NodeType.CONCEPT_SCHEME, NodeType.CLASS)
                    ),
                )
                .first()
            )
            if orm_entity is None:
                return None
            return cast(
                Optional[Taxonomy | ConceptScheme | Class],
                map_orm_to_domain(orm_entity),
            )

    def get_entity_titles(self, ids: list[str]) -> dict[str, str]:
        """
        Batch-read titles for ontology entities with a single ``IN`` query.

        Args:
            ids: Entity IDs to look up

        Returns:
            Mapping of entity ID to title; IDs that do not resolve are omitted
        """
        if not ids:
            return {}
        with self.session_factory() as session:
            rows = (
                session.query(OntologyEntity.id, OntologyEntity.title)
                .filter(OntologyEntity.id.in_({str(entity_id) for entity_id in ids}))
                .all()
            )
            return {str(entity_id): title for entity_id, title in rows}

    def get_property_definition_by_identifier(
        self, identifier: str
    ) -> Optional[PropertyDefinition]:
        """
        Retrieve a property definition by its identifier.

        Args:
            identifier: The identifier string to search for

        Returns:
            PropertyDefinition entity if found, None otherwise
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.identifier == identifier,
                    OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION,
                )
                .first()
            )
            if orm_entity is None:
                return None
            return cast(PropertyDefinition, map_orm_to_domain(orm_entity))

    def save_property_definition(self, prop: PropertyDefinition) -> PropertyDefinition:
        """
        Create or update a property definition.

        Args:
            prop: PropertyDefinition entity to save

        Returns:
            Saved PropertyDefinition entity

        Raises:
            ValueError: If title is empty or identifier is empty
            IdentifierConflictError: If identifier is not unique (duplicate detected)
        """
        if not prop.title or not prop.title.strip():
            raise ValueError("PropertyDefinition title cannot be empty")

        if not prop.identifier or not prop.identifier.strip():
            raise ValueError("PropertyDefinition identifier cannot be empty")

        # No autoflush: flush only at the commit below, where an IntegrityError is
        # mapped (an autoflush on the update path's lookup would raise it raw).
        # the 1.4 stubs type no_autoflush as optional
        with self.session_factory() as session, session.no_autoflush:  # type: ignore[union-attr]
            # Check identifier uniqueness (same session)
            existing = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.identifier == prop.identifier,
                    OntologyEntity.id != prop.id,
                    OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION,
                )
                .first()
            )
            if existing is not None:
                raise IdentifierConflictError(prop.identifier)

            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == prop.id,
                    OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION,
                )
                .first()
            )

            if orm_entity is None:
                # Create new
                orm_entity = map_domain_to_orm(prop)
                orm_entity.created_at = prop.created_at or datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = 1  # type: ignore[assignment]
                session.add(orm_entity)

                # Also create in property_definitions table for optimized queries
                prop_def_orm = PropertyDefinitionORM(
                    id=prop.id,
                    identifier=prop.identifier,
                    title=prop.title,
                    description=prop.description,
                    ontology_mapping=orm_entity.ontology_mapping,
                    domain_class_id=prop.domain_class_id,
                    range_class_id=prop.range_class_id,
                    is_relevant=prop.is_relevant,
                    created_at=orm_entity.created_at,
                    last_modified=datetime.now(timezone.utc),
                    version=1,
                )
                session.add(prop_def_orm)
            else:
                # Update existing in both tables
                mapped_orm = map_domain_to_orm(prop)
                orm_entity.title = prop.title  # type: ignore[assignment]
                orm_entity.description = prop.description  # type: ignore[assignment]
                orm_entity.predicate_id = prop.predicate_id  # type: ignore[assignment]
                orm_entity.identifier = prop.identifier  # type: ignore[assignment]
                orm_entity.ontology_mapping = (
                    mapped_orm.ontology_mapping
                )  # type: ignore[assignment]
                orm_entity.domain_class_id = prop.domain_class_id  # type: ignore[assignment]
                orm_entity.range_class_id = prop.range_class_id  # type: ignore[assignment]
                orm_entity.derived = prop.derived  # type: ignore[assignment]
                orm_entity.min_per_source = prop.min_per_source  # type: ignore[assignment]
                orm_entity.max_per_source = prop.max_per_source  # type: ignore[assignment]
                orm_entity.max_per_target = prop.max_per_target  # type: ignore[assignment]
                orm_entity.hierarchy = prop.hierarchy  # type: ignore[assignment]
                orm_entity.symmetric = prop.symmetric  # type: ignore[assignment]
                orm_entity.external_references = (
                    mapped_orm.external_references
                )  # type: ignore[assignment]
                orm_entity.is_relevant = prop.is_relevant  # type: ignore[assignment]
                orm_entity.lexical_senses = mapped_orm.lexical_senses  # type: ignore[assignment]
                orm_entity.status = prop.status.value  # type: ignore[assignment]
                orm_entity.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_entity.version = orm_entity.version + 1  # type: ignore[assignment]

                # Also update in property_definitions table
                prop_def_orm_maybe = (
                    session.query(PropertyDefinitionORM)
                    .filter(PropertyDefinitionORM.id == prop.id)
                    .first()
                )
                if prop_def_orm_maybe:
                    prop_def_orm_maybe.title = prop.title  # type: ignore[assignment]
                    prop_def_orm_maybe.description = prop.description  # type: ignore[assignment]
                    prop_def_orm_maybe.identifier = prop.identifier  # type: ignore[assignment]
                    prop_def_orm_maybe.ontology_mapping = (  # type: ignore[assignment]
                        mapped_orm.ontology_mapping
                    )
                    prop_def_orm_maybe.domain_class_id = (
                        prop.domain_class_id  # type: ignore[assignment]
                    )
                    prop_def_orm_maybe.range_class_id = (
                        prop.range_class_id  # type: ignore[assignment]
                    )
                    prop_def_orm_maybe.is_relevant = prop.is_relevant  # type: ignore[assignment]
                    prop_def_orm_maybe.last_modified = datetime.now(
                        timezone.utc
                    )  # type: ignore[assignment]
                    prop_def_orm_maybe.version = (
                        prop_def_orm_maybe.version + 1  # type: ignore[assignment]
                    )

            try:
                session.commit()
            except IntegrityError as e:
                session.rollback()
                logger.error(
                    f"Database integrity error when saving property definition {prop.id}: {e}"
                )
                constraint_name = _extract_constraint_name_from_integrity_error(e)
                if constraint_name == "identifier":
                    raise IdentifierConflictError(prop.identifier) from e
                raise e

            # canonical_predicate is read through predicate_id; reload it
            session.refresh(orm_entity, ["canonical_predicate"])
            return cast(PropertyDefinition, map_orm_to_domain(orm_entity))

    def delete_property_definition(self, property_id: str) -> bool:
        """
        Delete a property definition.

        Relationships reference the property with ON DELETE RESTRICT, so a
        property that is still in use cannot be deleted.

        Args:
            property_id: UUID of the property definition

        Returns:
            True if deleted, False if not found

        Raises:
            EntityInUseError: If relationships still reference the property
        """
        with self.session_factory() as session:
            orm_entity = (
                session.query(OntologyEntity)
                .filter(
                    OntologyEntity.id == property_id,
                    OntologyEntity.node_type == NodeType.PROPERTY_DEFINITION,
                )
                .first()
            )

            if orm_entity is None:
                return False

            # Also delete from property_definitions table
            session.query(PropertyDefinitionORM).filter(
                PropertyDefinitionORM.id == property_id
            ).delete()

            session.delete(orm_entity)
            try:
                session.commit()
            except IntegrityError as exc:
                # relationships.property_definition_id is ON DELETE RESTRICT
                session.rollback()
                raise EntityInUseError(
                    f"PropertyDefinition '{property_id}' is in use by relationships"
                ) from exc
            return True

    # ==================== Relationship CRUD ====================

    def get_relationship(self, relationship_id: str) -> Optional[Relationship]:
        """
        Retrieve a relationship by ID.

        Args:
            relationship_id: UUID of the relationship

        Returns:
            Relationship entity if found, None otherwise
        """
        with self.session_factory() as session:
            orm_rel = (
                session.query(RelationshipORM).filter(RelationshipORM.id == relationship_id).first()
            )

            if orm_rel is None:
                return None

            return map_relationship_orm_to_domain(orm_rel)

    def list_relationships(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        property_id: Optional[str] = None,
        limit: Optional[int] = 100,
        offset: int = 0,
        sort_by: Optional[str] = None,
        sort_order: Literal["asc", "desc"] = "asc",
        query: Optional[str] = None,
        dataset_id: Optional[str] = None,
    ) -> list[Relationship]:
        """
        List relationships with optional filtering, pagination, sorting, and text search.

        Args:
            source_id: Optional source entity ID to filter by
            target_id: Optional target entity ID to filter by
            property_id: Optional property definition ID to filter by
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            sort_by: Field to sort by (created_at); None for default
            sort_order: Sort direction (asc or desc)
            query: Case-insensitive text matched against the source title, target title,
                or property definition title/identifier
            dataset_id: Optional dataset to filter by (the source individual's)

        Returns:
            Sequence of Relationship entities
        """
        with self.session_factory() as session:
            q = self._relationship_query(
                session, source_id, target_id, property_id, query, dataset_id
            )

            # Only created_at is sortable; id keeps offset pagination stable.
            if sort_order.lower() == "desc":
                q = q.order_by(RelationshipORM.created_at.desc(), RelationshipORM.id.desc())
            else:
                q = q.order_by(RelationshipORM.created_at.asc(), RelationshipORM.id.asc())

            if limit is not None:
                q = q.limit(limit)
            orm_rels = q.offset(offset).all()
            return [map_relationship_orm_to_domain(r) for r in orm_rels]

    def _relationship_query(
        self,
        session: Session,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        property_id: Optional[str] = None,
        query: Optional[str] = None,
        dataset_id: Optional[str] = None,
    ) -> Any:
        """Build the filtered relationship query shared by list and count."""
        q = session.query(RelationshipORM)
        if dataset_id is not None:
            # A relationship belongs to its source individual's dataset.
            in_dataset = session.query(OntologyEntity.id).filter(
                OntologyEntity.dataset_id == dataset_id
            )
            q = q.filter(RelationshipORM.source_id.in_(in_dataset))
        if source_id is not None:
            q = q.filter(RelationshipORM.source_id == source_id)
        if target_id is not None:
            q = q.filter(RelationshipORM.target_id == target_id)
        if property_id is not None:
            q = q.filter(RelationshipORM.property_definition_id == property_id)
        if query:
            # Subqueries (not joins) so each relationship appears at most once.
            matching_ids = session.query(OntologyEntity.id).filter(_text_match(query))
            q = q.filter(
                or_(
                    RelationshipORM.source_id.in_(matching_ids),
                    RelationshipORM.target_id.in_(matching_ids),
                    RelationshipORM.property_definition_id.in_(matching_ids),
                )
            )
        return q

    def count_relationships(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        property_id: Optional[str] = None,
        query: Optional[str] = None,
        dataset_id: Optional[str] = None,
    ) -> int:
        """
        Count relationships, optionally filtered by source, target, property, text or dataset.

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
        with self.session_factory() as session:
            q = self._relationship_query(
                session, source_id, target_id, property_id, query, dataset_id
            )
            return int(q.count())

    def save_relationship(self, rel: Relationship) -> Relationship:
        """
        Create or update a relationship.

        Validates that source, target, and property definition all exist.

        Args:
            rel: Relationship entity to save

        Returns:
            Saved Relationship entity

        Raises:
            ValueError: If source, target, or property definition doesn't exist,
                       or if source == target
            DuplicateEntityError: If a relationship with this (source_id, target_id,
                                 property_definition_id) triple already exists
            DatasetMismatchError: If source and target are individuals of different datasets
        """
        if rel.source_id == rel.target_id:
            raise ValueError("A relationship cannot have the same source and target")

        with self.session_factory() as session:
            # Verify source exists (same session)
            source = (
                session.query(OntologyEntity).filter(OntologyEntity.id == rel.source_id).first()
            )
            if source is None:
                raise ValueError(f"Source entity {rel.source_id} does not exist")

            # Verify target exists (same session)
            target = (
                session.query(OntologyEntity).filter(OntologyEntity.id == rel.target_id).first()
            )
            if target is None:
                raise ValueError(f"Target entity {rel.target_id} does not exist")
            if (
                source.dataset_id is not None
                and target.dataset_id is not None
                and source.dataset_id != target.dataset_id
            ):
                raise DatasetMismatchError(
                    f"'{source.title}' and '{target.title}' are in different datasets;"
                    " a relationship cannot cross datasets"
                )

            # Verify property definition exists (same session)
            prop_def = self.get_property_definition(rel.property_definition_id, session)
            if prop_def is None:
                raise ValueError(f"Property definition {rel.property_definition_id} does not exist")

            orm_rel = session.query(RelationshipORM).filter(RelationshipORM.id == rel.id).first()

            if orm_rel is None:
                # Create new (always create, never update, due to immutable created_at)
                orm_rel = map_relationship_domain_to_orm(rel)
                session.add(orm_rel)
            else:
                # Update (created_at is immutable). Flagged, because the JSON column
                # compares with ==, which takes True for 1.
                orm_rel.source_id = rel.source_id  # type: ignore[assignment]
                orm_rel.target_id = rel.target_id  # type: ignore[assignment]
                orm_rel.property_definition_id = (
                    rel.property_definition_id  # type: ignore[assignment]
                )
                orm_rel.attributes = dict(rel.attributes)  # type: ignore[assignment]
                flag_modified(orm_rel, "attributes")

            try:
                session.commit()
            except IntegrityError as e:
                session.rollback()
                logger.error(f"Database integrity error when saving relationship {rel.id}: {e}")
                constraint_name = _extract_constraint_name_from_integrity_error(e)
                if constraint_name == "uk_relationship_triple":
                    raise DuplicateEntityError(
                        f"Relationship with (source_id, target_id, property_definition_id) = "
                        f"({rel.source_id}, {rel.target_id}, "
                        f"{rel.property_definition_id}) already exists"
                    ) from e
                raise e

            return map_relationship_orm_to_domain(orm_rel)

    def delete_relationship(self, relationship_id: str) -> bool:
        """
        Delete a relationship.

        Args:
            relationship_id: UUID of the relationship

        Returns:
            True if deleted, False if not found
        """
        with self.session_factory() as session:
            orm_rel = (
                session.query(RelationshipORM).filter(RelationshipORM.id == relationship_id).first()
            )

            if orm_rel is None:
                return False

            session.delete(orm_rel)
            session.commit()
            return True

    # ==================== AttributeDefinition CRUD ====================

    def get_dataset(self, dataset_id: str) -> Optional[Dataset]:
        """
        Retrieve a dataset by ID.

        Args:
            dataset_id: UUID of the dataset

        Returns:
            Dataset entity if found, None otherwise
        """
        with self.session_factory() as session:
            orm_dataset = session.get(DatasetORM, dataset_id)
            return None if orm_dataset is None else _dataset_from_orm(orm_dataset)

    def list_datasets(self, taxonomy_id: Optional[str] = None) -> list[Dataset]:
        """
        List datasets, optionally those of one taxonomy, by title.

        Args:
            taxonomy_id: Optional taxonomy to filter by

        Returns:
            List of Dataset entities
        """
        with self.session_factory() as session:
            q = session.query(DatasetORM)
            if taxonomy_id is not None:
                q = q.filter(DatasetORM.taxonomy_id == taxonomy_id)
            return [_dataset_from_orm(d) for d in q.order_by(DatasetORM.title, DatasetORM.id)]

    def save_dataset(self, dataset: Dataset) -> Dataset:
        """
        Create or update a dataset.

        Args:
            dataset: Dataset entity to save

        Returns:
            Saved Dataset entity

        Raises:
            DuplicateEntityError: If the taxonomy already has a dataset with this identifier
        """
        now = datetime.now(timezone.utc)
        with self.session_factory() as session:
            orm_dataset = session.get(DatasetORM, dataset.id)
            if orm_dataset is None:
                orm_dataset = DatasetORM(
                    id=dataset.id,
                    taxonomy_id=dataset.taxonomy_id,
                    created_at=dataset.created_at or now,
                )
                session.add(orm_dataset)
            orm_dataset.identifier = dataset.identifier  # type: ignore[assignment]
            orm_dataset.title = dataset.title  # type: ignore[assignment]
            orm_dataset.yields_to_schema = dataset.yields_to_schema  # type: ignore[assignment]
            orm_dataset.last_modified = now  # type: ignore[assignment]
            try:
                session.commit()
            except IntegrityError as e:
                session.rollback()
                if _extract_constraint_name_from_integrity_error(e) == (
                    "uk_dataset_taxonomy_identifier"
                ):
                    raise DuplicateEntityError(
                        f"The taxonomy already has a dataset '{dataset.identifier}'"
                    ) from e
                raise
            return _dataset_from_orm(orm_dataset)

    def delete_dataset(self, dataset_id: str) -> bool:
        """
        Delete a dataset (its individuals cascade; callers delete them first).

        Args:
            dataset_id: UUID of the dataset

        Returns:
            True if deleted, False if not found
        """
        with self.session_factory() as session:
            orm_dataset = session.get(DatasetORM, dataset_id)
            if orm_dataset is None:
                return False
            session.delete(orm_dataset)
            session.commit()
            return True

    def get_attribute_definition(
        self, attribute_definition_id: str
    ) -> Optional[AttributeDefinition]:
        """
        Retrieve an attribute definition by ID.

        Args:
            attribute_definition_id: UUID of the attribute definition

        Returns:
            AttributeDefinition entity if found, None otherwise
        """
        with self.session_factory() as session:
            orm_attr = (
                session.query(AttributeDefinitionORM)
                .filter(AttributeDefinitionORM.id == attribute_definition_id)
                .first()
            )

            if orm_attr is None:
                return None

            return self._map_attribute_definition_orm_to_domain(orm_attr)

    def list_attribute_definitions(
        self,
        class_id: Optional[str] = None,
        limit: Optional[int] = 100,
        offset: int = 0,
        property_definition_id: Optional[str] = None,
    ) -> list[AttributeDefinition]:
        """
        List attribute definitions, optionally filtered by owner and ordered by sort_order.

        Args:
            class_id: Optional class ID to filter by
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            property_definition_id: Optional relationship type whose edge attributes to list

        Returns:
            Sequence of AttributeDefinition entities, ordered by sort_order
        """
        with self.session_factory() as session:
            query = session.query(AttributeDefinitionORM)

            if class_id is not None:
                query = query.filter(AttributeDefinitionORM.class_id == str(class_id))
            if property_definition_id is not None:
                query = query.filter(
                    AttributeDefinitionORM.property_definition_id == str(property_definition_id)
                )

            query = query.order_by(AttributeDefinitionORM.sort_order)

            if limit is not None:
                query = query.limit(limit)

            orm_attrs = query.offset(offset).all()
            return [self._map_attribute_definition_orm_to_domain(a) for a in orm_attrs]

    def save_attribute_definition(self, attr_def: AttributeDefinition) -> AttributeDefinition:
        """
        Create or update an attribute definition.

        Validates that its owner (a class, or a relationship type for an edge
        attribute) exists and enforces a unique identifier per owner.

        Args:
            attr_def: AttributeDefinition entity to save

        Returns:
            Saved AttributeDefinition entity

        Raises:
            ValueError: If title is empty or the owner doesn't exist
            DuplicateEntityError: If the owner already has an attribute with the identifier
        """
        if not attr_def.title or not attr_def.title.strip():
            raise ValueError("AttributeDefinition title cannot be empty")

        if not attr_def.identifier or not attr_def.identifier.strip():
            raise ValueError("AttributeDefinition identifier cannot be empty")

        if attr_def.class_id is not None:
            owner_column, owner_id = AttributeDefinitionORM.class_id, attr_def.class_id
            owner_label = "class_id"
        else:
            owner_column = AttributeDefinitionORM.property_definition_id
            owner_id = cast(str, attr_def.property_definition_id)
            owner_label = "property_definition_id"
        duplicate_message = (
            f"AttributeDefinition with ({owner_label}, identifier) = "
            f"({owner_id}, {attr_def.identifier}) already exists"
        )

        with self.session_factory() as session:
            # Verify the owner exists
            if attr_def.class_id is not None:
                if self.get_class(attr_def.class_id, session) is None:
                    raise ValueError(f"Parent class {attr_def.class_id} does not exist")
            elif self.get_property_definition(owner_id, session) is None:
                raise ValueError(f"Relationship type {owner_id} does not exist")

            # Check uniqueness of (owner, identifier) for other attribute definitions
            existing = (
                session.query(AttributeDefinitionORM)
                .filter(
                    owner_column == str(owner_id),
                    AttributeDefinitionORM.identifier == attr_def.identifier,
                    AttributeDefinitionORM.id != attr_def.id,
                )
                .first()
            )
            if existing is not None:
                raise DuplicateEntityError(duplicate_message)

            orm_attr = (
                session.query(AttributeDefinitionORM)
                .filter(AttributeDefinitionORM.id == attr_def.id)
                .first()
            )

            if orm_attr is None:
                # Create new
                orm_attr = self._map_attribute_definition_domain_to_orm(attr_def)
                orm_attr.created_at = attr_def.created_at or datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_attr.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_attr.version = 1  # type: ignore[assignment]
                session.add(orm_attr)
            else:
                # Update existing
                orm_attr.class_id = attr_def.class_id  # type: ignore[assignment]
                orm_attr.property_definition_id = attr_def.property_definition_id  # type: ignore
                orm_attr.identifier = attr_def.identifier  # type: ignore[assignment]
                orm_attr.title = attr_def.title  # type: ignore[assignment]
                orm_attr.datatype = attr_def.datatype  # type: ignore[assignment]
                orm_attr.description = attr_def.description  # type: ignore[assignment]
                orm_attr.is_required = attr_def.is_required  # type: ignore[assignment]
                orm_attr.allowed_values = attr_def.allowed_values  # type: ignore[assignment]
                orm_attr.default_value = attr_def.default_value  # type: ignore[assignment]
                orm_attr.sort_order = attr_def.sort_order  # type: ignore[assignment]
                orm_attr.external_references = serialize_external_references(
                    attr_def.external_references
                )  # type: ignore[assignment]
                orm_attr.status = attr_def.status.value  # type: ignore[assignment]
                orm_attr.source_run_id = attr_def.source_run_id  # type: ignore[assignment]
                orm_attr.last_modified = datetime.now(timezone.utc)  # type: ignore[assignment]
                orm_attr.version = orm_attr.version + 1  # type: ignore[assignment]

            try:
                session.commit()
            except IntegrityError as e:
                session.rollback()
                logger.error(
                    f"Database integrity error when saving attribute definition {attr_def.id}: {e}"
                )
                constraint_name = _extract_constraint_name_from_integrity_error(e)
                if constraint_name in (
                    "uk_attribute_class_identifier",
                    "uk_attribute_property_identifier",
                ):
                    raise DuplicateEntityError(duplicate_message) from e
                raise e

            return self._map_attribute_definition_orm_to_domain(orm_attr)

    def delete_attribute_definition(self, attribute_definition_id: str) -> bool:
        """
        Delete an attribute definition by ID.

        Args:
            attribute_definition_id: UUID of the attribute definition

        Returns:
            True if deleted, False if not found
        """
        with self.session_factory() as session:
            orm_attr = (
                session.query(AttributeDefinitionORM)
                .filter(AttributeDefinitionORM.id == attribute_definition_id)
                .first()
            )

            if orm_attr is None:
                return False

            session.delete(orm_attr)
            session.commit()
            return True

    def count_attribute_definitions(self, class_id: Optional[str] = None) -> int:
        """
        Count attribute definitions, optionally those of one class.

        Args:
            class_id: Optional class ID to filter by

        Returns:
            Total count of attribute definitions (class and edge attributes when
            class_id is None)
        """
        with self.session_factory() as session:
            query = session.query(AttributeDefinitionORM)

            if class_id is not None:
                query = query.filter(AttributeDefinitionORM.class_id == str(class_id))

            return query.count()

    # ==================== Utility Methods ====================

    def get_all_entities_and_relationships(
        self,
    ) -> tuple[list[Any], list[Relationship]]:
        """
        Retrieve all entities and relationships for graph analysis.

        Returns:
            Tuple of (entities sequence, relationships sequence)
        """
        with self.session_factory() as session:
            all_orm_entities = session.query(OntologyEntity).all()
            entities: list[Any] = []
            for e in all_orm_entities:
                # Use helper for Individuals to ensure class_ids are loaded
                if e.node_type == NodeType.INDIVIDUAL:
                    entities.append(self._build_individual_from_orm(e, session))
                else:
                    entities.append(map_orm_to_domain(e))

            all_orm_rels = session.query(RelationshipORM).all()
            relationships = [map_relationship_orm_to_domain(r) for r in all_orm_rels]

            return entities, relationships

    # ==================== Helper Methods ====================

    def _build_individual_from_orm(
        self, orm_entity: OntologyEntity, session: Session
    ) -> Individual:
        """
        Build an Individual domain entity from an ORM entity and join table data.

        Loads the ordered list of parent classes from the IndividualClass join table
        and constructs the Individual entity.

        Args:
            orm_entity: The ORM OntologyEntity (must be of type INDIVIDUAL)
            session: SQLAlchemy session to use for loading join table data

        Returns:
            Individual domain entity with populated class_ids
        """
        # Load class_ids from join table in order
        class_memberships = (
            session.query(IndividualClass)
            .filter(IndividualClass.individual_id == orm_entity.id)
            .order_by(IndividualClass.position)
            .all()
        )
        class_ids: list[str] = [cast(str, membership.class_id) for membership in class_memberships]

        # Create Individual directly with loaded class_ids
        return Individual(
            id=cast(str, orm_entity.id),
            class_ids=class_ids,
            title=cast(str, orm_entity.title),
            description=cast(str | None, orm_entity.description),
            created_at=cast(datetime | None, orm_entity.created_at),
            last_modified=cast(datetime | None, orm_entity.last_modified),
            version=cast(int, orm_entity.version),
            status=Status(cast(str, orm_entity.status)),
            source_run_id=cast(str | None, orm_entity.source_run_id),
            data_properties=deserialize_data_properties(
                cast(list[dict[str, Any]], orm_entity.data_properties) or []
            ),
            external_references=deserialize_external_references(
                cast(list[dict[str, Any]], orm_entity.external_references) or []
            ),
            dataset_id=cast(str | None, orm_entity.dataset_id),
        )

    def _would_create_cycle(
        self, class_id: str, potential_parent_id: str, session: Session
    ) -> bool:
        """
        Check if adding parent_id as parent of class_id would create a cycle.

        Walks up the parent chain from potential_parent to see if class_id exists.

        Args:
            class_id: ID of the class to be updated
            potential_parent_id: ID of the proposed parent
            session: SQLAlchemy session to use for lookups

        Returns:
            True if adding this parent would create a cycle, False otherwise
        """
        visited: set[str] = set()
        current: str | None = potential_parent_id

        while current is not None:
            if current in visited:
                # Cycle detected in existing data
                return True

            if current == class_id:
                # Would create a cycle
                return True

            visited.add(current)

            # Get parent of current (using passed session, not creating new one)
            parent_class = self.get_class(current, session)
            if parent_class is None:
                break

            current = parent_class.parent_class_id

        return False

    def _map_attribute_definition_orm_to_domain(
        self, orm_attr: AttributeDefinitionORM
    ) -> AttributeDefinition:
        """
        Map an ORM AttributeDefinition to a domain AttributeDefinition.

        Args:
            orm_attr: The ORM AttributeDefinition

        Returns:
            Domain AttributeDefinition entity
        """
        return AttributeDefinition(
            id=cast(str, orm_attr.id),
            class_id=cast(str | None, orm_attr.class_id),
            property_definition_id=cast(str | None, orm_attr.property_definition_id),
            identifier=cast(str, orm_attr.identifier),
            title=cast(str, orm_attr.title),
            datatype=DataType(cast(str, orm_attr.datatype)),
            description=cast(str | None, orm_attr.description),
            is_required=cast(bool, orm_attr.is_required),
            allowed_values=cast(list[str] | None, orm_attr.allowed_values),
            default_value=cast(str | None, orm_attr.default_value),
            sort_order=cast(int, orm_attr.sort_order),
            external_references=deserialize_external_references(
                cast(list[dict[str, Any]], orm_attr.external_references) or []
            ),
            created_at=cast(datetime | None, orm_attr.created_at),
            last_modified=cast(datetime | None, orm_attr.last_modified),
            version=cast(int, orm_attr.version),
            status=Status(cast(str, orm_attr.status)),
            source_run_id=cast(str | None, orm_attr.source_run_id),
        )

    def _map_attribute_definition_domain_to_orm(
        self, attr_def: AttributeDefinition
    ) -> AttributeDefinitionORM:
        """
        Map a domain AttributeDefinition to an ORM AttributeDefinition.

        Args:
            attr_def: The domain AttributeDefinition

        Returns:
            ORM AttributeDefinition entity
        """
        return AttributeDefinitionORM(
            id=attr_def.id,
            class_id=attr_def.class_id,
            property_definition_id=attr_def.property_definition_id,
            identifier=attr_def.identifier,
            title=attr_def.title,
            datatype=attr_def.datatype,
            description=attr_def.description,
            is_required=attr_def.is_required,
            allowed_values=attr_def.allowed_values,
            default_value=attr_def.default_value,
            sort_order=attr_def.sort_order,
            external_references=serialize_external_references(attr_def.external_references),
            status=attr_def.status.value,
            source_run_id=attr_def.source_run_id,
        )

    # ==================== Async Methods ====================

    async def get_taxonomy_async(self, taxonomy_id: str) -> Optional[Taxonomy]:
        """
        Retrieve a taxonomy by ID (async version).

        Args:
            taxonomy_id: UUID of the taxonomy

        Returns:
            Taxonomy entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_taxonomy, taxonomy_id)

    async def list_taxonomies_async(self) -> list[Taxonomy]:
        """
        Retrieve all taxonomies (async version).

        Returns:
            Sequence of Taxonomy entities
        """
        return await run_sync_in_executor(self.list_taxonomies)

    async def save_taxonomy_async(self, taxonomy: Taxonomy) -> Taxonomy:
        """
        Create or update a taxonomy (async version).

        Args:
            taxonomy: Taxonomy entity to save

        Returns:
            Saved Taxonomy entity (with timestamps set)
        """
        return await run_sync_in_executor(self.save_taxonomy, taxonomy)

    async def delete_taxonomy_async(self, taxonomy_id: str) -> bool:
        """
        Delete a taxonomy and all its children (async version).

        Args:
            taxonomy_id: UUID of the taxonomy

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_taxonomy, taxonomy_id)

    async def get_concept_scheme_async(self, concept_scheme_id: str) -> Optional[ConceptScheme]:
        """
        Retrieve a concept scheme by ID (async version).

        Args:
            concept_scheme_id: UUID of the concept scheme

        Returns:
            ConceptScheme entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_concept_scheme, concept_scheme_id)

    async def list_concept_schemes_async(
        self, taxonomy_id: Optional[str] = None
    ) -> list[ConceptScheme]:
        """
        List concept schemes (async version).

        Args:
            taxonomy_id: Optional taxonomy ID to filter by

        Returns:
            Sequence of ConceptScheme entities
        """
        return await run_sync_in_executor(self.list_concept_schemes, taxonomy_id)

    async def save_concept_scheme_async(self, scheme: ConceptScheme) -> ConceptScheme:
        """
        Create or update a concept scheme (async version).

        Args:
            scheme: ConceptScheme entity to save

        Returns:
            Saved ConceptScheme entity
        """
        return await run_sync_in_executor(self.save_concept_scheme, scheme)

    async def delete_concept_scheme_async(self, concept_scheme_id: str) -> bool:
        """
        Delete a concept scheme and all its classes (async version).

        Args:
            concept_scheme_id: UUID of the concept scheme

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_concept_scheme, concept_scheme_id)

    async def get_class_async(self, class_id: str) -> Optional[Class]:
        """
        Retrieve a class by ID (async version).

        Args:
            class_id: UUID of the class

        Returns:
            Class entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_class, class_id)

    async def list_classes_async(
        self,
        concept_scheme_id: Optional[str] = None,
        parent_class_id: Optional[str] = None,
        limit: int | None = 100,
        offset: int = 0,
    ) -> list[Class]:
        """
        List classes (async version).

        Args:
            concept_scheme_id: Optional concept scheme ID to filter by
            parent_class_id: Optional parent class ID to filter by
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            Sequence of Class entities
        """
        return await run_sync_in_executor(
            self.list_classes, concept_scheme_id, parent_class_id, limit, offset
        )

    async def count_classes_async(
        self,
        concept_scheme_id: Optional[str] = None,
        parent_class_id: Optional[str] = None,
    ) -> int:
        """
        Count classes matching optional filters (async version).

        Args:
            concept_scheme_id: Optional concept scheme ID to filter by
            parent_class_id: Optional parent class ID to filter by

        Returns:
            Number of matching Class entities
        """
        return await run_sync_in_executor(self.count_classes, concept_scheme_id, parent_class_id)

    async def save_class_async(self, cls: Class) -> Class:
        """
        Create or update a class (async version).

        Args:
            cls: Class entity to save

        Returns:
            Saved Class entity
        """
        return await run_sync_in_executor(self.save_class, cls)

    async def delete_class_async(self, class_id: str) -> bool:
        """
        Delete a class and all its children (async version).

        Args:
            class_id: UUID of the class

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_class, class_id)

    async def search_classes_async(self, criteria: SearchCriteria) -> list[Class]:
        """
        Search classes by text and optional filters (async version).

        Args:
            criteria: SearchCriteria with query, filters, and pagination

        Returns:
            Sequence of matching Class entities
        """
        return await run_sync_in_executor(self.search_classes, criteria)

    async def get_individual_async(self, individual_id: str) -> Optional[Individual]:
        """
        Retrieve an individual by ID (async version).

        Args:
            individual_id: UUID of the individual

        Returns:
            Individual entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_individual, individual_id)

    async def list_individuals_async(
        self,
        class_id: Optional[str] = None,
        limit: int | None = 100,
        offset: int = 0,
    ) -> list[Individual]:
        """
        List individuals (async version).

        Args:
            class_id: Optional class ID to filter by
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip

        Returns:
            Sequence of Individual entities
        """
        return await run_sync_in_executor(self.list_individuals, class_id, limit, offset)

    async def save_individual_async(self, individual: Individual) -> Individual:
        """
        Create or update an individual (async version).

        Args:
            individual: Individual entity to save

        Returns:
            Saved Individual entity
        """
        return await run_sync_in_executor(self.save_individual, individual)

    async def delete_individual_async(self, individual_id: str) -> bool:
        """
        Delete an individual (async version).

        Args:
            individual_id: UUID of the individual

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_individual, individual_id)

    async def get_property_definition_async(self, property_id: str) -> Optional[PropertyDefinition]:
        """
        Retrieve a property definition by ID (async version).

        Args:
            property_id: UUID of the property definition

        Returns:
            PropertyDefinition entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_property_definition, property_id)

    async def list_property_definitions_async(
        self,
        is_relevant: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PropertyDefinition]:
        """
        Retrieve all property definitions (async version).

        Args:
            is_relevant: Optional filter by relevance status
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            Sequence of PropertyDefinition entities
        """
        return await run_sync_in_executor(
            self.list_property_definitions, is_relevant, limit, offset
        )

    async def get_property_definition_by_identifier_async(
        self, identifier: str
    ) -> Optional[PropertyDefinition]:
        """
        Retrieve a property definition by its identifier (async version).

        Args:
            identifier: The identifier string to search for

        Returns:
            PropertyDefinition entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_property_definition_by_identifier, identifier)

    async def save_property_definition_async(self, prop: PropertyDefinition) -> PropertyDefinition:
        """
        Create or update a property definition (async version).

        Args:
            prop: PropertyDefinition entity to save

        Returns:
            Saved PropertyDefinition entity
        """
        return await run_sync_in_executor(self.save_property_definition, prop)

    async def delete_property_definition_async(self, property_id: str) -> bool:
        """
        Delete a property definition (async version).

        Args:
            property_id: UUID of the property definition

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_property_definition, property_id)

    async def get_relationship_async(self, relationship_id: str) -> Optional[Relationship]:
        """
        Retrieve a relationship by ID (async version).

        Args:
            relationship_id: UUID of the relationship

        Returns:
            Relationship entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_relationship, relationship_id)

    async def list_relationships_async(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        property_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Relationship]:
        """
        List relationships (async version).

        Args:
            source_id: Optional source entity ID to filter by
            target_id: Optional target entity ID to filter by
            property_id: Optional property definition ID to filter by
            limit: Maximum number of results to return
            offset: Number of results to skip

        Returns:
            Sequence of Relationship entities
        """
        return await run_sync_in_executor(
            self.list_relationships, source_id, target_id, property_id, limit, offset
        )

    async def save_relationship_async(self, rel: Relationship) -> Relationship:
        """
        Create or update a relationship (async version).

        Args:
            rel: Relationship entity to save

        Returns:
            Saved Relationship entity
        """
        return await run_sync_in_executor(self.save_relationship, rel)

    async def delete_relationship_async(self, relationship_id: str) -> bool:
        """
        Delete a relationship (async version).

        Args:
            relationship_id: UUID of the relationship

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_relationship, relationship_id)

    async def get_attribute_definition_async(
        self, attribute_definition_id: str
    ) -> Optional[AttributeDefinition]:
        """
        Retrieve an attribute definition by ID (async version).

        Args:
            attribute_definition_id: UUID of the attribute definition

        Returns:
            AttributeDefinition entity if found, None otherwise
        """
        return await run_sync_in_executor(self.get_attribute_definition, attribute_definition_id)

    async def list_attribute_definitions_async(
        self,
        class_id: Optional[str] = None,
        limit: Optional[int] = 100,
        offset: int = 0,
        property_definition_id: Optional[str] = None,
    ) -> list[AttributeDefinition]:
        """
        List attribute definitions, optionally filtered by owner (async version).

        Args:
            class_id: Optional class ID to filter by
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            property_definition_id: Optional relationship type whose edge attributes to list

        Returns:
            Sequence of AttributeDefinition entities
        """
        return await run_sync_in_executor(
            self.list_attribute_definitions, class_id, limit, offset, property_definition_id
        )

    async def save_attribute_definition_async(
        self, attr_def: AttributeDefinition
    ) -> AttributeDefinition:
        """
        Create or update an attribute definition (async version).

        Args:
            attr_def: AttributeDefinition entity to save

        Returns:
            Saved AttributeDefinition entity
        """
        return await run_sync_in_executor(self.save_attribute_definition, attr_def)

    async def delete_attribute_definition_async(self, attribute_definition_id: str) -> bool:
        """
        Delete an attribute definition by ID (async version).

        Args:
            attribute_definition_id: UUID of the attribute definition

        Returns:
            True if deleted, False if not found
        """
        return await run_sync_in_executor(self.delete_attribute_definition, attribute_definition_id)

    async def count_attribute_definitions_async(self, class_id: Optional[str] = None) -> int:
        """
        Count attribute definitions, optionally filtered by class (async version).

        Args:
            class_id: Optional class ID to filter by

        Returns:
            Total count of attribute definitions
        """
        return await run_sync_in_executor(self.count_attribute_definitions, class_id)

    async def get_all_entities_and_relationships_async(
        self,
    ) -> tuple[list[Any], list[Relationship]]:
        """
        Retrieve all entities and relationships for graph analysis (async version).

        Returns:
            Tuple of (entities sequence, relationships sequence)
        """
        return await run_sync_in_executor(self.get_all_entities_and_relationships)
