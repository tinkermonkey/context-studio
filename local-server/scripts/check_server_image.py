#!/usr/bin/env python3
"""
Check that a built server image (the repository's Dockerfile) runs the way a shared host runs it.

Usage: python3 local-server/scripts/check_server_image.py IMAGE [VERSION]

Starts IMAGE with host networking and two new, empty named volumes for /data and /logs (the run
command of README.md, with named volumes in place of the host folders), then checks, from inside the container (the server listens on its
loopback, which a Mac's Docker VM does not share with the Mac):
- the ready line, and that the process is not root;
- local.db and operations.db were migrated, and config.json holds an MCP token;
- the UI is served, health answers, the API reports VERSION (when one is given: the release workflow
  passes the tag's version, so a tag that does not match the code publishes nothing) and the
  embedding model loads offline;
- MCP `tools/list` answers with the token at /mcp and /mcp/, and refuses a missing token;
- a request with a foreign Host header is refused (what a proxy that forwards the public name hits);
- /data and /logs are the image's only volumes;
- a restart keeps the workspace and the token, and the container stops cleanly.

Standard library only, and docker on the PATH. Exits non-zero with the reason on the first failure.
The container and volumes are removed at the end, pass or fail.
"""

import json
import os
import subprocess
import sys
import time
from typing import Any, Optional

PORT = 8765
READY_TIMEOUT_SECONDS = 180
EMBEDDING_TIMEOUT_SECONDS = 180
STOP_TIMEOUT_SECONDS = 30
MCP_HEADERS = {
    "accept": "application/json, text/event-stream",
    "content-type": "application/json",
}

# Runs inside the container: python -I - '<json request>' reads {"method", "path", "headers",
# "body"} and prints {"status", "headers", "body"}. An error status is an answer, not a failure.
PROBE = """
import json, sys, urllib.error, urllib.request

spec = json.loads(sys.argv[1])
data = spec["body"].encode() if spec.get("body") is not None else None
request = urllib.request.Request(
    "http://127.0.0.1:%d" + spec["path"], data=data, method=spec["method"], headers=spec["headers"]
)
try:
    response = urllib.request.urlopen(request, timeout=60)
except urllib.error.HTTPError as error:
    response = error
print(json.dumps({
    "status": response.status if hasattr(response, "status") else response.code,
    "headers": dict(response.headers.items()),
    "body": response.read().decode(errors="replace"),
}))
""" % PORT


def fail(message: str) -> None:
    """Say what went wrong and stop."""
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def docker(*args: str, check: bool = True, with_stderr: bool = False) -> str:
    """Run a docker command and return its stdout (with its stderr too when with_stderr)."""
    result = subprocess.run(["docker", *args], capture_output=True, text=True, check=False)
    if check and result.returncode != 0:
        fail(f"docker {' '.join(args[:3])} exited {result.returncode}: {result.stderr.strip()}")
    return result.stdout + result.stderr if with_stderr else result.stdout


class Container:
    """The image's container: starts it, asks it questions, stops it."""

    def __init__(self, image: str) -> None:
        self.image = image
        self.name = f"cs-image-check-{os.getpid()}"
        self.data_volume = f"{self.name}-data"
        self.log_volume = f"{self.name}-logs"

    def start(self) -> None:
        docker("volume", "create", self.data_volume)
        docker("volume", "create", self.log_volume)
        docker(
            "run", "-d", "--name", self.name, "--network", "host",
            "-v", f"{self.data_volume}:/data", "-v", f"{self.log_volume}:/logs",
            self.image,
        )  # fmt: skip

    def logs(self) -> str:
        return docker("logs", self.name, check=False, with_stderr=True)

    def wait_for_ready_line(self, since: int = 0) -> None:
        """Wait for a CS_READY line after the first `since` ones (a restart prints another)."""
        deadline = time.monotonic() + READY_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            logs = self.logs()
            if logs.count("CS_READY ") > since:
                return
            running = docker("inspect", "-f", "{{.State.Running}}", self.name).strip()
            if running != "true":
                fail("the container stopped before it was ready; its output:\n" + logs)
            time.sleep(1)
        fail("no CS_READY line within start-up time; its output:\n" + self.logs())

    def request(
        self, path: str, method: str = "GET", headers: Optional[dict[str, str]] = None,
        body: Optional[str] = None,
    ) -> dict[str, Any]:  # fmt: skip
        """Send a request to the server from inside the container; Host is 127.0.0.1:8765."""
        spec = {"method": method, "path": path, "headers": headers or {}, "body": body}
        output = docker("exec", self.name, "python", "-I", "-c", PROBE, json.dumps(spec))
        return json.loads(output)

    def read_config(self) -> dict:
        return json.loads(docker("exec", self.name, "cat", "/data/config.json"))

    def remove(self) -> None:
        docker("rm", "-f", self.name, check=False)
        docker("volume", "rm", "-f", self.data_volume, self.log_volume, check=False)


def mcp_tools(container: Container, path: str, token: str) -> list[str]:
    """The tool names tools/list answers at path with the token."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    headers = {**MCP_HEADERS, "authorization": f"Bearer {token}"}
    answer = container.request(path, "POST", headers, body)
    if answer["status"] != 200:
        fail(f"POST {path} with the token answered {answer['status']}: {answer['body'][:200]}")
    payload = json.loads(answer["body"])
    if "error" in payload or not payload["result"]["tools"]:
        fail(f"tools/list at {path} did not list tools: {answer['body'][:200]}")
    return [tool["name"] for tool in payload["result"]["tools"]]


def wait_for_embedding_model(container: Container) -> None:
    """The model loads in the background from the image's model folder, offline."""
    deadline = time.monotonic() + EMBEDDING_TIMEOUT_SECONDS
    answer: dict[str, Any] = {"status": 0, "body": ""}
    while time.monotonic() < deadline:
        answer = container.request("/api/v1/admin/health/embedding")
        if answer["status"] == 200 and json.loads(answer["body"])["available"]:
            print(f"embedding model loaded: {answer['body']}")
            return
        time.sleep(1)
    fail(f"the embedding model did not load; last answer: {answer['body']}")


def check_api_version(container: Container, expected: str) -> None:
    """/openapi.json reports the version the image is expected to carry."""
    answer = container.request("/openapi.json")
    if answer["status"] != 200:
        fail(f"/openapi.json answered {answer['status']}: {answer['body'][:200]}")
    reported = json.loads(answer["body"])["info"]["version"]
    if reported != expected:
        fail(f"the API reports version {reported}, not {expected}")
    print(f"API version {reported}")


def check_running_container(container: Container, version: Optional[str]) -> str:
    """The checks of a started server; returns the MCP token."""
    user = docker("exec", container.name, "stat", "-c", "%u", "/proc/1").strip()
    if user == "0":
        fail("the server runs as root")
    print(f"runs as uid {user}")

    migrated = docker(
        "exec", container.name, "python", "-I", "-c",
        "import sqlite3\n"
        "for name in ('local', 'operations'):\n"
        "    rows = sqlite3.connect(f'/data/{name}.db').execute('select version_num from alembic_version').fetchall()\n"
        "    print(name, rows[0][0])\n",
    )  # fmt: skip
    if migrated.count("\n") != 2:
        fail(f"local.db and operations.db are not both migrated:\n{migrated}")
    print("databases migrated to " + ", ".join(line for line in migrated.strip().splitlines()))

    token = container.read_config().get("mcp", {}).get("auth_token", "")
    if not token:
        fail("config.json in /data holds no mcp.auth_token")

    page = container.request("/")
    if page["status"] != 200 or '<div id="root"' not in page["body"]:
        fail("the UI's index.html is not served at /")
    route = container.request("/taxonomies")
    if route["status"] != 200 or '<div id="root"' not in route["body"]:
        fail("a client-side route does not get the UI's index.html")
    print("UI served")

    for path in ("/api/v1/admin/health", "/api/v1/admin/health/nlp"):
        answer = container.request(path)
        if answer["status"] != 200:
            fail(f"{path} answered {answer['status']}: {answer['body']}")
        print(f"{path}: {answer['body'][:160]}")
    if version:
        check_api_version(container, version)
    wait_for_embedding_model(container)

    for path in ("/mcp", "/mcp/"):
        names = mcp_tools(container, path, token)
        print(f"tools/list at {path}: {len(names)} tools ({names[0]}, ...)")
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    if container.request("/mcp", "POST", MCP_HEADERS, body)["status"] != 401:
        fail("tools/list without a token was not refused with 401")
    print("a request without the token is refused")

    foreign = container.request("/api/v1/admin/health", headers={"Host": "context.example.com"})
    if foreign["status"] != 403:
        fail(f"a foreign Host header answered {foreign['status']}, not 403")
    print("a foreign Host header is refused")
    return token


def check_volumes(container: Container) -> None:
    """/data and /logs, and nothing else, are volumes."""
    mounts = json.loads(docker("inspect", "-f", "{{json .Mounts}}", container.name))
    destinations = sorted(mount["Destination"] for mount in mounts)
    declared = json.loads(
        docker("image", "inspect", "-f", "{{json .Config.Volumes}}", container.image)
    )
    if destinations != ["/data", "/logs"] or sorted(declared) != ["/data", "/logs"]:
        fail(f"volumes are not just /data and /logs: mounted {destinations}, declared {declared}")
    print("volumes: /data, /logs")


def check_restart_and_stop(container: Container, token: str) -> None:
    """A restart finds the workspace as it was; a stop is graceful."""
    started = time.monotonic()
    docker("restart", "--time", str(STOP_TIMEOUT_SECONDS), container.name)
    if time.monotonic() - started > STOP_TIMEOUT_SECONDS:
        fail("the container did not stop on SIGTERM and was killed")
    container.wait_for_ready_line(since=1)
    if container.read_config()["mcp"]["auth_token"] != token:
        fail("the MCP token changed across a restart")
    mcp_tools(container, "/mcp", token)
    print("restarted: same token, tools/list answers")

    started = time.monotonic()
    docker("stop", "--time", str(STOP_TIMEOUT_SECONDS), container.name)
    code = docker("inspect", "-f", "{{.State.ExitCode}}", container.name).strip()
    if code != "0" or time.monotonic() - started > STOP_TIMEOUT_SECONDS - 1:
        fail(f"the container did not stop cleanly (exit code {code})")
    print("stopped cleanly")


def main() -> None:
    if len(sys.argv) not in (2, 3):
        fail("usage: check_server_image.py IMAGE [VERSION]")
    version = sys.argv[2] if len(sys.argv) == 3 else None
    container = Container(sys.argv[1])
    try:
        container.start()
        container.wait_for_ready_line()
        print("ready")
        token = check_running_container(container, version)
        check_volumes(container)
        check_restart_and_stop(container, token)
    finally:
        container.remove()
    print("OK")


if __name__ == "__main__":
    main()
