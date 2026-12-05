"""In-memory LitmusRepository for domain unit tests."""

from __future__ import annotations

from dataclasses import replace

from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest
from domain.litmus.exceptions import DuplicateLitmusError, LitmusNotFoundError


class FakeLitmusRepository:
    """Tests, attachments and examples in dicts, with the store's uniqueness rules."""

    def __init__(self) -> None:
        self.tests: dict[str, LitmusTest] = {}
        self.attachments: dict[str, LitmusAttachment] = {}
        self.examples: dict[str, LitmusExample] = {}

    def save_test(self, test: LitmusTest) -> LitmusTest:
        for other in self.tests.values():
            if (
                other.id != test.id
                and other.taxonomy_id == test.taxonomy_id
                and other.identifier == test.identifier
            ):
                raise DuplicateLitmusError(f"Litmus test {test.identifier} already exists")
        self.tests[test.id] = replace(test)
        return test

    def get_test(self, test_id: str) -> LitmusTest | None:
        return self.tests.get(test_id)

    def list_tests(
        self, taxonomy_id: str | None = None, entity_id: str | None = None
    ) -> list[LitmusTest]:
        attached = {a.test_id for a in self.attachments.values() if a.entity_id == entity_id}
        found = [
            t
            for t in self.tests.values()
            if (taxonomy_id is None or t.taxonomy_id == taxonomy_id)
            and (entity_id is None or t.id in attached)
        ]
        return sorted(found, key=lambda t: (t.identifier, t.id))

    def delete_test(self, test_id: str) -> bool:
        if self.tests.pop(test_id, None) is None:
            return False
        self.attachments = {k: a for k, a in self.attachments.items() if a.test_id != test_id}
        self.examples = {k: e for k, e in self.examples.items() if e.test_id != test_id}
        return True

    def save_attachment(self, attachment: LitmusAttachment) -> LitmusAttachment:
        self._require_test(attachment.test_id)
        for other in self.attachments.values():
            if (
                other.id != attachment.id
                and other.test_id == attachment.test_id
                and other.entity_id == attachment.entity_id
            ):
                raise DuplicateLitmusError("The test already sits on that entity")
        self.attachments[attachment.id] = replace(attachment)
        return attachment

    def get_attachment(self, attachment_id: str) -> LitmusAttachment | None:
        return self.attachments.get(attachment_id)

    def list_attachments(self, test_id: str) -> list[LitmusAttachment]:
        return [a for a in self.attachments.values() if a.test_id == test_id]

    def delete_attachment(self, attachment_id: str) -> bool:
        return self.attachments.pop(attachment_id, None) is not None

    def save_example(self, example: LitmusExample) -> LitmusExample:
        self._require_test(example.test_id)
        self.examples[example.id] = replace(example)
        return example

    def get_example(self, example_id: str) -> LitmusExample | None:
        return self.examples.get(example_id)

    def list_examples(self, test_id: str) -> list[LitmusExample]:
        return [e for e in self.examples.values() if e.test_id == test_id]

    def delete_example(self, example_id: str) -> bool:
        return self.examples.pop(example_id, None) is not None

    def _require_test(self, test_id: str) -> None:
        if test_id not in self.tests:
            raise LitmusNotFoundError(f"Litmus test {test_id} not found")
