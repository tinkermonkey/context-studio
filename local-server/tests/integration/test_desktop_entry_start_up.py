"""
Start the server through desktop_entry.py, as the desktop shell does, in a scratch
app-data folder: a fresh folder comes up migrated and healthy, an existing one is
backed up and upgraded, and nothing is written inside the server's own folder.
"""

import json
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import httpx
from alembic import command
from alembic.script import ScriptDirectory

from adapters.persistence.sqlite.migrate import DatabaseKind, _alembic_config, _current_revision

SERVER_DIR = Path(__file__).resolve().parents[2]
START_TIMEOUT_SECONDS = 90


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def server_folder_files() -> dict[Path, tuple[int, int]]:
    """Every database, backup and config file in the server's folder, with its mtime and size."""
    suffixes = {".db", ".json", ".bak"}
    return {
        path: (path.stat().st_mtime_ns, path.stat().st_size)
        for path in SERVER_DIR.rglob("*")
        if path.suffix in suffixes
        and path.is_file()
        and not {".venv", "node_modules"} & set(path.relative_to(SERVER_DIR).parts)
    }


def server_starts_logged_beside_the_source() -> int:
    """How many times the source's own log file records a server start."""
    log = SERVER_DIR / "logs" / "context_studio.log"
    return (
        log.read_text(errors="replace").count("Starting Context Studio server")
        if log.exists()
        else 0
    )


@contextmanager
def running_desktop_server(data_dir: Path, log_dir: Path, port: int) -> Iterator[None]:
    """Run desktop_entry.py until the server answers its health check, then stop it."""
    process = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            str(SERVER_DIR / "desktop_entry.py"),
            "--data-dir",
            str(data_dir),
            "--log-dir",
            str(log_dir),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    assert process.stdout is not None
    try:
        deadline = time.monotonic() + START_TIMEOUT_SECONDS
        while True:
            assert process.poll() is None, f"the server exited:\n{process.stdout.read()}"
            assert time.monotonic() < deadline, "the server did not become healthy"
            try:
                health = httpx.get(f"http://127.0.0.1:{port}/api/v1/admin/health", timeout=2)
            except httpx.TransportError:
                time.sleep(0.5)
                continue
            assert health.status_code == 200
            assert health.json()["database_connected"] is True
            break
        yield
    finally:
        process.terminate()
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        process.stdout.close()


def write_seed_config(data_dir: Path, port: int) -> None:
    """What a user (or this test) puts in config.json before the first start."""
    data_dir.mkdir(parents=True, exist_ok=True)
    config = {"server": {"port": port}, "embedding": {"provider": "fake"}}
    (data_dir / "config.json").write_text(json.dumps(config))


def test_fresh_folder_comes_up_migrated_and_healthy_without_touching_the_server_folder(
    tmp_path: Path,
) -> None:
    data_dir, log_dir, port = tmp_path / "data", tmp_path / "logs", free_port()
    write_seed_config(data_dir, port)
    before = server_folder_files()
    logged_before = server_starts_logged_beside_the_source()

    with running_desktop_server(data_dir, log_dir, port):
        pass

    for kind, name in (
        (DatabaseKind.LOCAL, "local.db"),
        (DatabaseKind.OPERATIONS, "operations.db"),
    ):
        db = data_dir / name
        head = ScriptDirectory.from_config(
            _alembic_config(kind, f"sqlite:///{db}")
        ).get_current_head()
        assert _current_revision(f"sqlite:///{db}") == head
    assert (data_dir / "reference_api_cache.db").exists()
    assert (log_dir / "context_studio.log").stat().st_size > 0
    assert server_folder_files() == before
    assert server_starts_logged_beside_the_source() == logged_before


def test_an_existing_folder_is_backed_up_and_upgraded(tmp_path: Path) -> None:
    data_dir, log_dir, port = tmp_path / "data", tmp_path / "logs", free_port()
    write_seed_config(data_dir, port)
    kind, db = DatabaseKind.OPERATIONS, data_dir / "operations.db"
    config = _alembic_config(kind, f"sqlite:///{db}")
    head = ScriptDirectory.from_config(config).get_current_head()
    revision = ScriptDirectory.from_config(config).get_revision(str(head))
    assert revision is not None and isinstance(revision.down_revision, str)
    previous = revision.down_revision
    command.upgrade(config, previous)

    with running_desktop_server(data_dir, log_dir, port):
        pass

    assert _current_revision(f"sqlite:///{db}") == head
    backup = data_dir / f"operations.db.pre-{previous}.bak"
    assert _current_revision(f"sqlite:///{backup}") == previous
