"""Unit tests for what desktop_entry.serve() is made of: loopback binding, runtime.json, readiness."""

import io
import json
import os
import stat
import sys
import threading
from pathlib import Path

import pytest

import desktop_entry


class TestExitOnStdinEofFlag:
    def test_off_unless_asked_for(self) -> None:
        assert not desktop_entry.parse_args(["--data-dir", "d", "--log-dir", "l"]).exit_on_stdin_eof

    def test_on_with_the_flag(self) -> None:
        parsed = desktop_entry.parse_args(
            ["--data-dir", "d", "--log-dir", "l", "--exit-on-stdin-eof"]
        )
        assert parsed.exit_on_stdin_eof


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
