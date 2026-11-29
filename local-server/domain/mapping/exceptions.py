"""Exceptions raised by the mapping context."""


class MappingError(Exception):
    """Base class for mapping errors."""


class InvalidMappingRuleError(MappingError, ValueError):
    """A rule's params don't fit its kind, or a mapping's settings are malformed."""


class MappingNotFoundError(MappingError):
    """No mapping, or no rule, has the given id."""


class DuplicateMappingError(MappingError):
    """A mapping with that identifier already exists on the source taxonomy."""
