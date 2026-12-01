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

The server's host, port and readiness are what serve() does; #1719 changes it to bind
its own sockets, print the ready line and write runtime.json.

Imports of the server's own modules are inside functions: the environment (CONFIG_PATH,
SSL_CERT_FILE) and the log folder must be set before they load, and -I leaves this
file's folder off sys.path.
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional, Sequence

if TYPE_CHECKING:
    from fastapi import FastAPI

SERVER_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True)
class DesktopPaths:
    """The folders the desktop shell gives the server."""

    data_dir: Path
    log_dir: Path
    model_dir: Optional[Path] = None

    @property
    def config_path(self) -> Path:
        return self.data_dir / "config.json"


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
    args = parser.parse_args(argv)
    if args.model_dir is not None and not args.model_dir.expanduser().is_dir():
        # A broken bundle: say so now, not as an embedding error later
        parser.error(f"--model-dir {args.model_dir} is not a folder")
    return DesktopPaths(
        data_dir=args.data_dir.expanduser().resolve(),
        log_dir=args.log_dir.expanduser().resolve(),
        model_dir=args.model_dir.expanduser().resolve() if args.model_dir else None,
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


def serve(app: "FastAPI", host: str, port: int) -> None:
    """
    Run the server until it is stopped.

    This is the seam #1719 changes: it binds the server's own sockets (127.0.0.1
    and ::1, with a port fallback) and passes them to run(sockets=...), announces
    readiness once the server is listening, and stops the server when stdin closes.
    """
    import uvicorn

    uvicorn.Server(uvicorn.Config(app, host=host, port=port, lifespan="on")).run()


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Prepare the app-data folders, then serve."""
    paths = parse_args(argv)
    sys.path.insert(0, str(SERVER_DIR))  # -I leaves this file's folder off sys.path
    prepare(paths)

    from app import app
    from config import get_settings

    server = get_settings().server
    serve(app, server.host, server.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
