"""The desktop payload bundles exactly the model files the embedding adapter reads."""

import re
from pathlib import Path

from adapters.embedding.onnx_embedding import MODEL_FILES

BUILD_PAYLOAD = Path(__file__).resolve().parents[3] / "app" / "build_payload.sh"


def test_build_payload_downloads_the_files_the_adapter_loads() -> None:
    script = BUILD_PAYLOAD.read_text()
    patterns = re.search(r"allow_patterns=\[(.*?)\]", script, re.DOTALL)

    assert patterns is not None
    assert re.findall(r'"([^"]+)"', patterns.group(1)) == MODEL_FILES
