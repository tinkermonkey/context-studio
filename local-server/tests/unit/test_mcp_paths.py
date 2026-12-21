"""
The real app serves the MCP endpoint at /mcp and at /mcp/ (#2248): the connectors gateway always
forwards to <origin>/mcp/ and follows no redirect, so no path may answer with one.

The app's lifespan is not started, so the endpoint answers 503 itself ("not running"). That is
enough to tell a request the endpoint received from a redirect, a 404 or a page of the UI.
"""

import pytest
from fastapi.testclient import TestClient

from app import app

MCP_NOT_RUNNING = {"detail": "The MCP server is not running on this host."}


@pytest.fixture
def client() -> TestClient:
    return TestClient(app, base_url="http://127.0.0.1:8000", follow_redirects=False)


@pytest.mark.parametrize("path", ["/mcp", "/mcp/", "/mcp/anything/else"])
@pytest.mark.parametrize("method", ["GET", "POST", "DELETE"])
def test_every_mcp_path_reaches_the_endpoint_not_a_redirect(
    client: TestClient, path: str, method: str
) -> None:
    response = client.request(method, path)

    assert response.status_code == 503
    assert response.json() == MCP_NOT_RUNNING
    assert "location" not in response.headers


def test_a_path_that_only_starts_with_mcp_is_not_the_endpoint(client: TestClient) -> None:
    assert client.get("/mcpx").status_code == 404
