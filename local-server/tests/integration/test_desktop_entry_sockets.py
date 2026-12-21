"""
Start the server through desktop_entry.py as the desktop shell does and check how it is
reached: the ready line, both loopback addresses, the fallback when the port is taken,
runtime.json, and a stop when stdin closes.
"""

import json
import queue
import socket
import subprocess
import sys
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import httpx
import pytest

SERVER_DIR = Path(__file__).resolve().parents[2]
START_TIMEOUT_SECONDS = 90
STOP_TIMEOUT_SECONDS = 30
READY_PREFIX = "CS_READY "


def ipv6_available() -> bool:
    try:
        with socket.socket(socket.AF_INET6) as sock:
            sock.bind(("::1", 0))
    except OSError:
        return False
    return True


@dataclass
class RunningServer:
    process: "subprocess.Popen[str]"
    port: int
    runtime_path: Path


def read_lines(process: "subprocess.Popen[str]", lines: "queue.Queue[str | None]") -> None:
    assert process.stdout is not None
    for line in process.stdout:
        lines.put(line.rstrip("\n"))
    lines.put(None)


def launch(
    data_dir: Path, log_dir: Path, config_port: int, extra_args: Sequence[str] = ()
) -> "subprocess.Popen[str]":
    """Start desktop_entry.py as the shell does (stdin and stdout piped), config.json naming config_port."""
    data_dir.mkdir(parents=True, exist_ok=True)
    config = {"server": {"port": config_port}, "embedding": {"provider": "fake"}}
    (data_dir / "config.json").write_text(json.dumps(config))
    return subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            str(SERVER_DIR / "desktop_entry.py"),
            "--data-dir",
            str(data_dir),
            "--log-dir",
            str(log_dir),
            "--exit-on-stdin-eof",
            *extra_args,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def start_server(
    data_dir: Path, log_dir: Path, port: int, extra_args: Sequence[str] = ()
) -> RunningServer:
    """Run desktop_entry.py with a stdin pipe and wait for its ready line."""
    process = launch(data_dir, log_dir, port, extra_args)
    lines: "queue.Queue[str | None]" = queue.Queue()
    threading.Thread(target=read_lines, args=(process, lines), daemon=True).start()
    output: list[str] = []
    try:
        while True:
            try:
                line = lines.get(timeout=START_TIMEOUT_SECONDS)
            except queue.Empty:
                pytest.fail("no ready line:\n" + "\n".join(output))
            if line is None:
                pytest.fail("the server exited before it was ready:\n" + "\n".join(output))
            if line.startswith(READY_PREFIX):
                ready_port = json.loads(line[len(READY_PREFIX) :])["port"]
                return RunningServer(process, ready_port, data_dir / "runtime.json")
            output.append(line)
    except BaseException:
        process.kill()
        process.wait()
        raise


@contextmanager
def running_server(
    data_dir: Path, log_dir: Path, port: int, extra_args: Sequence[str] = ()
) -> Iterator[RunningServer]:
    server = start_server(data_dir, log_dir, port, extra_args)
    try:
        yield server
    finally:
        if server.process.poll() is None:
            server.process.kill()
        server.process.wait()
        assert server.process.stdin is not None
        server.process.stdin.close()


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_answers_on_both_loopback_addresses_and_localhost(tmp_path: Path) -> None:
    if not ipv6_available():
        pytest.skip("no IPv6 loopback on this machine")
    port = free_port()
    with running_server(tmp_path / "data", tmp_path / "logs", port) as server:
        assert server.port == port
        for host in ("127.0.0.1", "[::1]", "localhost"):
            health = httpx.get(f"http://{host}:{port}/api/v1/admin/health", timeout=5)
            assert health.status_code == 200, host


def test_a_taken_port_falls_back_and_is_announced(tmp_path: Path) -> None:
    with socket.socket() as holder:
        holder.bind(("127.0.0.1", 0))
        holder.listen()
        taken = holder.getsockname()[1]
        with running_server(tmp_path / "data", tmp_path / "logs", taken) as server:
            assert server.port != taken
            health = httpx.get(f"http://127.0.0.1:{server.port}/api/v1/admin/health", timeout=5)
            assert health.status_code == 200
            runtime = json.loads(server.runtime_path.read_text())
            assert runtime["port"] == server.port
            assert runtime["mcp_url"] == f"http://127.0.0.1:{server.port}/mcp"
            assert runtime["pid"] == server.process.pid


def test_closing_stdin_stops_the_server_and_removes_runtime_json(tmp_path: Path) -> None:
    with running_server(tmp_path / "data", tmp_path / "logs", free_port()) as server:
        assert server.runtime_path.exists()
        assert server.process.stdin is not None
        server.process.stdin.close()
        assert server.process.wait(timeout=STOP_TIMEOUT_SECONDS) == 0
        assert not server.runtime_path.exists()


class TestFixedPort:
    """--port N: exactly N, whatever config.json says, and a start-up error when N is taken."""

    def test_holds_the_port_it_is_given_over_the_one_in_config_json(self, tmp_path: Path) -> None:
        wanted = free_port()
        with running_server(
            tmp_path / "data", tmp_path / "logs", free_port(), ["--port", str(wanted)]
        ) as server:
            assert server.port == wanted
            health = httpx.get(f"http://127.0.0.1:{wanted}/api/v1/admin/health", timeout=5)
            assert health.status_code == 200

    def test_a_taken_port_is_an_error_naming_the_port_and_nothing_is_served(
        self, tmp_path: Path
    ) -> None:
        with socket.socket() as holder:
            holder.bind(("127.0.0.1", 0))
            holder.listen()
            taken = holder.getsockname()[1]
            process = launch(
                tmp_path / "data", tmp_path / "logs", free_port(), ["--port", str(taken)]
            )
            try:
                output, _ = process.communicate(timeout=START_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                raise

        assert process.returncode != 0
        assert f"Port {taken} on 127.0.0.1 is already in use" in output
        assert READY_PREFIX not in output
        assert not (tmp_path / "data" / "runtime.json").exists()
