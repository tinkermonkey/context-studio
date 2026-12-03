"""Fake in-memory implementation of OntologyRepository for testing.

Provides in-memory implementation of the OntologyRepository port for unit testing.
Supports all CRUD operations for Taxonomies, ConceptSchemes, and Classes.
Individual operations are deferred to Phase 2 and raise NotImplementedError.
"""

from typing import Any, Sequence
from uuid import uuid4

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
from domain.ontology.datasets import resolve_dataset_id
from domain.ontology.exceptions import DatasetMismatchError, DuplicateEntityError
from domain.ontology.ports import EntityReference
from domain.ontology.value_objects import ClassCounts, SchemeCounts, SearchCriteria


def _text_matches(entity: Any, query: str | None) -> bool:
    """Mirror the SQLite adapter's case-insensitive "title or identifier contains" filter."""
    if not query:
        return True
    q = query.lower()
    identifier = getattr(entity, "identifier", None) or ""
    return q in entity.title.lower() or q in identifier.lower()


def _sorted(results: list[Any], sort_by: str | None, sort_order: str) -> list[Any]:
    """Sort entities by title/created_at/last_modified like the SQLite adapter."""
    if sort_by in ("title", "created_at", "last_modified"):
        return sorted(
            results, key=lambda r: getattr(r, sort_by, "") or "", reverse=(sort_order == "desc")
        )
    return results


class FakeOntologyRepository:
    """In-memory implementation of OntologyRepository for unit testing."""

    def __init__(self) -> None:
        self._taxonomies: dict[str, Taxonomy] = {}
        self._schemes: dict[str, ConceptScheme] = {}
        self._classes: dict[str, Class] = {}
        self._relationships: dict[str, Relationship] = {}
        self._property_definitions: dict[str, PropertyDefinition] = {}
        self._individuals: dict[str, Individual] = {}
        self._attribute_definitions: dict[str, AttributeDefinition] = {}
        self._predicates: dict[str, Predicate] = {}
        self._datasets: dict[str, Dataset] = {}

    # Lookup operations

    def get_by_identifier(self, identifier: str) -> Taxonomy | ConceptScheme | Class | None:
        """Retrieve a Taxonomy, ConceptScheme, or Class by its identifier."""
        for tax in self._taxonomies.values():
            if tax.identifier == identifier:
                return tax
        for scheme in self._schemes.values():
            if scheme.identifier == identifier:
                return scheme
        for cls in self._classes.values():
            if cls.identifier == identifier:
                return cls
        return None

    def get_entity_titles(self, ids: list[str]) -> dict[str, str]:
        """Batch-read titles for taxonomies, schemes, classes, and individuals."""
        stores = (self._taxonomies, self._schemes, self._classes, self._individuals)
        titles: dict[str, str] = {}
        for entity_id in ids:
            for store in stores:
                if entity_id in store:
                    titles[entity_id] = store[entity_id].title
                    break
        return titles

    # Taxonomy operations

    def get_taxonomy(self, taxonomy_id: str) -> Taxonomy | None:
        return self._taxonomies.get(taxonomy_id)

    def list_taxonomies(
        self,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: str = "asc",
        query: str | None = None,
    ) -> list[Taxonomy]:
        results = list(self._taxonomies.values())

        if query:
            query_lower = query.lower()
            results = [t for t in results if _text_matches(t, query_lower)]

        if sort_by == "title":
            results.sort(key=lambda t: t.title, reverse=(sort_order == "desc"))
        elif sort_by == "created_at" and hasattr(results[0] if results else None, "created_at"):
            results.sort(
                key=lambda t: getattr(t, "created_at", ""),
                reverse=(sort_order == "desc"),
            )

        end = None if limit is None else offset + limit
        return results[offset:end]

    def save_taxonomy(self, taxonomy: Taxonomy) -> Taxonomy:
        for existing_taxonomy in self._taxonomies.values():
            if existing_taxonomy.title == taxonomy.title and existing_taxonomy.id != taxonomy.id:
                raise DuplicateEntityError(f"Taxonomy with title '{taxonomy.title}' already exists")
        self._taxonomies[taxonomy.id] = taxonomy
        return taxonomy

    def delete_taxonomy(self, taxonomy_id: str) -> bool:
        if taxonomy_id in self._taxonomies:
            self._taxonomies.pop(taxonomy_id)
            for predicate_id in [
                p.id for p in self._predicates.values() if p.taxonomy_id == taxonomy_id
            ]:
                self._predicates.pop(predicate_id)
            return True
        return False

    # Predicate operations

    def list_predicates(self, taxonomy_id: str) -> list[Predicate]:
        return sorted(
            (p for p in self._predicates.values() if p.taxonomy_id == taxonomy_id),
            key=lambda p: p.identifier,
        )

    def get_predicate(self, predicate_id: str) -> Predicate | None:
        return self._predicates.get(predicate_id)

    def get_predicate_by_identifier(self, taxonomy_id: str, identifier: str) -> Predicate | None:
        for predicate in self._predicates.values():
            if predicate.taxonomy_id == taxonomy_id and predicate.identifier == identifier:
                return predicate
        return None

    def save_predicate(self, predicate: Predicate) -> Predicate:
        existing = self.get_predicate_by_identifier(predicate.taxonomy_id, predicate.identifier)
        if existing is not None and existing.id != predicate.id:
            raise DuplicateEntityError(
                f"Predicate '{predicate.identifier}' already exists in taxonomy"
                f" {predicate.taxonomy_id}"
            )
        if predicate.id in self._predicates:
            predicate.version = self._predicates[predicate.id].version + 1
        self._predicates[predicate.id] = predicate
        # A renamed predicate's types read the new verb, as through SQLite's join
        for prop in self._property_definitions.values():
            if prop.predicate_id == predicate.id:
                prop.canonical_predicate = predicate.identifier
        return predicate

    def delete_predicate(self, predicate_id: str) -> bool:
        return self._predicates.pop(predicate_id, None) is not None

    # ConceptScheme operations

    def get_concept_scheme(self, concept_scheme_id: str) -> ConceptScheme | None:
        return self._schemes.get(concept_scheme_id)

    def list_concept_schemes(
        self,
        taxonomy_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: str = "asc",
        query: str | None = None,
    ) -> list[ConceptScheme]:
        results = list(self._schemes.values())
        if taxonomy_id is not None:
            results = [s for s in results if s.taxonomy_id == taxonomy_id]

        if query:
            query_lower = query.lower()
            results = [s for s in results if _text_matches(s, query_lower)]

        if sort_by == "title":
            results.sort(key=lambda s: s.title, reverse=(sort_order == "desc"))
        elif sort_by == "created_at" and hasattr(results[0] if results else None, "created_at"):
            results.sort(
                key=lambda s: getattr(s, "created_at", None) or "",
                reverse=(sort_order == "desc"),
            )

        end = None if limit is None else offset + limit
        return results[offset:end]

    def save_concept_scheme(self, scheme: ConceptScheme) -> ConceptScheme:
        for existing_scheme in self._schemes.values():
            if (
                existing_scheme.title == scheme.title
                and existing_scheme.id != scheme.id
                and existing_scheme.taxonomy_id == scheme.taxonomy_id
            ):
                raise DuplicateEntityError(
                    f"ConceptScheme with title '{scheme.title}' already exists in this" " taxonomy"
                )
        self._schemes[scheme.id] = scheme
        for cls in self._classes.values():
            if cls.concept_scheme_id == scheme.id:
                cls.taxonomy_id = scheme.taxonomy_id
        return scheme

    def delete_concept_scheme(self, concept_scheme_id: str) -> bool:
        if concept_scheme_id in self._schemes:
            self._schemes.pop(concept_scheme_id)
            return True
        return False

    # Class operations

    def get_class(self, class_id: str) -> Class | None:
        return self._classes.get(class_id)

    def list_classes(
        self,
        concept_scheme_id: str | None = None,
        parent_class_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: str = "asc",
        query: str | None = None,
        ids: list[str] | None = None,
        taxonomy_id: str | None = None,
    ) -> list[Class]:
        results = list(self._classes.values())
        if taxonomy_id is not None:
            results = [c for c in results if c.taxonomy_id == taxonomy_id]
        if concept_scheme_id is not None:
            results = [c for c in results if c.concept_scheme_id == concept_scheme_id]
        if parent_class_id is not None:
            results = [c for c in results if c.parent_class_id == parent_class_id]
        results = [c for c in results if _text_matches(c, query)]
        if ids is not None:
            results = [c for c in results if c.id in ids]
        results = _sorted(results, sort_by, sort_order)
        end = None if limit is None else offset + limit
        return results[offset:end]

    def search_classes(self, criteria: SearchCriteria) -> list[Class]:
        results = list(self._classes.values())

        if criteria.query:
            query_lower = criteria.query.lower()
            results = [
                c
                for c in results
                if query_lower in c.title.lower()
                or (c.description and query_lower in c.description.lower())
            ]

        if criteria.concept_scheme_id:
            results = [c for c in results if c.concept_scheme_id == criteria.concept_scheme_id]

        if criteria.taxonomy_id:
            results = [c for c in results if c.taxonomy_id == criteria.taxonomy_id]

        return results[criteria.offset : criteria.offset + criteria.limit]

    def count_taxonomies(self, query: str | None = None) -> int:
        results = list(self._taxonomies.values())
        if query:
            query_lower = query.lower()
            results = [t for t in results if _text_matches(t, query_lower)]
        return len(results)

    def count_concept_schemes(
        self, taxonomy_id: str | None = None, query: str | None = None
    ) -> int:
        results = list(self._schemes.values())
        if taxonomy_id is not None:
            results = [s for s in results if s.taxonomy_id == taxonomy_id]
        if query:
            query_lower = query.lower()
            results = [s for s in results if _text_matches(s, query_lower)]
        return len(results)

    def count_classes(
        self,
        concept_scheme_id: str | None = None,
        parent_class_id: str | None = None,
        query: str | None = None,
        ids: list[str] | None = None,
    ) -> int:
        return len(
            self.list_classes(
                concept_scheme_id=concept_scheme_id,
                parent_class_id=parent_class_id,
                limit=None,
                query=query,
                ids=ids,
            )
        )

    def save_class(self, cls: Class) -> Class:
        for existing_class in self._classes.values():
            if (
                existing_class.title == cls.title
                and existing_class.id != cls.id
                and existing_class.concept_scheme_id == cls.concept_scheme_id
            ):
                raise DuplicateEntityError(
                    f"Class with title '{cls.title}' already exists in this scheme"
                )
        self._classes[cls.id] = cls
        return cls

    def delete_class(self, class_id: str) -> bool:
        if class_id in self._classes:
            self._classes.pop(class_id)
            return True
        return False

    # Relationship operations

    def get_relationship(self, relationship_id: str) -> Relationship | None:
        return self._relationships.get(relationship_id)

    def list_relationships(
        self,
        source_id: str | None = None,
        target_id: str | None = None,
        property_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: str = "asc",
        query: str | None = None,
        dataset_id: str | None = None,
    ) -> list[Relationship]:
        results = list(self._relationships.values())
        if dataset_id is not None:
            results = [r for r in results if self._dataset_of(r.source_id) == dataset_id]
        if source_id is not None:
            results = [r for r in results if r.source_id == source_id]
        if target_id is not None:
            results = [r for r in results if r.target_id == target_id]
        if property_id is not None:
            results = [r for r in results if r.property_definition_id == property_id]
        if query:
            results = [r for r in results if self._relationship_matches(r, query)]

        if sort_by == "created_at" and hasattr(results[0] if results else None, "created_at"):
            results.sort(
                key=lambda r: getattr(r, "created_at", ""),
                reverse=(sort_order == "desc"),
            )

        end = None if limit is None else offset + limit
        return results[offset:end]

    def _dataset_of(self, entity_id: str) -> str | None:
        individual = self._individuals.get(entity_id)
        return individual.dataset_id if individual is not None else None

    def save_relationship(self, relationship: Relationship) -> Relationship:
        source = self._dataset_of(relationship.source_id)
        target = self._dataset_of(relationship.target_id)
        if source is not None and target is not None and source != target:
            raise DatasetMismatchError("a relationship cannot cross datasets")
        self._relationships[relationship.id] = relationship
        return relationship

    def delete_relationship(self, relationship_id: str) -> bool:
        if relationship_id in self._relationships:
            self._relationships.pop(relationship_id)
            return True
        return False

    def _relationship_matches(self, rel: Relationship, query: str) -> bool:
        """True when the source, target or property definition matches the text query."""
        for entity_id in (rel.source_id, rel.target_id, rel.property_definition_id):
            entity = (
                self._classes.get(entity_id)
                or self._individuals.get(entity_id)
                or self._property_definitions.get(entity_id)
            )
            if entity is not None and _text_matches(entity, query):
                return True
        return False

    def count_relationships(
        self,
        source_id: str | None = None,
        target_id: str | None = None,
        property_id: str | None = None,
        query: str | None = None,
        dataset_id: str | None = None,
    ) -> int:
        return len(
            self.list_relationships(
                source_id=source_id,
                target_id=target_id,
                property_id=property_id,
                limit=None,
                query=query,
                dataset_id=dataset_id,
            )
        )

    # PropertyDefinition operations

    def get_property_definition(self, property_id: str) -> PropertyDefinition | None:
        return self._property_definitions.get(property_id)

    def get_property_definition_by_identifier(self, identifier: str) -> PropertyDefinition | None:
        for prop in self._property_definitions.values():
            if prop.identifier == identifier:
                return prop
        return None

    def list_property_definitions(
        self,
        is_relevant: bool | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: str = "asc",
        query: str | None = None,
        ids: list[str] | None = None,
        domain_class_id: str | None = None,
        taxonomy_id: str | None = None,
    ) -> list[PropertyDefinition]:
        results = list(self._property_definitions.values())
        if is_relevant is not None:
            results = [p for p in results if p.is_relevant == is_relevant]
        if domain_class_id is not None:
            results = [p for p in results if p.domain_class_id == domain_class_id]
        if taxonomy_id is not None:
            results = [
                p
                for p in results
                if p.predicate_id in self._predicates
                and self._predicates[p.predicate_id].taxonomy_id == taxonomy_id
            ]

        results = [p for p in results if _text_matches(p, query)]
        if ids is not None:
            results = [p for p in results if p.id in ids]

        if sort_by == "title":
            results.sort(key=lambda p: p.title, reverse=(sort_order == "desc"))
        elif sort_by == "created_at" and hasattr(results[0] if results else None, "created_at"):
            results.sort(
                key=lambda p: getattr(p, "created_at", ""),
                reverse=(sort_order == "desc"),
            )

        end = None if limit is None else offset + limit
        return results[offset:end]

    def save_property_definition(self, prop: PropertyDefinition) -> PropertyDefinition:
        # Like the SQLite adapter, canonical_predicate reads through predicate_id.
        # Without a predicate_id it's left as given, for tests that set it directly.
        if prop.predicate_id is not None:
            predicate = self._predicates.get(prop.predicate_id)
            prop.canonical_predicate = predicate.identifier if predicate else None
        self._property_definitions[prop.id] = prop
        return prop

    def delete_property_definition(self, property_id: str) -> bool:
        if property_id in self._property_definitions:
            self._property_definitions.pop(property_id)
            # Its edge attributes cascade, as in SQLite
            for attr_id in [
                a.id
                for a in self._attribute_definitions.values()
                if a.property_definition_id == property_id
            ]:
                self._attribute_definitions.pop(attr_id)
            return True
        return False

    def count_property_definitions(
        self,
        is_relevant: bool | None = None,
        query: str | None = None,
        ids: list[str] | None = None,
        domain_class_id: str | None = None,
        taxonomy_id: str | None = None,
    ) -> int:
        return len(
            self.list_property_definitions(
                is_relevant=is_relevant,
                limit=None,
                query=query,
                ids=ids,
                domain_class_id=domain_class_id,
                taxonomy_id=taxonomy_id,
            )
        )

    def _in_dataset(self, dataset_id: str | None) -> list[Individual]:
        return [
            i
            for i in self._individuals.values()
            if dataset_id is None or i.dataset_id == dataset_id
        ]

    def count_by_scheme(
        self, taxonomy_id: str, dataset_id: str | None = None
    ) -> list[SchemeCounts]:
        schemes = sorted(
            (s for s in self._schemes.values() if s.taxonomy_id == taxonomy_id),
            key=lambda s: s.title,
        )
        counts = []
        for scheme in schemes:
            class_ids = {c.id for c in self._classes.values() if c.concept_scheme_id == scheme.id}
            counts.append(
                SchemeCounts(
                    scheme_id=scheme.id,
                    class_count=len(class_ids),
                    individual_count=sum(
                        1 for i in self._in_dataset(dataset_id) if class_ids & set(i.class_ids)
                    ),
                    property_definition_count=sum(
                        1
                        for p in self._property_definitions.values()
                        if p.domain_class_id in class_ids
                    ),
                )
            )
        return counts

    def count_by_class(
        self, concept_scheme_id: str, dataset_id: str | None = None
    ) -> list[ClassCounts]:
        classes = sorted(
            (c for c in self._classes.values() if c.concept_scheme_id == concept_scheme_id),
            key=lambda c: c.title,
        )
        counts = []
        for cls in classes:
            member_ids = {i.id for i in self._in_dataset(dataset_id) if cls.id in i.class_ids}
            counts.append(
                ClassCounts(
                    class_id=cls.id,
                    individual_count=len(member_ids),
                    property_definition_count=sum(
                        1
                        for p in self._property_definitions.values()
                        if p.domain_class_id == cls.id
                    ),
                    relationship_count=sum(
                        1 for r in self._relationships.values() if r.source_id in member_ids
                    ),
                )
            )
        return counts

    def find_references(self, entity_ids: Sequence[str]) -> list[EntityReference]:
        """Rows that reference any of the given entities, as the SQLite FKs see them."""
        ids = set(entity_ids)
        links: list[tuple[str, str, str | None]] = []
        for scheme in self._schemes.values():
            links.append(("concept_scheme", scheme.id, scheme.taxonomy_id))
        for cls in self._classes.values():
            for ref in (
                cls.taxonomy_id,
                cls.concept_scheme_id,
                cls.parent_class_id,
                cls.structural_property_id,
            ):
                links.append(("class", cls.id, ref))
        for ind in self._individuals.values():
            links.extend(("individual", ind.id, class_id) for class_id in ind.class_ids)
        for prop in self._property_definitions.values():
            links.append(("property_definition", prop.id, prop.domain_class_id))
            links.append(("property_definition", prop.id, prop.range_class_id))
        for rel in self._relationships.values():
            for ref in (rel.source_id, rel.target_id, rel.property_definition_id):
                links.append(("relationship", rel.id, ref))
        for attr in self._attribute_definitions.values():
            links.append(("attribute_definition", attr.id, attr.class_id))
            links.append(("attribute_definition", attr.id, attr.property_definition_id))
        found = {
            EntityReference(ref, dep, kind) for kind, dep, ref in links if ref in ids and ref != dep
        }
        return sorted(found, key=lambda r: (r.referenced_id, r.dependent_kind, r.dependent_id))

    def count_property_definitions_referencing_class(self, class_id: str) -> int:
        return sum(
            1
            for p in self._property_definitions.values()
            if p.domain_class_id == class_id or p.range_class_id == class_id
        )

    # Individual operations

    def get_individual(self, individual_id: str) -> Individual | None:
        """Retrieve an individual by ID.

        Returns None if the individual does not exist.
        """
        return self._individuals.get(individual_id)

    def list_individuals(
        self,
        class_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        sort_by: str | None = None,
        sort_order: str = "asc",
        query: str | None = None,
        ids: list[str] | None = None,
        dataset_id: str | None = None,
    ) -> list[Individual]:
        """Retrieve all individuals, optionally filtered by class ID.

        Args:
            class_id: Optional class ID to filter by (matches any parent class)
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip

        Returns:
            List of individuals matching the filter
        """
        results = self._in_dataset(dataset_id)
        if class_id is not None:
            results = [ind for ind in results if class_id in ind.class_ids]
        results = [ind for ind in results if _text_matches(ind, query)]
        if ids is not None:
            results = [ind for ind in results if ind.id in ids]
        results = _sorted(results, sort_by, sort_order)
        end = None if limit is None else offset + limit
        return results[offset:end]

    def count_individuals(
        self,
        class_id: str | None = None,
        query: str | None = None,
        ids: list[str] | None = None,
        dataset_id: str | None = None,
    ) -> int:
        """Count individuals, optionally filtered by class ID, text, ids or dataset."""
        return len(
            self.list_individuals(
                class_id=class_id, limit=None, query=query, ids=ids, dataset_id=dataset_id
            )
        )

    def save_individual(self, individual: Individual) -> Individual:
        """Save an individual (insert or update).

        Validates that the individual's title is unique within each of its classes.

        Args:
            individual: The Individual to save

        Returns:
            The saved Individual

        Raises:
            DuplicateEntityError: If an individual with this title already exists in any of the
            classes
        """
        stored = self._individuals.get(individual.id)
        if stored is not None:
            # An update keeps the stored dataset, like the SQLite adapter.
            individual.dataset_id = stored.dataset_id
        elif individual.dataset_id is None:
            # Unlike the SQLite adapter, which refuses, the fake fills in the
            # taxonomy's default dataset so unit tests needn't make one.
            first_class = self._classes.get(individual.class_ids[0])
            if first_class is not None:
                individual.dataset_id = resolve_dataset_id(self, first_class.taxonomy_id)
        dataset = self._datasets.get(individual.dataset_id or "")
        if dataset is not None:
            for class_id in individual.class_ids:
                cls = self._classes.get(class_id)
                if cls is not None and cls.taxonomy_id != dataset.taxonomy_id:
                    raise DatasetMismatchError(
                        f"Class {class_id} is not in the taxonomy of dataset {dataset.identifier}"
                    )
        # Check for duplicate title within each of the individual's classes, in its
        # dataset (excluding the individual being updated)
        for class_id in individual.class_ids:
            for existing in self._individuals.values():
                if (
                    class_id in existing.class_ids
                    and existing.title == individual.title
                    and existing.id != individual.id
                    and existing.dataset_id == individual.dataset_id
                ):
                    raise DuplicateEntityError(
                        f"Individual with title '{individual.title}' already exists in"
                        f" class '{class_id}'"
                    )
        self._individuals[individual.id] = individual
        return individual

    def delete_individual(self, individual_id: str) -> bool:
        """Delete an individual by ID.

        Args:
            individual_id: The ID of the individual to delete

        Returns:
            True if the individual was deleted, False if it did not exist
        """
        if individual_id in self._individuals:
            self._individuals.pop(individual_id)
            return True
        return False

    # Dataset operations

    def get_dataset(self, dataset_id: str) -> Dataset | None:
        return self._datasets.get(dataset_id)

    def list_datasets(self, taxonomy_id: str | None = None) -> list[Dataset]:
        return sorted(
            (d for d in self._datasets.values() if taxonomy_id in (None, d.taxonomy_id)),
            key=lambda d: (d.title, d.id),
        )

    def save_dataset(self, dataset: Dataset) -> Dataset:
        for existing in self._datasets.values():
            if (
                existing.id != dataset.id
                and existing.taxonomy_id == dataset.taxonomy_id
                and existing.identifier == dataset.identifier
            ):
                raise DuplicateEntityError(
                    f"The taxonomy already has a dataset '{dataset.identifier}'"
                )
        self._datasets[dataset.id] = dataset
        return dataset

    def delete_dataset(self, dataset_id: str) -> bool:
        if self._datasets.pop(dataset_id, None) is None:
            return False
        for individual_id in [
            i.id for i in self._individuals.values() if i.dataset_id == dataset_id
        ]:
            self._individuals.pop(individual_id)
        return True

    # AttributeDefinition operations

    def get_attribute_definition(self, attribute_definition_id: str) -> AttributeDefinition | None:
        """Retrieve an attribute definition by ID.

        Args:
            attribute_definition_id: The ID of the attribute definition

        Returns:
            The AttributeDefinition if found, None otherwise
        """
        return self._attribute_definitions.get(attribute_definition_id)

    def list_attribute_definitions(
        self,
        class_id: str | None = None,
        limit: int | None = 100,
        offset: int = 0,
        property_definition_id: str | None = None,
    ) -> list[AttributeDefinition]:
        """Retrieve attribute definitions with optional filtering and pagination.

        Args:
            class_id: Optional class ID to filter by
            limit: Maximum number of results to return; None means no limit
            offset: Number of results to skip
            property_definition_id: Optional relationship type whose edge attributes to list

        Returns:
            List of AttributeDefinition entities
        """
        results = list(self._attribute_definitions.values())
        if class_id is not None:
            results = [a for a in results if a.class_id == class_id]
        if property_definition_id is not None:
            results = [a for a in results if a.property_definition_id == property_definition_id]

        # Sort by sort_order then by identifier for deterministic ordering
        results.sort(key=lambda a: (a.sort_order, a.identifier))

        end = None if limit is None else offset + limit
        return results[offset:end]

    def save_attribute_definition(self, attr_def: AttributeDefinition) -> AttributeDefinition:
        """Persist an attribute definition (create or update).

        Args:
            attr_def: The AttributeDefinition entity to save

        Returns:
            The persisted AttributeDefinition entity
        """
        # Check for duplicate identifier within the same owner (class or relationship type)
        for existing in self._attribute_definitions.values():
            if (
                existing.class_id == attr_def.class_id
                and existing.property_definition_id == attr_def.property_definition_id
                and existing.identifier == attr_def.identifier
                and existing.id != attr_def.id
            ):
                owner = attr_def.class_id or attr_def.property_definition_id
                raise DuplicateEntityError(
                    f"AttributeDefinition identifier '{attr_def.identifier}' already exists in "
                    f"owner {owner}"
                )
        # Increment version if updating existing attribute definition
        if attr_def.id in self._attribute_definitions:
            attr_def.version += 1
        self._attribute_definitions[attr_def.id] = attr_def
        return attr_def

    def delete_attribute_definition(self, attribute_definition_id: str) -> bool:
        """Delete an attribute definition by ID.

        Args:
            attribute_definition_id: The ID of the attribute definition to delete

        Returns:
            True if the attribute definition was deleted, False if it did not exist
        """
        if attribute_definition_id in self._attribute_definitions:
            self._attribute_definitions.pop(attribute_definition_id)
            return True
        return False

    def count_attribute_definitions(self, class_id: str | None = None) -> int:
        """Count attribute definitions, optionally filtered by class.

        Args:
            class_id: Optional class ID to filter by

        Returns:
            Total count of attribute definitions
        """
        if class_id is None:
            return len(self._attribute_definitions)
        return sum(1 for a in self._attribute_definitions.values() if a.class_id == class_id)

    # Bulk operations

    def get_all_entities_and_relationships(
        self,
    ) -> tuple[list[Any], list[Relationship]]:
        """
        Retrieve all entities and relationships for graph building.

        Returns:
            Tuple of (all entities, all relationships)
        """
        all_entities = (
            list(self._taxonomies.values())
            + list(self._schemes.values())
            + list(self._classes.values())
            + list(self._individuals.values())
            + list(self._property_definitions.values())
        )
        return (all_entities, list(self._relationships.values()))

    def setup_sample_data(self) -> None:
        """
        Populate the repository with sample taxonomy, concept scheme, and classes.

        Used by e2e tests to provide initial knowledge graph context for extraction.
        """
        # Create sample taxonomy
        taxonomy = Taxonomy(
            id=str(uuid4()),
            identifier="technology_concepts",
            title="Technology Concepts",
            description="Sample taxonomy for tech-related extraction testing",
        )
        self.save_taxonomy(taxonomy)

        # Create sample concept scheme
        scheme = ConceptScheme(
            id=str(uuid4()),
            taxonomy_id=taxonomy.id,
            identifier="tech_terms",
            title="Tech Terms",
            description="Common technology terminology",
        )
        self.save_concept_scheme(scheme)

        # Create sample classes
        classes_data = [
            ("Microsoft", "American multinational software corporation", "microsoft"),
            (
                "Google",
                "American technology company specializing in search and advertising",
                "google",
            ),
            (
                "Apple",
                "American technology company known for consumer electronics",
                "apple",
            ),
            ("Database", "Organized collection of structured data", "database"),
            ("SQL", "Structured Query Language for database management", "sql"),
        ]

        for title, description, identifier in classes_data:
            cls = Class(
                id=str(uuid4()),
                concept_scheme_id=scheme.id,
                taxonomy_id=taxonomy.id,
                identifier=identifier,
                title=title,
                description=description,
            )
            self.save_class(cls)
