"""Exceptions raised by the litmus context."""


class LitmusError(Exception):
    """Base class for litmus errors."""


class InvalidLitmusError(LitmusError, ValueError):
    """A test, attachment or example is malformed, or names what isn't there."""


class LitmusNotFoundError(LitmusError):
    """No litmus test, attachment or example has the given id."""


class DuplicateLitmusError(LitmusError):
    """A test's identifier is taken in its taxonomy, or a test already sits on that entity."""
