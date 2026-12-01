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
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, Response

INDEX_FILE = "index.html"
# Paths the server owns: an unknown one is a 404, not a UI page
API_PREFIXES = ("/api", "/mcp")
ASSETS_PREFIX = "/assets/"


def _under(path: str, prefix: str) -> bool:
    """Whether path is the prefix itself or inside it."""
    return path == prefix or path.startswith(prefix + "/")


def _file_in(ui_root: Path, path: str) -> Path | None:
    """The file in the build folder that path names, or None (a folder, missing, or outside it)."""
    candidate = (ui_root / path.lstrip("/")).resolve()
    if candidate.is_file() and candidate.is_relative_to(ui_root):
        return candidate
    return None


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
