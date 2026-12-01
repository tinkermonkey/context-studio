"""
Entry point for the desktop app: start the local server from the user's app-data folders.

The desktop shell runs it as

    python -I -B desktop_entry.py --data-dir D --log-dir L [--model-dir M]

Before the server starts it:
- sets SSL_CERT_FILE to certifi's CA bundle, so HTTPS calls verify under a bundled interpreter;
- keeps config.json, the databases and everything else the server writes in D (mode 0700;
  config.json is written with defaults on first run, mode 0600) and the log file in L;
- upgrades local.db and operations.db to the current schema, copying an existing one first;
- points the embedding model at M, a model folder in the app bundle, with the hub offline.

Then serve() binds 127.0.0.1 and ::1 itself (port 8765 unless config.json sets server.port,
another free port if that one is taken), prints `CS_READY {"port": N}` once the server is
listening, writes runtime.json in the data folder, and with --exit-on-stdin-eof stops when
stdin closes.

Imports of the server's own modules are inside functions: the environment (CONFIG_PATH,
SSL_CERT_FILE) and the log folder must be set before they load, and -I leaves this
file's folder off sys.path.
"""

import argparse
import errno
import json
import logging
import os
import socket
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Sequence

if TYPE_CHECKING:
    from fastapi import FastAPI

SERVER_DIR = Path(__file__).resolve().parent
DESKTOP_DEFAULT_PORT = 8765
RUNTIME_FILE_NAME = "runtime.json"
IPV4_LOOPBACK = "127.0.0.1"
IPV6_LOOPBACK = "::1"

logger = logging.getLogger("desktop_entry")


@dataclass(frozen=True)
class DesktopPaths:
    """What the desktop shell gives the server: its folders, and whether to follow its stdin."""

    data_dir: Path
    log_dir: Path
    model_dir: Optional[Path] = None
    exit_on_stdin_eof: bool = False

    @property
    def config_path(self) -> Path:
        return self.data_dir / "config.json"

    @property
    def runtime_path(self) -> Path:
        return self.data_dir / RUNTIME_FILE_NAME


def parse_args(argv: Optional[Sequence[str]] = None) -> DesktopPaths:
    """Read the folders from the command line; each is made absolute."""
    parser = argparse.ArgumentParser(
        description="Start the Context Studio server for the desktop app."
    )
    parser.add_argument("--data-dir", required=True, type=Path, help="config.json and databases")
    parser.add_argument("--log-dir", required=True, type=Path, help="the log file")
    parser.add_argument(
        "--model-dir",
        type=Path,
        help="folder with the sentence-transformer model; loaded from disk, never downloaded",
    )
    parser.add_argument(
        "--exit-on-stdin-eof",
        action="store_true",
        help="stop the server when stdin closes, so a crashed desktop shell leaves no orphan",
    )
    args = parser.parse_args(argv)
    if args.model_dir is not None and not args.model_dir.expanduser().is_dir():
        # A broken bundle: say so now, not as an embedding error later
        parser.error(f"--model-dir {args.model_dir} is not a folder")
    return DesktopPaths(
        data_dir=args.data_dir.expanduser().resolve(),
        log_dir=args.log_dir.expanduser().resolve(),
        model_dir=args.model_dir.expanduser().resolve() if args.model_dir else None,
        exit_on_stdin_eof=args.exit_on_stdin_eof,
    )


def configure_tls() -> None:
    """
    Verify HTTPS against certifi's CA bundle unless SSL_CERT_FILE already names one.

    The reference proxy calls its upstreams with urllib, which trusts the
    interpreter's default store. A bundled interpreter may have none (#1509).
    """
    import certifi

    os.environ.setdefault("SSL_CERT_FILE", certifi.where())


def make_folders(paths: DesktopPaths) -> None:
    """Create the data and log folders, readable by this user only."""
    for folder in (paths.data_dir, paths.log_dir):
        folder.mkdir(parents=True, exist_ok=True)
        os.chmod(folder, 0o700)


def write_config(config_path: Path, config: dict[str, Any]) -> None:
    """Write config.json readable by this user only: it can hold LLM keys and the MCP token."""
    descriptor = os.open(config_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as config_file:
        json.dump(config, config_file, indent=2)
        config_file.write("\n")
    os.chmod(config_path, 0o600)


def first_run_config(paths: DesktopPaths) -> dict[str, Any]:
    """The settings a new config.json starts with: every database in the data folder."""
    data = paths.data_dir
    return {
        "database": {
            "local_db_path": str(data / "local.db"),
            "operations_db_path": str(data / "operations.db"),
        },
        "reference": {
            "reference_db_path": str(data / "reference.db"),
            "proxy": {"cache_db_path": str(data / "reference_api_cache.db")},
        },
    }


def prepare_config(paths: DesktopPaths) -> None:
    """
    Make config.json ready to load.

    A first run writes the defaults above. Every run sets embedding.model_path to
    the model folder in the bundle, which moves when the app is updated.
    A config.json that is not a JSON object is left for the server to report.
    """
    config_path = paths.config_path
    if config_path.exists() and config_path.stat().st_size > 0:
        try:
            config = json.loads(config_path.read_text())
        except json.JSONDecodeError:
            return
        if not isinstance(config, dict):
            return
        original = json.loads(json.dumps(config))
    else:
        config = first_run_config(paths)
        original = None

    if paths.model_dir is not None:
        embedding = config.get("embedding")
        if not isinstance(embedding, dict):
            embedding = config["embedding"] = {}
        embedding["model_path"] = str(paths.model_dir)

    if config != original:
        write_config(config_path, config)
    else:
        os.chmod(config_path, 0o600)


def upgrade_databases() -> None:
    """Bring local.db and operations.db, wherever config.json puts them, to the current schema."""
    from adapters.persistence.sqlite.migrate import DatabaseKind, upgrade_to_head
    from config import get_settings

    database = get_settings().database
    upgrade_to_head(DatabaseKind.LOCAL, Path(database.local_db_path))
    upgrade_to_head(DatabaseKind.OPERATIONS, Path(database.operations_db_path))


def prepare(paths: DesktopPaths) -> None:
    """Everything the server needs before it starts, in the order it needs it."""
    configure_tls()
    if paths.model_dir is not None:
        # The model is in the bundle: never reach for huggingface.co
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
    make_folders(paths)
    # Relative paths in config.json (and anything else relative) land in the data folder
    os.chdir(paths.data_dir)
    os.environ["CONFIG_PATH"] = str(paths.config_path)
    prepare_config(paths)

    from utils.logger import set_log_dir

    set_log_dir(paths.log_dir)
    upgrade_databases()


def bind_loopback_socket(address: str, port: int) -> socket.socket:
    """
    Bind a TCP socket on one loopback address.

    A ::1 socket accepts IPv6 only (IPV6_V6ONLY), so it never shares a port with
    the 127.0.0.1 socket. SO_REUSEADDR lets a restart bind while the old
    connections are in TIME_WAIT, as uvicorn does for the sockets it binds.
    """
    family = socket.AF_INET6 if ":" in address else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        if family == socket.AF_INET6:
            sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        sock.bind((address, port))
        sock.set_inheritable(True)
    except OSError:
        sock.close()
        raise
    return sock


def bind_loopback(preferred_port: int) -> tuple[list[socket.socket], int]:
    """
    Bind 127.0.0.1 and ::1 on one port, and return the sockets and that port.

    The server binds the sockets itself, so the port it announces is the port it
    holds: no pick-then-bind race. If preferred_port is in use, the OS picks a
    free one. ::1 is best effort: when it cannot be bound (no IPv6 on this
    machine, or the port is taken there) this is logged and only IPv4 is served.
    Never a LAN or wildcard address.
    """
    try:
        ipv4 = bind_loopback_socket(IPV4_LOOPBACK, preferred_port)
    except OSError as error:
        if error.errno != errno.EADDRINUSE:
            raise
        logger.warning("Port %s is in use; taking a free port instead", preferred_port)
        ipv4 = bind_loopback_socket(IPV4_LOOPBACK, 0)
    port = int(ipv4.getsockname()[1])
    sockets = [ipv4]
    try:
        sockets.append(bind_loopback_socket(IPV6_LOOPBACK, port))
    except OSError as error:
        logger.warning(
            "Could not bind %s port %s (%s); serving IPv4 only", IPV6_LOOPBACK, port, error
        )
    return sockets, port


def write_runtime_file(path: Path, port: int) -> None:
    """
    Tell other local programs where the server is: its URL, MCP URL and pid.

    For MCP clients, when the preferred port was taken. The MCP token is not in it.
    Written whole and renamed into place, so a reader never sees half a file.
    """
    base_url = f"http://{IPV4_LOOPBACK}:{port}"
    content = {"url": base_url, "mcp_url": f"{base_url}/mcp", "port": port, "pid": os.getpid()}
    temporary = path.with_name(path.name + ".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w") as runtime_file:
        json.dump(content, runtime_file, indent=2)
        runtime_file.write("\n")
    os.replace(temporary, path)


def announce_when_listening(
    server: Any, port: int, runtime_path: Path, finished: threading.Event
) -> None:
    """
    Once the server is listening, write runtime.json and print the ready line.

    runtime.json comes first, so a client that reads the ready line finds it.
    Gives up quietly when the server stops without ever listening (a failed start-up).
    """
    while not server.started:
        if finished.wait(0.05):
            return
    write_runtime_file(runtime_path, port)
    print(f"CS_READY {json.dumps({'port': port})}", flush=True)


def stop_when_stdin_closes(server: Any) -> None:
    """Ask the server to shut down gracefully once stdin reaches end of file."""
    try:
        while sys.stdin.buffer.read(4096):
            pass
    except (OSError, ValueError):
        pass  # a closed or broken stdin is as good as end of file
    logger.info("stdin closed; shutting down")
    server.should_exit = True


def serve(
    app: "FastAPI", preferred_port: int, runtime_path: Path, exit_on_stdin_eof: bool = False
) -> None:
    """
    Run the server on 127.0.0.1 and ::1 until it is stopped.

    The port is preferred_port, or a free one when that is taken; the app learns it
    as app.state.bound_port. Once the server listens, it writes runtime.json and
    prints `CS_READY {"port": N}`. runtime.json is removed when the server stops.
    With exit_on_stdin_eof the server also stops when stdin closes.
    """
    import uvicorn

    sockets, port = bind_loopback(preferred_port)
    app.state.bound_port = port
    runtime_path.unlink(missing_ok=True)  # a crashed run's file must not outlive it
    server = uvicorn.Server(uvicorn.Config(app, lifespan="on"))
    finished = threading.Event()
    threading.Thread(
        target=announce_when_listening, args=(server, port, runtime_path, finished), daemon=True
    ).start()
    if exit_on_stdin_eof:
        threading.Thread(target=stop_when_stdin_closes, args=(server,), daemon=True).start()
    try:
        server.run(sockets=sockets)
    finally:
        finished.set()
        runtime_path.unlink(missing_ok=True)
        for sock in sockets:
            sock.close()


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Prepare the app-data folders, then serve."""
    paths = parse_args(argv)
    sys.path.insert(0, str(SERVER_DIR))  # -I leaves this file's folder off sys.path
    prepare(paths)

    from adapters.mcp.server import is_loopback_host
    from app import app
    from config import get_settings

    server = get_settings().server
    if not is_loopback_host(server.host):
        logger.warning(
            "server.host %r is ignored: the desktop server binds loopback only", server.host
        )
    # The desktop's own port unless config.json sets one (8000 is only dev's schema default)
    port = server.port if "port" in server.model_fields_set else DESKTOP_DEFAULT_PORT
    serve(app, port, paths.runtime_path, paths.exit_on_stdin_eof)
    return 0


if __name__ == "__main__":
    sys.exit(main())
