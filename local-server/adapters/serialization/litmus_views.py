"""
The read view of litmus tests, shared by REST (GET /api/litmus-tests) and the
list_litmus_tests and get_litmus_test tools, so both show the same thing (#1993).

A test is shown with its attachments, each entity named by its title and kind
so a reader needn't look it up (`found` is false for one that no longer
exists), and with its examples, or only their count in a list.
"""

from __future__ import annotations

from typing import Any

from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest
from domain.litmus.services import LitmusService


def attachment_view(service: LitmusService, attachment: LitmusAttachment) -> dict[str, Any]:
    entity = service.attached_entity(attachment)
    return {
        "id": attachment.id,
        "entity_kind": attachment.entity_kind.value,
        "entity_id": attachment.entity_id,
        "polarity": attachment.polarity.value,
        "found": entity.found,
        "title": entity.title,
        "identifier": entity.identifier,
    }


def example_view(example: LitmusExample) -> dict[str, Any]:
    return {
        "id": example.id,
        "snippet": example.snippet,
        "expected_answer": example.expected_answer,
        "reason": example.reason,
        "origin": example.origin.value,
    }


def litmus_test_view(
    service: LitmusService, test: LitmusTest, with_examples: bool = True
) -> dict[str, Any]:
    """A test with its attachments and its examples (or, without them, their count)."""
    examples = service.list_examples(test.id)
    view: dict[str, Any] = {
        "id": test.id,
        "taxonomy_id": test.taxonomy_id,
        "identifier": test.identifier,
        "question": test.question,
        "state": test.state.value,
        "measured_agreement": test.measured_agreement,
        "measured_examples": test.measured_examples,
        "created_at": test.created_at.isoformat(),
        "last_modified": test.last_modified.isoformat(),
        "attachments": [attachment_view(service, a) for a in service.list_attachments(test.id)],
        "example_count": len(examples),
    }
    if with_examples:
        view["examples"] = [example_view(e) for e in examples]
    return view
