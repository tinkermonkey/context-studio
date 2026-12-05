"""Port interfaces of the litmus context."""

from __future__ import annotations

from typing import Protocol

from domain.litmus.entities import LitmusAttachment, LitmusExample, LitmusTest


class LitmusRepository(Protocol):
    """Storage for litmus tests, their attachments and examples."""

    def save_test(self, test: LitmusTest) -> LitmusTest:
        """
        Create or replace a test.

        Raises:
            DuplicateLitmusError: if another test of its taxonomy has its identifier
        """
        ...

    def get_test(self, test_id: str) -> LitmusTest | None:
        """The test, or None."""
        ...

    def list_tests(
        self, taxonomy_id: str | None = None, entity_id: str | None = None
    ) -> list[LitmusTest]:
        """Every test, or a taxonomy's, or those attached to an entity, by identifier."""
        ...

    def delete_test(self, test_id: str) -> bool:
        """Delete a test with its attachments and examples; False if there was none."""
        ...

    def save_attachment(self, attachment: LitmusAttachment) -> LitmusAttachment:
        """
        Create or replace an attachment.

        Raises:
            LitmusNotFoundError: if its test doesn't exist
            DuplicateLitmusError: if the test already sits on that entity
        """
        ...

    def get_attachment(self, attachment_id: str) -> LitmusAttachment | None:
        """The attachment, or None."""
        ...

    def list_attachments(self, test_id: str) -> list[LitmusAttachment]:
        """A test's attachments, oldest first."""
        ...

    def delete_attachment(self, attachment_id: str) -> bool:
        """Delete an attachment; False if there was none."""
        ...

    def save_example(self, example: LitmusExample) -> LitmusExample:
        """
        Create or replace an example.

        Raises:
            LitmusNotFoundError: if its test doesn't exist
        """
        ...

    def get_example(self, example_id: str) -> LitmusExample | None:
        """The example, or None."""
        ...

    def list_examples(self, test_id: str) -> list[LitmusExample]:
        """A test's examples, oldest first."""
        ...

    def delete_example(self, example_id: str) -> bool:
        """Delete an example; False if there was none."""
        ...
