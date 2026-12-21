"""
Serve the built UI from the server's own address.

The desktop app has one origin: the server answers the API, the MCP endpoint and
the UI. The UI is the front end's build folder (ux/dist). It answers only what no
route did: a request that would be a 404 is served from the build folder instead,
so every real route (/api, /mcp, /docs, /openapi.json, ...) keeps precedence.

For a GET or HEAD request the 404 becomes:
- under /api or /mcp: left as the 404 it is, never index.html;
- a file in the build folder: that file;
- under /assets (the build's hashed files) and not found: the 404;
- anything else: index.html, which the UI's router resolves (a client-side route
  such as /settings, loaded directly).

A build calls the API at the origin it was built for (VITE_API_BASE_URL). The
build records it in api-origin.json; ui_api_origin_problem says when that is not
the address the server is serving the build on, where every page would fail with
a Network Error (#2220).
"""

import json
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, Response

INDEX_FILE = "index.html"
# Paths the server owns: an unknown one is a 404, not a UI page
API_PREFIXES = ("/api", "/mcp")
ASSETS_PREFIX = "/assets/"
# Written into the build by the front end (ux/apiOriginMarker.ts): {"apiBaseUrl": "..."}
API_ORIGIN_MARKER = "api-origin.json"


def _under(path: str, prefix: str) -> bool:
    """Whether path is the prefix itself or inside it."""
    return path == prefix or path.startswith(prefix + "/")


def _file_in(ui_root: Path, path: str) -> Path | None:
    """The file in the build folder that path names, or None (a folder, missing, or outside it)."""
    candidate = (ui_root / path.lstrip("/")).resolve()
    if candidate.is_file() and candidate.is_relative_to(ui_root):
        return candidate
    return None


def ui_api_origin_problem(ui_dir: Path, served_port: int) -> str | None:
    """
    A message when the build in ui_dir calls an API other than the server it is served by.

    None when the build calls its own origin (an empty or relative base URL, or exactly
    the address the shell opens, http://127.0.0.1:<port>), and when it has no readable
    marker (a build from before the marker is left alone, not guessed at). Any other
    absolute URL is cross-origin to the page, even localhost on the same port: the
    request guard compares the Origin with the Host as strings and answers 403.
    """
    try:
        marker = json.loads((ui_dir / API_ORIGIN_MARKER).read_text())
        base_url = marker["apiBaseUrl"]
        if not isinstance(base_url, str):
            return None
        parts = urlsplit(base_url)
        port = parts.port
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if not parts.netloc:
        return None  # "" or a path such as "/api": the page's own origin
    if parts.scheme == "http" and parts.hostname == "127.0.0.1" and port == served_port:
        return None
    return (
        f"The UI in {ui_dir} was built to call the API at {base_url}, but this server serves it"
        f" at http://127.0.0.1:{served_port}, so every page will fail with a Network Error."
        " Rebuild the UI for this server with `npm run build:desktop` in ux/ (it calls the"
        " page's own origin), then start again."
    )


def add_ui_fallback(app: FastAPI, ui_dir: Path) -> None:
    """
    Serve the build in ui_dir for requests no route answers.

    Raises ValueError when ui_dir holds no index.html, so a wrong ui_dir fails at
    start-up and not as a blank page.
    """
    ui_root = ui_dir.resolve()
    index = ui_root / INDEX_FILE
    if not index.is_file():
        raise ValueError(f"server.ui_dir {ui_dir} has no {INDEX_FILE}: build the UI first")

    async def serve_ui_or_not_found(request: Request, exc: Exception) -> Response:
        path = request.url.path
        if request.method not in ("GET", "HEAD") or any(
            _under(path, prefix) for prefix in API_PREFIXES
        ):
            return await http_exception_handler(request, exc)  # type: ignore[arg-type]

        file = _file_in(ui_root, path)
        if file is not None:
            return FileResponse(file)
        if path.startswith(ASSETS_PREFIX):
            return await http_exception_handler(request, exc)  # type: ignore[arg-type]
        # index.html names the hashed files of one build: never cache it
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    app.add_exception_handler(404, serve_ui_or_not_found)
