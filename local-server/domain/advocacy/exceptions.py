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


class EmptyPanelError(AdvocacyError):
    """A review would ask the taxonomy's panel, and it has no advocates."""

    def __init__(self, taxonomy_id: str) -> None:
        self.taxonomy_id = taxonomy_id
        super().__init__("The taxonomy's panel has no advocates; seat some, or name advocate_ids")


class DuplicateAdvocateError(AdvocacyError):
    """Another advocate already has that name."""

    def __init__(self, name: str) -> None:
        self.name = name
        super().__init__(f"An advocate named '{name}' already exists")


class OperationNotInProposalError(AdvocacyError):
    """The proposal has no operation with that seq."""

    def __init__(self, proposal_id: str, seq: int) -> None:
        self.proposal_id = proposal_id
        self.seq = seq
        super().__init__(f"Change proposal {proposal_id} has no operation {seq}")


class AdvocateEditConflictError(AdvocacyError):
    """Another edit already made this version of the advocate with a different persona."""

    def __init__(self, advocate_id: str, version: int) -> None:
        self.advocate_id = advocate_id
        self.version = version
        super().__init__(
            f"Advocate {advocate_id} was edited to version {version} meanwhile; read it again"
        )
