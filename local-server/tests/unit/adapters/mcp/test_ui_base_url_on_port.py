"""ui_base_url follows the port the server was given when server.port was taken."""

import pytest

from adapters.mcp.server import ui_base_url_on_port


@pytest.mark.parametrize(
    "ui_base_url, expected",
    [
        ("http://127.0.0.1:8765", "http://127.0.0.1:9000"),
        ("http://localhost:8765/app", "http://localhost:9000/app"),
        ("http://[::1]:8765", "http://[::1]:9000"),
        ("http://localhost:3100", "http://localhost:3100"),  # a dev UI on its own port
        ("https://example.com:8765", "https://example.com:8765"),  # not this server
        ("http://localhost", "http://localhost"),
        (None, None),
    ],
)
def test_only_a_url_naming_this_server_follows_the_bound_port(
    ui_base_url: str | None, expected: str | None
) -> None:
    assert ui_base_url_on_port(ui_base_url, 8765, 9000) == expected


def test_nothing_changes_when_the_configured_port_was_bound() -> None:
    assert ui_base_url_on_port("http://localhost:8765", 8765, 8765) == "http://localhost:8765"
