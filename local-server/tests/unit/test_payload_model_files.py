"""The desktop payload and the server image bundle exactly the model files the embedding adapter reads."""

import re
from pathlib import Path

import pytest

from adapters.embedding.onnx_embedding import MODEL_FILES

REPO = Path(__file__).resolve().parents[3]
BUILD_PAYLOAD = REPO / "app" / "build_payload.sh"
DOCKERFILE = REPO / "Dockerfile"


@pytest.mark.parametrize("script_path", [BUILD_PAYLOAD, DOCKERFILE], ids=["payload", "image"])
def test_build_downloads_the_files_the_adapter_loads(script_path: Path) -> None:
    script = script_path.read_text()
    patterns = re.search(r"allow_patterns=\[(.*?)\]", script, re.DOTALL)

    assert patterns is not None
    assert re.findall(r'"([^"]+)"', patterns.group(1)) == MODEL_FILES


def test_image_command_holds_the_fixed_port_and_does_not_follow_stdin() -> None:
    """A detached container's stdin is closed, so --exit-on-stdin-eof would stop it at once."""
    dockerfile = DOCKERFILE.read_text()
    command = re.search(r"^CMD (\[.*\])$", dockerfile, re.MULTILINE)

    assert command is not None
    assert '"--port", "8765"' in command.group(1)
    assert "--exit-on-stdin-eof" not in command.group(1)
    assert re.search(r"^USER contextstudio$", dockerfile, re.MULTILINE)
    assert re.search(r'^VOLUME \["/data", "/logs"\]$', dockerfile, re.MULTILINE)
