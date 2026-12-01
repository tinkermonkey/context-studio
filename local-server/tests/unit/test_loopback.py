"""Binding the server's loopback sockets: 127.0.0.1 and ::1 on one port, never a wider address."""

import errno
import socket
from collections.abc import Iterator

import pytest

from utils import loopback


@pytest.fixture
def opened() -> Iterator[list[socket.socket]]:
    """Sockets a test binds; closed afterwards."""
    sockets: list[socket.socket] = []
    yield sockets
    for sock in sockets:
        sock.close()


def ipv6_available() -> bool:
    try:
        with socket.socket(socket.AF_INET6) as sock:
            sock.bind(("::1", 0))
    except OSError:
        return False
    return True


class TestBindLoopback:
    def test_binds_both_loopback_addresses_on_one_port(self, opened: list[socket.socket]) -> None:
        if not ipv6_available():
            pytest.skip("no IPv6 loopback on this machine")
        sockets, port = loopback.bind_loopback(0, fall_back_when_taken=True)
        opened.extend(sockets)
        assert [sock.getsockname()[:2] for sock in sockets] == [("127.0.0.1", port), ("::1", port)]

    def test_a_free_port_is_kept(self, opened: list[socket.socket]) -> None:
        probe = loopback.bind_loopback_socket("127.0.0.1", 0)
        free = probe.getsockname()[1]
        probe.close()
        sockets, port = loopback.bind_loopback(free, fall_back_when_taken=True)
        opened.extend(sockets)
        assert port == free

    def test_a_taken_port_falls_back_to_another(self, opened: list[socket.socket]) -> None:
        holder = loopback.bind_loopback_socket("127.0.0.1", 0)
        opened.append(holder)
        holder.listen()
        taken = holder.getsockname()[1]
        sockets, port = loopback.bind_loopback(taken, fall_back_when_taken=True)
        opened.extend(sockets)
        assert port != taken
        assert sockets[0].getsockname() == ("127.0.0.1", port)

    def test_serves_ipv4_only_when_ipv6_cannot_be_bound(
        self, opened: list[socket.socket], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        real_bind = loopback.bind_loopback_socket

        def bind(address: str, port: int) -> socket.socket:
            if address == "::1":
                raise OSError(errno.EADDRNOTAVAIL, "no ipv6")
            return real_bind(address, port)

        monkeypatch.setattr(loopback, "bind_loopback_socket", bind)
        sockets, port = loopback.bind_loopback(0, fall_back_when_taken=True)
        opened.extend(sockets)
        assert [sock.getsockname()[:2] for sock in sockets] == [("127.0.0.1", port)]

    def test_an_error_other_than_a_taken_port_is_raised(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def bind(address: str, port: int) -> socket.socket:
            raise OSError(errno.EACCES, "denied")

        monkeypatch.setattr(loopback, "bind_loopback_socket", bind)
        with pytest.raises(OSError):
            loopback.bind_loopback(8765, fall_back_when_taken=True)

    def test_never_binds_a_lan_or_wildcard_address(
        self, opened: list[socket.socket], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        addresses: list[str] = []
        real_bind = loopback.bind_loopback_socket

        def bind(address: str, port: int) -> socket.socket:
            addresses.append(address)
            return real_bind(address, port)

        monkeypatch.setattr(loopback, "bind_loopback_socket", bind)
        sockets, _ = loopback.bind_loopback(0, fall_back_when_taken=True)
        opened.extend(sockets)
        assert set(addresses) == {"127.0.0.1", "::1"}

    def test_without_fallback_a_taken_port_is_an_error(self, opened: list[socket.socket]) -> None:
        holder = loopback.bind_loopback_socket("127.0.0.1", 0)
        opened.append(holder)
        holder.listen()
        with pytest.raises(OSError) as raised:
            loopback.bind_loopback(holder.getsockname()[1], fall_back_when_taken=False)
        assert raised.value.errno == errno.EADDRINUSE
