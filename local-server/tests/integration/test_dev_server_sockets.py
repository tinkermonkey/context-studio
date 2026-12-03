"""
`python app.py` (what dev.sh runs) listens on 127.0.0.1 and ::1, so `localhost` works
whichever address a client resolves it to (#1692), and keeps its one port.
"""

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

from adapters.persistence.sqlite.migrate import DatabaseKind, upgrade_to_head

SERVER_DIR = Path(__file__).resolve().parents[2]
START_TIMEOUT_SECONDS = 90
STOP_TIMEOUT_SECONDS = 30


def ipv6_available() -> bool:
    try:
        with socket.socket(socket.AF_INET6) as sock:
            sock.bind(("::1", 0))
    except OSError:
        return False
    return True


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def write_dev_config(folder: Path, port: int) -> Path:
    """A config.json for `python app.py` with every database in the folder, migrated."""
    folder.mkdir(parents=True, exist_ok=True)
    config = {
        "server": {"port": port},
        "embedding": {"provider": "fake"},
        "database": {
            "local_db_path": str(folder / "local.db"),
            "operations_db_path": str(folder / "operations.db"),
        },
        "reference": {
            "reference_db_path": str(folder / "reference.db"),
            "proxy": {"cache_db_path": str(folder / "reference_api_cache.db")},
        },
    }
    config_path = folder / "config.json"
    config_path.write_text(json.dumps(config))
    upgrade_to_head(DatabaseKind.LOCAL, folder / "local.db")
    upgrade_to_head(DatabaseKind.OPERATIONS, folder / "operations.db")
    return config_path


def test_answers_on_both_loopback_addresses_and_localhost(tmp_path: Path) -> None:
    if not ipv6_available():
        pytest.skip("no IPv6 loopback on this machine")
    port = free_port()
    config_path = write_dev_config(tmp_path, port)
    process = subprocess.Popen(
        [sys.executable, str(SERVER_DIR / "app.py")],
        cwd=tmp_path,
        env={**os.environ, "CONFIG_PATH": str(config_path)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.monotonic() + START_TIMEOUT_SECONDS
        while True:
            assert process.poll() is None, "the dev server exited"
            assert time.monotonic() < deadline, "the dev server did not answer"
            try:
                httpx.get(f"http://127.0.0.1:{port}/api/v1/admin/health", timeout=2)
                break
            except httpx.TransportError:
                time.sleep(0.5)
        for host in ("127.0.0.1", "[::1]", "localhost"):
            health = httpx.get(f"http://{host}:{port}/api/v1/admin/health", timeout=5)
            assert health.status_code == 200, host
    finally:
        process.terminate()
        process.wait(timeout=STOP_TIMEOUT_SECONDS)


def test_a_taken_port_is_an_error_not_a_fallback(tmp_path: Path) -> None:
    """The UI's dev proxy expects server.port."""
    with socket.socket() as holder:
        holder.bind(("127.0.0.1", 0))
        holder.listen()
        config_path = write_dev_config(tmp_path, holder.getsockname()[1])
        process = subprocess.run(
            [sys.executable, str(SERVER_DIR / "app.py")],
            cwd=tmp_path,
            env={**os.environ, "CONFIG_PATH": str(config_path)},
            capture_output=True,
            text=True,
            timeout=START_TIMEOUT_SECONDS,
        )
    assert process.returncode != 0
    assert "Address already in use" in process.stderr


def test_a_database_behind_the_code_stops_the_start_and_names_the_command(
    tmp_path: Path,
) -> None:
    """From source the server does not migrate a developer's database: it says how (#1887)."""
    config_path = write_dev_config(tmp_path, free_port())
    (tmp_path / "local.db").unlink()

    process = subprocess.run(
        [sys.executable, str(SERVER_DIR / "app.py")],
        cwd=tmp_path,
        env={**os.environ, "CONFIG_PATH": str(config_path)},
        capture_output=True,
        text=True,
        timeout=START_TIMEOUT_SECONDS,
    )

    assert process.returncode != 0
    assert "the database schema is behind the code" in process.stderr
    assert "python scripts/run_migrations.py local upgrade head" in process.stderr
    assert "operations upgrade head" not in process.stderr
    assert not (tmp_path / "local.db").exists()
