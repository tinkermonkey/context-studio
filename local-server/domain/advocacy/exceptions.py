"""Exceptions raised by the advocacy context."""


class AdvocacyError(Exception):
    """Base class for advocacy errors."""


class AdvocateNotFoundError(AdvocacyError):
    """No advocate has the given id."""

    def __init__(self, advocate_id: str) -> None:
        self.advocate_id = advocate_id
        super().__init__(f"Advocate {advocate_id} not found")


class AdvocateRetiredError(AdvocacyError):
    """The advocate is retired: it can't be edited or seated on a panel."""

    def __init__(self, advocate_id: str) -> None:
        self.advocate_id = advocate_id
        super().__init__(f"Advocate {advocate_id} is retired")


class DuplicateAdvocateError(AdvocacyError):
    """Another advocate already has that name."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"An advocate named '{name}' already exists")
