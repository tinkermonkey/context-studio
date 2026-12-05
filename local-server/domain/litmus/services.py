"""
LitmusService: the write path, and the reads, for litmus tests.

Every write checks what it names (a test's taxonomy exists; an attachment's
entity is of its kind and in the test's taxonomy), stores it, and publishes an
event the change recorder turns into a change event. Proposals apply litmus
operations through it under their run id, so reverting the run undoes them like
any other change.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest
from domain.litmus.events import LitmusEntityCreated, LitmusEntityDeleted, LitmusEntityUpdated
from domain.litmus.exceptions import InvalidLitmusError, LitmusNotFoundError
from domain.litmus.value_objects import AttachedKind, KeepRule, LitmusState
from domain.ontology.snapshots import entity_snapshot

if TYPE_CHECKING:
    from domain.litmus.ports import LitmusRepository
    from domain.ontology.ports import OntologyRepository
    from domain.ports import EventPublisher

# The entity types litmus changes are recorded under
TEST, ATTACHMENT, EXAMPLE = "litmus_test", "litmus_attachment", "litmus_example"

_TEST_FIELDS = frozenset({"identifier", "question", "state"})
_ATTACHMENT_FIELDS = frozenset({"polarity"})
_EXAMPLE_FIELDS = frozenset({"snippet", "expected_answer", "reason", "origin"})


@dataclass(frozen=True)
class AttachedEntity:
    """The node an attachment names, as it is now."""

    found: bool
    title: str | None = None
    identifier: str | None = None


class LitmusService:
    """Create, change, delete and read litmus tests, their attachments and examples."""

    def __init__(
        self,
        litmus: LitmusRepository,
        ontology: OntologyRepository,
        event_publisher: EventPublisher | None = None,
    ) -> None:
        """
        Args:
            litmus: Stores tests, attachments and examples
            ontology: Reads the taxonomies and the entities attachments name
            event_publisher: Receives an event for every write (the change
                recorder subscribes to them); without one nothing is recorded
        """
        self._litmus = litmus
        self._ontology = ontology
        self._events = event_publisher

    # ----------------------------------------------------------------- reads

    def get_test(self, test_id: str) -> LitmusTest | None:
        return self._litmus.get_test(test_id)

    def require_test(self, test_id: str) -> LitmusTest:
        """The test; raises LitmusNotFoundError when there is none."""
        return self._test(test_id)

    def list_tests(
        self, taxonomy_id: str | None = None, entity_id: str | None = None
    ) -> list[LitmusTest]:
        """Every test, or a taxonomy's, or those attached to an entity."""
        return self._litmus.list_tests(taxonomy_id, entity_id)

    def get_attachment(self, attachment_id: str) -> LitmusAttachment | None:
        return self._litmus.get_attachment(attachment_id)

    def list_attachments(self, test_id: str) -> list[LitmusAttachment]:
        return self._litmus.list_attachments(test_id)

    def get_example(self, example_id: str) -> LitmusExample | None:
        return self._litmus.get_example(example_id)

    def list_examples(self, test_id: str) -> list[LitmusExample]:
        return self._litmus.list_examples(test_id)

    def attached_entity(self, attachment: LitmusAttachment) -> AttachedEntity:
        """What an attachment's entity is called now; found is False once it is gone."""
        entity = self._entity(attachment.entity_kind, attachment.entity_id)[0]
        if entity is None:
            return AttachedEntity(found=False)
        if attachment.entity_kind is AttachedKind.RELATIONSHIP:
            return AttachedEntity(found=True, title=self._relationship_title(entity))
        title = getattr(entity, "title", None) or getattr(entity, "identifier", None)
        return AttachedEntity(
            found=True, title=title, identifier=getattr(entity, "identifier", None)
        )

    # ---------------------------------------------------------------- checks

    def entity_problem(
        self, taxonomy_id: str, kind: AttachedKind | str, entity_id: str
    ) -> str | None:
        """
        What is wrong with attaching a test of the taxonomy to the entity, or
        None: it must be an existing entity of the kind named, in the taxonomy
        (a class or predicate of it, or an individual or relationship of its data).
        """
        try:
            attached = AttachedKind(kind)
        except ValueError:
            return f"entity_kind must be one of {', '.join(k.value for k in AttachedKind)}"
        entity, taxonomies = self._entity(attached, entity_id)
        if entity is None:
            return f"{entity_id} is not an existing {attached.value}"
        if taxonomy_id not in taxonomies:
            return f"{attached.value} {entity_id} is not in taxonomy {taxonomy_id}"
        return None

    def _entity(self, kind: AttachedKind, entity_id: str) -> tuple[Any, set[str]]:
        """The entity an id names as `kind`, and the taxonomies it is in."""
        repo = self._ontology
        if kind is AttachedKind.CLASS:
            cls = repo.get_class(entity_id)
            return cls, {cls.taxonomy_id} if cls else set()
        if kind is AttachedKind.PREDICATE:
            predicate = repo.get_predicate(entity_id)
            return predicate, {predicate.taxonomy_id} if predicate else set()
        if kind is AttachedKind.INDIVIDUAL:
            individual = repo.get_individual(entity_id)
            return individual, self._individual_taxonomies(individual)
        relationship = repo.get_relationship(entity_id)
        if relationship is None:
            return None, set()
        found: set[str] = set()
        for end in (relationship.source_id, relationship.target_id):
            cls = repo.get_class(end)
            if cls is not None:
                found.add(cls.taxonomy_id)
            else:
                found |= self._individual_taxonomies(repo.get_individual(end))
        return relationship, found

    def _individual_taxonomies(self, individual: Any) -> set[str]:
        if individual is None:
            return set()
        found: set[str] = set()
        for class_id in individual.class_ids:
            cls = self._ontology.get_class(class_id)
            if cls is not None:
                found.add(cls.taxonomy_id)
        return found

    def _relationship_title(self, relationship: Any) -> str:
        def name(entity_id: str) -> str:
            entity = self._ontology.get_class(entity_id) or self._ontology.get_individual(entity_id)
            return getattr(entity, "title", None) or entity_id

        prop = self._ontology.get_property_definition(relationship.property_definition_id)
        verb = getattr(prop, "title", None) or relationship.property_definition_id
        return f"{name(relationship.source_id)} {verb} {name(relationship.target_id)}"

    # ----------------------------------------------------------------- tests

    def create_test(
        self,
        *,
        taxonomy_id: str,
        identifier: str,
        question: str,
        test_id: str | None = None,
    ) -> LitmusTest:
        """Add a draft test to a taxonomy's library."""
        if self._ontology.get_taxonomy(taxonomy_id) is None:
            raise InvalidLitmusError(f"No taxonomy {taxonomy_id}")
        test = _built(
            LitmusTest,
            id=test_id or _new_id(),
            taxonomy_id=taxonomy_id,
            identifier=identifier,
            question=question,
        )
        saved = self._litmus.save_test(test)
        self._created(TEST, saved)
        return saved

    def update_test(self, test_id: str, **changes: Any) -> LitmusTest:
        """
        Change a test's identifier, question or state. A test becomes kept only
        by being measured reliable, so an update can make it draft or retired.
        """
        _check_names(changes, _TEST_FIELDS, "test")
        if "state" in changes and LitmusState(changes["state"]) is LitmusState.KEPT:
            raise InvalidLitmusError(
                "A litmus test is kept only by measuring it against its examples;"
                " a change can make it draft or retired"
            )
        return self._update(TEST, self._test(test_id), changes, self._litmus.save_test)

    def record_measurement(
        self,
        test_id: str,
        *,
        question: str,
        agreement: float,
        examples: int,
        keep_rule: KeepRule,
    ) -> LitmusTest:
        """
        Record how a test measured against its examples, and the state the
        keep rule gives it (#1994). The one write that can make a test kept:
        callers are the measurement (domain.litmus.measurement), never a
        proposal. The rule is applied to the test as it is now, so a test
        retired while it was being measured stays retired.

        Raises:
            LitmusNotFoundError: if the test was deleted meanwhile
            InvalidLitmusError: if its question changed since `question` was
                asked: the result would describe a question it no longer asks
        """
        test = self._test(test_id)
        if test.question != question:
            raise InvalidLitmusError(
                f"Litmus test {test.identifier}'s question changed while it was being "
                "measured; measure it again"
            )
        changes = {
            "measured_agreement": agreement,
            "measured_examples": examples,
            "state": keep_rule.state_for(agreement, examples, test.state),
        }
        return self._update(TEST, test, changes, self._litmus.save_test)

    def delete_test(self, test_id: str) -> None:
        """Delete a test: its attachments and examples first (each recorded), then the test."""
        test = self._test(test_id)
        for attachment in self._litmus.list_attachments(test_id):
            self.delete_attachment(attachment.id)
        for example in self._litmus.list_examples(test_id):
            self.delete_example(example.id)
        self._litmus.delete_test(test_id)
        self._deleted(TEST, test)

    # ----------------------------------------------------------- attachments

    def create_attachment(
        self,
        *,
        test_id: str,
        entity_kind: AttachedKind | str,
        entity_id: str,
        polarity: str,
        attachment_id: str | None = None,
    ) -> LitmusAttachment:
        """Put a test on a node of its taxonomy, with what a yes does for it."""
        test = self._test(test_id)
        problem = self.entity_problem(test.taxonomy_id, entity_kind, entity_id)
        if problem:
            raise InvalidLitmusError(problem)
        attachment = _built(
            LitmusAttachment,
            id=attachment_id or _new_id(),
            test_id=test_id,
            entity_kind=entity_kind,
            entity_id=entity_id,
            polarity=polarity,
        )
        saved = self._litmus.save_attachment(attachment)
        self._created(ATTACHMENT, saved)
        return saved

    def update_attachment(self, attachment_id: str, **changes: Any) -> LitmusAttachment:
        """Change an attachment's polarity (to move it, delete it and attach again)."""
        _check_names(changes, _ATTACHMENT_FIELDS, "attachment")
        attachment = self._attachment(attachment_id)
        return self._update(ATTACHMENT, attachment, changes, self._litmus.save_attachment)

    def delete_attachment(self, attachment_id: str) -> None:
        attachment = self._attachment(attachment_id)
        self._litmus.delete_attachment(attachment_id)
        self._deleted(ATTACHMENT, attachment)

    # -------------------------------------------------------------- examples

    def create_example(
        self,
        *,
        test_id: str,
        snippet: str,
        expected_answer: bool,
        reason: str,
        origin: str = "draft",
        example_id: str | None = None,
    ) -> LitmusExample:
        """Add an example to a test."""
        self._test(test_id)
        example = _built(
            LitmusExample,
            id=example_id or _new_id(),
            test_id=test_id,
            snippet=snippet,
            expected_answer=expected_answer,
            reason=reason,
            origin=origin,
        )
        saved = self._litmus.save_example(example)
        self._created(EXAMPLE, saved)
        return saved

    def update_example(self, example_id: str, **changes: Any) -> LitmusExample:
        """Change an example's snippet, expected answer, reason or origin."""
        _check_names(changes, _EXAMPLE_FIELDS, "example")
        example = self._example(example_id)
        return self._update(EXAMPLE, example, changes, self._litmus.save_example)

    def delete_example(self, example_id: str) -> None:
        example = self._example(example_id)
        self._litmus.delete_example(example_id)
        self._deleted(EXAMPLE, example)

    # ---------------------------------------------------------------- helpers

    def _test(self, test_id: str) -> LitmusTest:
        test = self._litmus.get_test(test_id)
        if test is None:
            raise LitmusNotFoundError(f"No litmus test {test_id}")
        return test

    def _attachment(self, attachment_id: str) -> LitmusAttachment:
        attachment = self._litmus.get_attachment(attachment_id)
        if attachment is None:
            raise LitmusNotFoundError(f"No litmus attachment {attachment_id}")
        return attachment

    def _example(self, example_id: str) -> LitmusExample:
        example = self._litmus.get_example(example_id)
        if example is None:
            raise LitmusNotFoundError(f"No litmus example {example_id}")
        return example

    def _update(self, entity_type: str, entity: Any, changes: dict[str, Any], save: Any) -> Any:
        before = entity_snapshot(entity)
        entity = replace(entity)
        for name, value in changes.items():
            setattr(entity, name, value)
        entity.last_modified = _now()
        try:
            entity.__post_init__()
        except ValueError as exc:
            raise InvalidLitmusError(str(exc)) from exc
        saved = save(entity)
        after = entity_snapshot(saved)
        names = [name for name in changes if before.get(name) != after.get(name)]
        if names:
            self._publish(
                LitmusEntityUpdated(
                    entity_type=entity_type,
                    entity_id=saved.id,
                    old_values={name: before.get(name) for name in names},
                    new_values={name: after.get(name) for name in names},
                )
            )
        return saved

    def _created(self, entity_type: str, saved: Any) -> None:
        self._publish(
            LitmusEntityCreated(
                entity_type=entity_type, entity_id=saved.id, snapshot=entity_snapshot(saved)
            )
        )

    def _deleted(self, entity_type: str, entity: Any) -> None:
        self._publish(
            LitmusEntityDeleted(
                entity_type=entity_type, entity_id=entity.id, snapshot=entity_snapshot(entity)
            )
        )

    def _publish(self, event: Any) -> None:
        if self._events is not None:
            self._events.publish(event)


def _check_names(changes: dict[str, Any], allowed: frozenset[str], what: str) -> None:
    unknown = sorted(set(changes) - allowed)
    if unknown:
        raise InvalidLitmusError(f"A litmus {what} update can't set {unknown}")


def _built(entity_cls: type, **fields: Any) -> Any:
    try:
        return entity_cls(**fields)
    except ValueError as exc:
        raise InvalidLitmusError(str(exc)) from exc


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid4())
