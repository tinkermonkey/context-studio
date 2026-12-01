#!/usr/bin/env python3
"""
Check that a built payload (app/build_payload.sh) runs, the way the desktop shell runs it.

Usage: python3 app/check_payload.py [payload-dir]      (default: app/payload)

Starts desktop_entry.py from the payload against a scratch data folder, and checks that it
prints the ready line, writes runtime.json, serves the UI, answers health (the embedding
model and spaCy model included) and stops when its stdin closes. Standard library only,
so any python3 runs it. Exits non-zero with the reason on the first failure.
"""

import json
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

READY_PREFIX = "CS_READY "
START_TIMEOUT_SECONDS = 120
STOP_TIMEOUT_SECONDS = 30
EMBEDDING_TIMEOUT_SECONDS = 120


def fail(message: str) -> None:
    """Say what went wrong and stop."""
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def get(url: str) -> tuple[int, str]:
    """GET url, returning the status and body."""
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.status, response.read().decode()


def wait_for_ready_line(process: subprocess.Popen[str]) -> int:
    """Read the server's output until it prints CS_READY, returning its port."""
    result: list[int] = []
    output: list[str] = []

    def read() -> None:
        assert process.stdout is not None
        for line in process.stdout:
            output.append(line)
            if line.startswith(READY_PREFIX):
                result.append(json.loads(line[len(READY_PREFIX) :])["port"])
                return

    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    reader.join(START_TIMEOUT_SECONDS)
    if not result:
        process.kill()
        fail("no CS_READY line within start-up time; output:\n" + "".join(output))
    return result[0]


def wait_for_embedding_model(base: str) -> None:
    """The embedding model loads in the background, from the payload's model folder, offline."""
    deadline = time.monotonic() + EMBEDDING_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        status, body = get(f"{base}/api/v1/admin/health/embedding")
        if status == 200 and json.loads(body)["available"]:
            print(f"embedding model loaded: {body}")
            return
        time.sleep(1)
    fail(f"the embedding model did not load; last answer: {body}")


def main() -> None:
    app_dir = Path(__file__).resolve().parent
    payload = Path(sys.argv[1] if len(sys.argv) > 1 else app_dir / "payload").resolve()
    for part in (
        "python/bin/python3",
        "server/desktop_entry.py",
        "ui/index.html",
        "model/modules.json",
    ):
        if not (payload / part).exists():
            fail(f"{payload / part} is missing: run app/build_payload.sh")

    with tempfile.TemporaryDirectory() as scratch:
        data_dir = Path(scratch) / "data"
        command = [
            str(payload / "python/bin/python3"),
            "-I",
            "-B",
            str(payload / "server/desktop_entry.py"),
            "--data-dir",
            str(data_dir),
            "--log-dir",
            str(Path(scratch) / "logs"),
            "--ui-dir",
            str(payload / "ui"),
            "--model-dir",
            str(payload / "model"),
            "--exit-on-stdin-eof",
        ]
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            port = wait_for_ready_line(process)
            base = f"http://127.0.0.1:{port}"
            print(f"ready on port {port}")

            runtime = json.loads((data_dir / "runtime.json").read_text())
            if runtime["port"] != port:
                fail(f"runtime.json names port {runtime['port']}, ready line {port}")

            status, page = get(f"{base}/")
            if status != 200 or '<div id="root"' not in page:
                fail("the UI's index.html is not served at /")
            print("UI served")

            for path in ("/api/v1/admin/health", "/api/v1/admin/health/nlp"):
                status, body = get(base + path)
                if status != 200:
                    fail(f"{path} answered {status}: {body}")
                print(f"{path}: {body[:160]}")
            wait_for_embedding_model(base)
        finally:
            assert process.stdin is not None
            process.stdin.close()  # the shell's way of stopping the server
            try:
                process.wait(STOP_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                process.kill()
                fail("the server did not stop when stdin closed")
        if (data_dir / "runtime.json").exists():
            fail("runtime.json outlived the server")
    print("OK")


if __name__ == "__main__":
    main()
