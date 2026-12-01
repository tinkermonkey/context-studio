"""Unit tests for what desktop_entry.serve() is made of: loopback binding, runtime.json, readiness."""

import errno
import io
import json
import os
import socket
import stat
import sys
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

import desktop_entry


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


class TestExitOnStdinEofFlag:
    def test_off_unless_asked_for(self) -> None:
        assert not desktop_entry.parse_args(["--data-dir", "d", "--log-dir", "l"]).exit_on_stdin_eof

    def test_on_with_the_flag(self) -> None:
        parsed = desktop_entry.parse_args(
            ["--data-dir", "d", "--log-dir", "l", "--exit-on-stdin-eof"]
        )
        assert parsed.exit_on_stdin_eof


class TestBindLoopback:
    def test_binds_both_loopback_addresses_on_one_port(self, opened: list[socket.socket]) -> None:
        if not ipv6_available():
            pytest.skip("no IPv6 loopback on this machine")
        sockets, port = desktop_entry.bind_loopback(0)
        opened.extend(sockets)
        assert [sock.getsockname()[:2] for sock in sockets] == [("127.0.0.1", port), ("::1", port)]

    def test_a_free_port_is_kept(self, opened: list[socket.socket]) -> None:
        probe = desktop_entry.bind_loopback_socket("127.0.0.1", 0)
        free = probe.getsockname()[1]
        probe.close()
        sockets, port = desktop_entry.bind_loopback(free)
        opened.extend(sockets)
        assert port == free

    def test_a_taken_port_falls_back_to_another(self, opened: list[socket.socket]) -> None:
        holder = desktop_entry.bind_loopback_socket("127.0.0.1", 0)
        opened.append(holder)
        holder.listen()
        taken = holder.getsockname()[1]
        sockets, port = desktop_entry.bind_loopback(taken)
        opened.extend(sockets)
        assert port != taken
        assert sockets[0].getsockname() == ("127.0.0.1", port)

    def test_serves_ipv4_only_when_ipv6_cannot_be_bound(
        self, opened: list[socket.socket], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        real_bind = desktop_entry.bind_loopback_socket

        def bind(address: str, port: int) -> socket.socket:
            if address == "::1":
                raise OSError(errno.EADDRNOTAVAIL, "no ipv6")
            return real_bind(address, port)

        monkeypatch.setattr(desktop_entry, "bind_loopback_socket", bind)
        sockets, port = desktop_entry.bind_loopback(0)
        opened.extend(sockets)
        assert [sock.getsockname()[:2] for sock in sockets] == [("127.0.0.1", port)]

    def test_an_error_other_than_a_taken_port_is_raised(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def bind(address: str, port: int) -> socket.socket:
            raise OSError(errno.EACCES, "denied")

        monkeypatch.setattr(desktop_entry, "bind_loopback_socket", bind)
        with pytest.raises(OSError):
            desktop_entry.bind_loopback(8765)

    def test_never_binds_a_lan_or_wildcard_address(
        self, opened: list[socket.socket], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        addresses: list[str] = []
        real_bind = desktop_entry.bind_loopback_socket

        def bind(address: str, port: int) -> socket.socket:
            addresses.append(address)
            return real_bind(address, port)

        monkeypatch.setattr(desktop_entry, "bind_loopback_socket", bind)
        sockets, _ = desktop_entry.bind_loopback(0)
        opened.extend(sockets)
        assert set(addresses) == {"127.0.0.1", "::1"}


class TestRuntimeFile:
    def test_holds_the_urls_and_pid_and_no_token(self, tmp_path: Path) -> None:
        path = tmp_path / "runtime.json"
        desktop_entry.write_runtime_file(path, 8766)
        assert json.loads(path.read_text()) == {
            "url": "http://127.0.0.1:8766",
            "mcp_url": "http://127.0.0.1:8766/mcp",
            "port": 8766,
            "pid": os.getpid(),
        }
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert not (tmp_path / "runtime.json.tmp").exists()

    def test_replaces_an_earlier_file(self, tmp_path: Path) -> None:
        path = tmp_path / "runtime.json"
        path.write_text("stale")
        desktop_entry.write_runtime_file(path, 9000)
        assert json.loads(path.read_text())["port"] == 9000


class FakeServer:
    def __init__(self) -> None:
        self.started = False
        self.should_exit = False


class TestAnnounceWhenListening:
    def test_writes_runtime_json_then_prints_the_ready_line(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        server, path, finished = FakeServer(), tmp_path / "runtime.json", threading.Event()
        thread = threading.Thread(
            target=desktop_entry.announce_when_listening, args=(server, 8801, path, finished)
        )
        thread.start()
        assert capsys.readouterr().out == ""  # not listening yet
        assert not path.exists()
        server.started = True
        thread.join(timeout=5)
        assert capsys.readouterr().out == 'CS_READY {"port": 8801}\n'
        assert json.loads(path.read_text())["port"] == 8801

    def test_says_nothing_when_the_server_stops_without_listening(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        finished = threading.Event()
        finished.set()
        desktop_entry.announce_when_listening(
            FakeServer(), 8801, tmp_path / "runtime.json", finished
        )
        assert capsys.readouterr().out == ""
        assert not (tmp_path / "runtime.json").exists()


class TestStopWhenStdinCloses:
    def test_asks_the_server_to_exit_at_end_of_file(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"some input")))
        server = FakeServer()
        desktop_entry.stop_when_stdin_closes(server)
        assert server.should_exit
