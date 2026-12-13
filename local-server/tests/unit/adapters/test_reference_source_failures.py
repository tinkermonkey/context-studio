"""A reference source that is down raises a typed error; it never looks like "no results" (#1877)."""

import os
import sys

import httpx
import pytest

sys.path.append(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
)

from adapters.reference import conceptnet, dbpedia, wikidata
from adapters.reference.exceptions import (
    ReferenceSourceError,
    ReferenceSourceHTTPError,
    ReferenceSourceNetworkError,
    ReferenceSourceParseError,
    ReferenceSourceTimeoutError,
    failure_reason,
    raise_reference_source_errors,
)

SOURCES = [
    (wikidata, wikidata.WikidataSource, "Wikidata"),
    (dbpedia, dbpedia.DBpediaSource, "DBpedia"),
    (conceptnet, conceptnet.ConceptNetSource, "ConceptNet"),
]

# What each source answers when it has nothing for the term
NO_MATCH: dict[str, dict] = {
    "Wikidata": {"search": []},
    "DBpedia": {"docs": []},
    "ConceptNet": {"edges": []},
}

FAILURES = [
    (
        "status 502",
        lambda request: httpx.Response(502, request=request),
        ReferenceSourceHTTPError,
        "{name} answered HTTP 502",
    ),
    (
        "timeout",
        httpx.ReadTimeout("slow"),
        ReferenceSourceTimeoutError,
        "{name} did not answer in time",
    ),
    (
        "refused connection",
        httpx.ConnectError("refused"),
        ReferenceSourceNetworkError,
        "Could not reach {name}",
    ),
    (
        "body that is not JSON",
        lambda request: httpx.Response(200, text="<html>Bad gateway</html>", request=request),
        ReferenceSourceParseError,
        "{name} answered with unreadable data",
    ),
]


def _answer(behaviour, request: httpx.Request) -> httpx.Response:
    """Play one FAILURES behaviour: raise it, or build the response it describes."""
    if isinstance(behaviour, Exception):
        raise behaviour
    return behaviour(request)


@pytest.fixture
def upstream(monkeypatch):
    """Point httpx.get (the sync path) at a behaviour a test sets with .behaviour."""

    class Upstream:
        behaviour = None

    def fake_get(url, **kwargs):
        return _answer(Upstream.behaviour, httpx.Request("GET", url))

    for module, _, _ in SOURCES:
        monkeypatch.setattr(module.httpx, "get", fake_get)
    return Upstream


@pytest.mark.parametrize("module,source_class,name", SOURCES)
@pytest.mark.parametrize("label,behaviour,error_class,message", FAILURES)
def test_search_raises_a_typed_error_when_the_upstream_fails(
    upstream, module, source_class, name, label, behaviour, error_class, message
):
    upstream.behaviour = behaviour

    with pytest.raises(error_class) as raised:
        source_class(timeout=1).search("water")

    assert str(raised.value) == message.format(name=name)


@pytest.mark.parametrize("module,source_class,name", SOURCES)
@pytest.mark.parametrize("label,behaviour,error_class,message", FAILURES)
@pytest.mark.asyncio
async def test_search_async_raises_a_typed_error_when_the_upstream_fails(
    module, source_class, name, label, behaviour, error_class, message
):
    """The async path through a client (as the cassette tests and the routes use it)."""
    transport = httpx.MockTransport(lambda request: _answer(behaviour, request))
    async with httpx.AsyncClient(transport=transport) as client:
        source = source_class(timeout=1, async_client=client)

        with pytest.raises(error_class) as raised:
            await source.search_async("water")

    assert str(raised.value) == message.format(name=name)


@pytest.mark.parametrize("module,source_class,name", SOURCES)
def test_search_returns_no_results_when_the_source_has_no_match(
    upstream, module, source_class, name
):
    upstream.behaviour = lambda request: httpx.Response(200, json=NO_MATCH[name], request=request)

    assert source_class(timeout=1).search("zzzzzz") == []


@pytest.mark.parametrize(
    "module,source_class,name",
    [source for source in SOURCES if source[2] != "DBpedia"],
)
@pytest.mark.parametrize("label,behaviour,error_class,message", FAILURES)
def test_get_relations_raises_a_typed_error_when_the_upstream_fails(
    upstream, module, source_class, name, label, behaviour, error_class, message
):
    """DBpedia has no relations lookup (it answers an empty list by design)."""
    upstream.behaviour = behaviour
    uri = "http://www.wikidata.org/entity/Q42" if name == "Wikidata" else "/c/en/water"

    with pytest.raises(error_class) as raised:
        source_class(timeout=1).get_relations(uri)

    assert str(raised.value) == message.format(name=name)


def test_the_cause_of_a_failure_is_kept():
    with pytest.raises(ReferenceSourceTimeoutError) as raised:
        with raise_reference_source_errors("ConceptNet", "search for 'water'"):
            raise httpx.ReadTimeout("slow")

    assert isinstance(raised.value.__cause__, httpx.ReadTimeout)


def test_failure_reason_of_a_source_error_is_its_message():
    error = ReferenceSourceHTTPError("ConceptNet answered HTTP 502")

    assert failure_reason("ConceptNet", error) == "ConceptNet answered HTTP 502"


def test_failure_reason_of_a_defect_names_the_source_and_the_error_type():
    assert (
        failure_reason("ConceptNet", KeyError("edges"))
        == "ConceptNet failed unexpectedly (KeyError)"
    )


def test_every_typed_error_is_a_reference_source_error():
    for error_class in (
        ReferenceSourceHTTPError,
        ReferenceSourceNetworkError,
        ReferenceSourceParseError,
        ReferenceSourceTimeoutError,
    ):
        assert issubclass(error_class, ReferenceSourceError)
