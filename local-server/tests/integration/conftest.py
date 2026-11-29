"""
Shared fixtures for integration tests.

Provides common infrastructure for all integration tests:
- Network blocking to prevent outgoing calls during CI
- Database fixtures
- Event publisher fixtures
- LLM mock fixtures
"""

import ipaddress
import socket as socket_module
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from adapters.persistence.sqlite.models import Base

_original_connect = socket_module.socket.connect
_original_connect_ex = socket_module.socket.connect_ex


def _is_loopback(host) -> bool:
    """Whether a connect target is this machine: 127.0.0.0/8, ::1 or localhost."""
    if not isinstance(host, str):
        return False
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.split("%")[0]).is_loopback
    except ValueError:
        return False


def _refuse_non_loopback(sock, address) -> None:
    """Raise unless the socket is local (AF_UNIX) or the address is on loopback."""
    if sock.family not in (socket_module.AF_INET, socket_module.AF_INET6):
        return
    host = address[0] if isinstance(address, tuple) else address
    if not _is_loopback(host):
        raise RuntimeError(
            f"Network access is blocked during test runs: {address}. "
            "Only loopback (127.0.0.1, ::1) is allowed. "
            "If this test requires external network access, "
            "mark it with @pytest.mark.external_network"
        )


def _loopback_only_connect(sock, address):
    _refuse_non_loopback(sock, address)
    return _original_connect(sock, address)


def _loopback_only_connect_ex(sock, address):
    _refuse_non_loopback(sock, address)
    return _original_connect_ex(sock, address)


@pytest.fixture(autouse=True)
def block_network(request):
    """Block outgoing network calls by default; loopback stays open.

    A test can run a real listener on 127.0.0.1 or ::1 (a fake upstream, a
    redirect server) and connect to it with no override. A connection to any
    other address, DNS lookups included, raises.

    Tests can opt-out with @pytest.mark.external_network marker. Per the
    marker registration in pytest.ini, @pytest.mark.real_llm also implies
    external_network — a real_llm test is pointless if it can't reach the
    network. Recording cassettes (--refresh-cassettes) calls the real
    provider, so it lifts the block too.
    """
    if (
        "external_network" in request.keywords
        or "real_llm" in request.keywords
        or request.config.getoption("--refresh-cassettes", default=False)
    ):
        yield
        return

    with (
        patch.object(socket_module.socket, "connect", _loopback_only_connect),
        patch.object(socket_module.socket, "connect_ex", _loopback_only_connect_ex),
    ):
        yield


@pytest.fixture
def db_session():
    """Create a temporary database session for integration tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        db_url = f"sqlite:///{db_path}"

        engine = create_engine(db_url)
        Base.metadata.create_all(engine)

        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()

        try:
            yield session
        finally:
            session.close()
