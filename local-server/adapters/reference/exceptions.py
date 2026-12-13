"""Exceptions for reference source adapters."""

from collections.abc import Iterator
from contextlib import contextmanager

import httpx

from utils.logger import get_logger

logger = get_logger(__name__)


class ReferenceSourceError(Exception):
    """Base exception for reference source operations.

    The message is a plain reason fit to show a user ("ConceptNet answered HTTP 502").
    """

    pass


class ReferenceSourceNetworkError(ReferenceSourceError):
    """Network connectivity issue accessing a reference source."""

    pass


class ReferenceSourceTimeoutError(ReferenceSourceError):
    """Request to a reference source timed out."""

    pass


class ReferenceSourceHTTPError(ReferenceSourceError):
    """HTTP error response from a reference source."""

    pass


class ReferenceSourceParseError(ReferenceSourceError):
    """Failed to parse response from a reference source."""

    pass


@contextmanager
def raise_reference_source_errors(source_name: str, action: str) -> Iterator[None]:
    """
    Turn the errors an upstream request can raise into the typed source errors.

    A source that is down must not look like a source with no results, so the
    adapters wrap each upstream call (the request, reading the body, parsing it)
    in this instead of catching and returning an empty list.

    Args:
        source_name: Name shown in the reason (e.g. "ConceptNet")
        action: What was being done, for the log (e.g. "search for 'water'")

    Raises:
        ReferenceSourceTimeoutError: The request timed out
        ReferenceSourceNetworkError: The source could not be reached
        ReferenceSourceHTTPError: The source answered an error status, or the
            request failed some other way
        ReferenceSourceParseError: The answer was not valid JSON
    """
    try:
        yield
    except httpx.TimeoutException as e:
        logger.warning(f"{source_name} timed out during {action}: {e}")
        raise ReferenceSourceTimeoutError(f"{source_name} did not answer in time") from e
    except httpx.NetworkError as e:
        logger.warning(f"{source_name} network error during {action}: {e}")
        raise ReferenceSourceNetworkError(f"Could not reach {source_name}") from e
    except httpx.HTTPStatusError as e:
        status_code = e.response.status_code
        logger.warning(f"{source_name} answered HTTP {status_code} during {action}: {e}")
        raise ReferenceSourceHTTPError(f"{source_name} answered HTTP {status_code}") from e
    except httpx.HTTPError as e:
        logger.warning(f"{source_name} HTTP error during {action}: {e}")
        raise ReferenceSourceHTTPError(f"{source_name} request failed ({type(e).__name__})") from e
    except ValueError as e:
        logger.warning(f"{source_name} JSON parse error during {action}: {e}")
        raise ReferenceSourceParseError(f"{source_name} answered with unreadable data") from e


def failure_reason(source_name: str, error: BaseException) -> str:
    """
    The reason to show for a source that raised.

    A ReferenceSourceError already carries one. Anything else is a defect, so the
    reason names it rather than passing on its message.
    """
    if isinstance(error, ReferenceSourceError):
        return str(error)
    return f"{source_name} failed unexpectedly ({type(error).__name__})"
