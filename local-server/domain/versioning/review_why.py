"""
A reviewer's why, captured in review as a draft litmus example or test (#1995).

Next to Accept and Reject on an extracted individual, the reviewer says what it
should have been (another class, a new entity the taxonomy doesn't have, or
nothing at all) and writes one line on why. That becomes a proposal on the
class's taxonomy, decided by a person (never applied at once, whatever the
approval policy says):

- an example on each litmus test between the two classes (attached to both;
  with no other class, the tests on the proposed class), its passage the
  individual's evidence, its expected answer read from the test's polarities
  and its origin "reviewer";
- or, when no test there can take one, a draft test that tells the two apart,
  with that example. When an open why proposal already drafts that test (the
  same classes, the same way), the example joins it instead.

Nothing is retyped: the reviewer still decides the individual itself.
"""

from __future__ import annotations

import logging
import re
from enum import Enum
from typing import TYPE_CHECKING, Any

from domain.litmus.entities import MAX_REASON_CHARS, MAX_SNIPPET_CHARS
from domain.litmus.value_objects import AttachedKind, ExampleOrigin, LitmusState, Polarity
from domain.ontology.value_objects import validate_identifier
from domain.versioning.proposals import (
    ChangeProposal,
    OperationDraft,
    OperationKind,
    OperationStatus,
    OperationType,
    ProposalSource,
    ProposalStatus,
)

if TYPE_CHECKING:
    from domain.litmus.services import LitmusService
    from domain.ontology.entities import Class
    from domain.ontology.ports import OntologyRepository
    from domain.versioning.proposal_service import ProposalService

_logger = logging.getLogger(__name__)

# What a why's proposal names as its source detail
WHY_SOURCE_DETAIL = "review why"

# The longest identifier a test may have (domain.ontology.value_objects)
_MAX_IDENTIFIER = 64


class ShouldBe(str, Enum):
    """What the reviewer says an extracted individual should have been."""

    # Another class of the taxonomy
    CLASS = "class"
    # Something the taxonomy has no class for yet
    NEW_ENTITY = "new_entity"
    # Not an element at all
    NONE = "none"


class ReviewWhyService:
    """Turn a reviewer's why into a proposed litmus example or draft test."""

    def __init__(
        self,
        proposals: ProposalService,
        litmus: LitmusService,
        ontology: OntologyRepository,
    ) -> None:
        self._proposals = proposals
        self._litmus = litmus
        self._ontology = ontology

    def propose_why(
        self,
        proposal_id: str,
        operation_id: str,
        should_be: ShouldBe | str,
        reason: str,
        class_id: str | None = None,
    ) -> ChangeProposal:
        """
        Propose the reviewer's why on an individual create as litmus examples,
        or a draft test when none is between the two classes.

        Args:
            proposal_id: The proposal under review
            operation_id: Its individual create the why is about
            should_be: What it should have been
            reason: The reviewer's one line on why
            class_id: The class it should have been (should_be "class" only)

        Returns:
            The new proposal, on the proposed class's taxonomy, for review; or
            the open why proposal whose draft test the example joined

        Raises:
            ChangeProposalNotFoundError: If the proposal does not exist
            ValueError: If the operation is not an individual create of the
                proposal with an existing class, the class is missing, the same
                or in another taxonomy, or the reason is blank
            ProposalValidationError: If the drafted operations are invalid
        """
        should_be = ShouldBe(should_be)
        reason = (reason or "").strip()
        if not reason:
            raise ValueError("Write one line on why")
        if len(reason) > MAX_REASON_CHARS:
            raise ValueError(f"The why is at most {MAX_REASON_CHARS} characters")
        proposal = self._proposals.get(proposal_id)
        operation = next((o for o in proposal.operations if o.id == operation_id), None)
        if operation is None:
            raise ValueError(f"Operation {operation_id} is not in proposal {proposal_id}")
        if (
            operation.kind is not OperationKind.INDIVIDUAL
            or operation.op is not OperationType.CREATE
        ):
            raise ValueError(
                f"seq {operation.seq} is a {operation.kind.value} {operation.op.value};"
                " a why is captured on an individual create"
            )
        proposed = self._proposed_class(operation.fields)
        correct: Class | None = None
        if should_be is ShouldBe.CLASS:
            correct = self._ontology.get_class(class_id) if class_id else None
            if correct is None:
                raise ValueError("Pick the class it should have been")
            if correct.id == proposed.id:
                raise ValueError(f"{proposed.title} is the class it was proposed as")
            if correct.taxonomy_id != proposed.taxonomy_id:
                raise ValueError(f"{correct.title} is in another taxonomy than {proposed.title}")
        elif class_id:
            raise ValueError("A class is given only when it should have been another class")

        snippet = _snippet(operation.fields, operation.evidence)
        example = {
            "snippet": snippet,
            "reason": reason,
            "origin": ExampleOrigin.REVIEWER.value,
        }
        drafts: list[OperationDraft] = []
        answers = self._answers(proposed, correct)
        for test_id, expected in answers:
            drafts.append(
                OperationDraft(
                    seq=len(drafts),
                    op=OperationType.CREATE,
                    kind=OperationKind.LITMUS_EXAMPLE,
                    fields={"test_id": test_id, "expected_answer": expected, **example},
                    rationale=reason,
                )
            )
        if not drafts:
            # A why on the same classes still waiting in review: its draft test
            # takes this example too, rather than a second test asking the same
            amended = self._add_to_open_draft(proposed, correct, example, reason)
            if amended is not None:
                _logger.info(
                    "Added a review why on proposal %s seq %d to the draft test of open"
                    " proposal %s",
                    proposal.id,
                    operation.seq,
                    amended.id,
                )
                return amended
            drafts = self._draft_test(proposed, correct, example, reason)
        what = (
            f"{correct.title}, not {proposed.title}"
            if correct is not None
            else f"not {proposed.title}"
            + (" (a new entity)" if should_be is ShouldBe.NEW_ENTITY else "")
        )
        title = f"Why '{_title_of(operation.fields)}' is {what}"
        created = self._proposals.propose(
            proposed.taxonomy_id,
            title[:200],
            drafts,
            source=ProposalSource.USER,
            rationale=(
                f"A reviewer's why on seq {operation.seq} of proposal '{proposal.title}'"
                f" ({proposal.id}): {reason}"
            ),
            source_detail=WHY_SOURCE_DETAIL,
            review_only=True,
        )
        _logger.info(
            "Proposed a review why on proposal %s seq %d as proposal %s: %d example(s), %s",
            proposal.id,
            operation.seq,
            created.id,
            len(answers),
            "existing tests" if answers else "a draft test",
        )
        return created

    # ---------------------------------------------------------------- helpers

    def _proposed_class(self, fields: dict[str, Any]) -> Class:
        """The class the individual was proposed as: its first, which must exist."""
        class_ids = fields.get("class_ids")
        first = class_ids[0] if isinstance(class_ids, list) and class_ids else None
        cls = (
            self._ontology.get_class(first)
            if isinstance(first, str) and not first.startswith("$")
            else None
        )
        if cls is None:
            raise ValueError(
                "It has no existing class to tell apart; decide the class it creates first"
            )
        return cls

    def _answers(self, proposed: Class, correct: Class | None) -> list[tuple[str, bool]]:
        """
        Each test between the two classes (with no other class, each test on the
        proposed class) that is not retired, with the answer the passage should
        get: a yes pulls toward the class it should be and away from the one it
        was proposed as. A test whose attachments disagree on that is left out.
        """
        wanted = {proposed.id: False}
        if correct is not None:
            wanted[correct.id] = True
        answers: list[tuple[str, bool]] = []
        for test in self._litmus.list_tests(entity_id=proposed.id):
            if test.taxonomy_id != proposed.taxonomy_id or test.state is LitmusState.RETIRED:
                continue
            on = [
                a
                for a in self._litmus.list_attachments(test.id)
                if a.entity_kind is AttachedKind.CLASS and a.entity_id in wanted
            ]
            if {a.entity_id for a in on} != set(wanted):
                continue
            # toward the class it should be, or away from the one it shouldn't: yes
            implied = {(a.polarity is Polarity.TOWARD) == wanted[a.entity_id] for a in on}
            if len(implied) == 1:
                answers.append((test.id, implied.pop()))
        return answers

    def _attach(self, proposed: Class, correct: Class | None) -> list[tuple[str, Polarity]]:
        """Where a draft test sits: toward the class it should be, away from the proposed."""
        if correct is not None:
            return [(correct.id, Polarity.TOWARD), (proposed.id, Polarity.AWAY)]
        return [(proposed.id, Polarity.TOWARD)]

    def _add_to_open_draft(
        self,
        proposed: Class,
        correct: Class | None,
        example: dict[str, Any],
        reason: str,
    ) -> ChangeProposal | None:
        """
        Add the example to an open why proposal on the taxonomy whose pending
        draft test sits on the same classes the same way; None when there is none.
        """
        wanted = {
            (entity_id, polarity.value) for entity_id, polarity in self._attach(proposed, correct)
        }
        for open_one in self._proposals.list_proposals(
            taxonomy_id=proposed.taxonomy_id,
            status=ProposalStatus.OPEN,
            source=ProposalSource.USER,
            limit=200,
        ):
            if open_one.source_detail != WHY_SOURCE_DETAIL:
                continue
            pending = [o for o in open_one.operations if o.status is OperationStatus.PENDING]
            for test in pending:
                if test.kind is not OperationKind.LITMUS_TEST or not test.ref:
                    continue
                on = {
                    (o.fields.get("entity_id"), o.fields.get("polarity"))
                    for o in pending
                    if o.kind is OperationKind.LITMUS_ATTACHMENT
                    and o.fields.get("test_id") == f"${test.ref}"
                }
                if on != wanted:
                    continue
                seq = max(o.seq for o in open_one.operations) + 1
                return self._proposals.amend(
                    open_one.id,
                    add=[
                        OperationDraft(
                            seq=seq,
                            op=OperationType.CREATE,
                            kind=OperationKind.LITMUS_EXAMPLE,
                            fields={
                                "test_id": f"${test.ref}",
                                "expected_answer": correct is not None,
                                **example,
                            },
                            rationale=reason,
                        )
                    ],
                )
        return None

    def _draft_test(
        self,
        proposed: Class,
        correct: Class | None,
        example: dict[str, Any],
        reason: str,
    ) -> list[OperationDraft]:
        """A draft test that tells the classes apart, its attachments, and the example."""
        if correct is not None:
            base = f"{_slug(correct)}_not_{_slug(proposed)}"
            question = f"Is this {_a(correct.title)} rather than {_a(proposed.title)}?"
            expected = True
        else:
            base = f"is_{_slug(proposed)}"
            question = f"Is this {_a(proposed.title)}?"
            expected = False
        drafts = [
            OperationDraft(
                seq=0,
                op=OperationType.CREATE,
                kind=OperationKind.LITMUS_TEST,
                ref="test",
                fields={
                    "identifier": self._free_identifier(proposed.taxonomy_id, base),
                    "question": question,
                },
                rationale=reason,
            )
        ]
        for entity_id, polarity in self._attach(proposed, correct):
            drafts.append(
                OperationDraft(
                    seq=len(drafts),
                    op=OperationType.CREATE,
                    kind=OperationKind.LITMUS_ATTACHMENT,
                    fields={
                        "test_id": "$test",
                        "entity_kind": AttachedKind.CLASS.value,
                        "entity_id": entity_id,
                        "polarity": polarity.value,
                    },
                )
            )
        drafts.append(
            OperationDraft(
                seq=len(drafts),
                op=OperationType.CREATE,
                kind=OperationKind.LITMUS_EXAMPLE,
                fields={"test_id": "$test", "expected_answer": expected, **example},
                rationale=reason,
            )
        )
        return drafts

    def _free_identifier(self, taxonomy_id: str, base: str) -> str:
        """base, or base_2, base_3... whichever no test of the taxonomy has."""
        taken = {t.identifier for t in self._litmus.list_tests(taxonomy_id)}
        n = 1
        candidate = base
        while candidate in taken:
            n += 1
            suffix = f"_{n}"
            candidate = base[: _MAX_IDENTIFIER - len(suffix)] + suffix
        return validate_identifier(candidate)


def _slug(cls: Class) -> str:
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


def _a(title: str) -> str:
    """The title with its indefinite article."""
    return f"{'an' if title[:1].lower() in 'aeiou' else 'a'} {title}"


def _title_of(fields: dict[str, Any]) -> str:
    title = fields.get("title")
    return title if isinstance(title, str) and title else "the element"


def _snippet(fields: dict[str, Any], evidence: list[dict[str, Any]]) -> str:
    """
    The passage the example is about: the individual's evidence quotes, else
    its title and description.
    """
    quotes = [
        item["quote"].strip()
        for item in evidence
        if isinstance(item, dict) and isinstance(item.get("quote"), str) and item["quote"].strip()
    ]
    if quotes:
        text = "\n…\n".join(dict.fromkeys(quotes))
    else:
        description = fields.get("description")
        text = _title_of(fields) + (
            f": {description}" if isinstance(description, str) and description else ""
        )
    if len(text) > MAX_SNIPPET_CHARS:
        text = text[: MAX_SNIPPET_CHARS - 1] + "…"
    return text
