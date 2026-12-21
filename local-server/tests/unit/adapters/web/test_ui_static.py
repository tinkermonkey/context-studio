"""
Serving the built UI: files, client-side routes falling back to index.html, and
API paths keeping their own 404.

Uses add_ui_fallback, the same wiring app.py installs, on a small app.
"""

import json
import os
import sys

sys.path.append(
    os.path.dirname(
        os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        )
    )
)

from pathlib import Path

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from adapters.web.ui_static import add_ui_fallback, ui_api_origin_problem

INDEX = "<html><body>Context Studio</body></html>"


@pytest.fixture
def ui_dir(tmp_path: Path) -> Path:
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text(INDEX)
    (folder / "assets" / "app-abc123.js").write_text("console.log('ui');")
    (folder / "favicon.svg").write_text("<svg/>")
    # A file next to the build, which must stay out of reach
    (tmp_path / "secret.txt").write_text("secret")
    return folder


@pytest.fixture
def client(ui_dir: Path) -> TestClient:
    app = FastAPI()

    @app.get("/api/things")
    def list_things() -> dict:
        return {"things": []}

    @app.get("/api/things/{thing_id}")
    def get_thing(thing_id: str) -> dict:
        raise HTTPException(status_code=404, detail=f"Thing {thing_id} not found")

    @app.post("/api/things")
    def create_thing() -> dict:
        return {"created": True}

    add_ui_fallback(app, ui_dir)
    return TestClient(app)


class TestServesTheBuild:
    def test_root_is_index_html(self, client: TestClient) -> None:
        response = client.get("/")
        assert response.status_code == 200
        assert response.text == INDEX
        assert response.headers["content-type"].startswith("text/html")
        assert response.headers["cache-control"] == "no-cache"

    def test_a_built_file_is_served_as_itself(self, client: TestClient) -> None:
        response = client.get("/assets/app-abc123.js")
        assert response.status_code == 200
        assert response.text == "console.log('ui');"
        assert "javascript" in response.headers["content-type"]
        assert client.get("/favicon.svg").text == "<svg/>"

    @pytest.mark.parametrize("path", ["/settings", "/ontology/entities/abc", "/review/"])
    def test_a_client_route_loads_index_html(self, client: TestClient, path: str) -> None:
        response = client.get(path)
        assert response.status_code == 200
        assert response.text == INDEX

    def test_head_works_for_a_client_route(self, client: TestClient) -> None:
        assert client.head("/settings").status_code == 200

    def test_a_missing_built_file_is_a_404_not_index_html(self, client: TestClient) -> None:
        response = client.get("/assets/missing-0000.js")
        assert response.status_code == 404
        assert INDEX not in response.text

    def test_paths_cannot_leave_the_build_folder(self, client: TestClient) -> None:
        for path in ("/%2e%2e/secret.txt", "/assets/..%2f..%2fsecret.txt", "/../secret.txt"):
            assert "secret" not in client.get(path).text


class TestApiPrecedence:
    def test_a_real_route_is_served_by_its_route(self, client: TestClient) -> None:
        assert client.get("/api/things").json() == {"things": []}
        assert client.post("/api/things").json() == {"created": True}

    @pytest.mark.parametrize(
        "path", ["/api", "/api/", "/api/unknown", "/api/things/extra/deeper", "/mcp/", "/mcp/x"]
    )
    def test_an_unknown_api_path_is_a_404_not_index_html(
        self, client: TestClient, path: str
    ) -> None:
        response = client.get(path)
        assert response.status_code == 404
        assert INDEX not in response.text
        assert response.json() == {"detail": "Not Found"}

    def test_a_route_that_raises_404_keeps_its_own_detail(self, client: TestClient) -> None:
        response = client.get("/api/things/42")
        assert response.status_code == 404
        assert response.json() == {"detail": "Thing 42 not found"}

    def test_the_docs_and_openapi_routes_win(self, client: TestClient) -> None:
        assert client.get("/openapi.json").json()["info"]["title"] == "FastAPI"
        assert "swagger" in client.get("/docs").text.lower()

    def test_other_methods_keep_their_answers(self, client: TestClient) -> None:
        assert client.post("/api/unknown").status_code == 404
        assert client.post("/settings").status_code == 404
        assert client.delete("/api/things").status_code == 405


class TestWrongFolder:
    def test_a_folder_without_index_html_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(ValueError, match="index.html"):
            add_ui_fallback(FastAPI(), tmp_path)


def write_marker(ui_dir: Path, api_base_url: object) -> None:
    (ui_dir / "api-origin.json").write_text(json.dumps({"apiBaseUrl": api_base_url}))


class TestApiOriginProblem:
    """A build made for another API origin fails every page with a Network Error (#2220)."""

    def test_names_both_origins_and_the_fix_for_a_build_made_for_another_port(
        self, ui_dir: Path
    ) -> None:
        # What `npm run build` bakes in from ux/.env
        write_marker(ui_dir, "http://localhost:8100")

        problem = ui_api_origin_problem(ui_dir, served_port=8765)

        assert problem is not None
        assert "http://localhost:8100" in problem
        assert "http://127.0.0.1:8765" in problem
        assert "npm run build:desktop" in problem

    @pytest.mark.parametrize("base_url", ["", "/", "/api"])
    def test_a_build_for_its_own_origin_is_fine(self, ui_dir: Path, base_url: str) -> None:
        # `npm run build:desktop` bakes in an empty base URL
        write_marker(ui_dir, base_url)

        assert ui_api_origin_problem(ui_dir, served_port=8765) is None

    @pytest.mark.parametrize(
        "base_url",
        ["http://127.0.0.1:8765", "http://localhost:8765", "http://[::1]:8765/"],
    )
    def test_the_servers_own_loopback_address_is_fine(self, ui_dir: Path, base_url: str) -> None:
        write_marker(ui_dir, base_url)

        assert ui_api_origin_problem(ui_dir, served_port=8765) is None

    @pytest.mark.parametrize(
        "base_url",
        [
            "http://localhost:8766",  # another port: the server fell back from a taken one
            "http://localhost",  # port 80
            "https://localhost:8765",  # the server speaks plain HTTP
            "http://192.168.1.5:8765",  # another machine
            "http://example.com:8765",
        ],
    )
    def test_any_other_origin_is_a_problem(self, ui_dir: Path, base_url: str) -> None:
        write_marker(ui_dir, base_url)

        assert ui_api_origin_problem(ui_dir, served_port=8765) is not None

    def test_a_build_without_a_marker_is_left_alone(self, ui_dir: Path) -> None:
        assert ui_api_origin_problem(ui_dir, served_port=8765) is None

    @pytest.mark.parametrize("content", ["", "not json", "[]", '{"apiBaseUrl": 5}', "{}"])
    def test_an_unreadable_marker_is_left_alone(self, ui_dir: Path, content: str) -> None:
        (ui_dir / "api-origin.json").write_text(content)

        assert ui_api_origin_problem(ui_dir, served_port=8765) is None

    def test_a_base_url_that_is_not_a_url_is_left_alone(self, ui_dir: Path) -> None:
        write_marker(ui_dir, "http://localhost:not-a-port")

        assert ui_api_origin_problem(ui_dir, served_port=8765) is None
