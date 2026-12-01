"""Unit tests for the two settings the desktop app needs: the log folder and the model folder."""

import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import MagicMock

import pytest

from adapters.embedding.sentence_transformer import SentenceTransformerEmbedding
from config import EmbeddingConfig
from utils import logger as logger_module


@pytest.fixture
def fresh_log_handler(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make the shared log handler as if no logger had been created."""
    monkeypatch.setattr(logger_module, "_handler_init_attempted", False)
    monkeypatch.setattr(logger_module, "_file_handler", None)
    monkeypatch.setattr(logger_module, "_log_dir", None)


class TestLogDir:
    def test_the_log_file_goes_to_the_folder_that_was_set(
        self, fresh_log_handler: None, tmp_path: Path
    ) -> None:
        log_dir = tmp_path / "Logs" / "app"
        logger_module.set_log_dir(log_dir)

        logger_module.get_logger("log_dir_test").info("written to the folder")
        handler = logger_module._get_handler()
        handler.flush()

        assert "written to the folder" in (log_dir / "context_studio.log").read_text()

    def test_it_cannot_move_a_handler_that_already_exists(
        self, fresh_log_handler: None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        monkeypatch.setattr(logger_module, "_handler_init_attempted", True)
        with pytest.raises(RuntimeError, match="before the first logger"):
            logger_module.set_log_dir(tmp_path)


class TestModelPath:
    def test_the_setting_defaults_to_downloading_the_model(self) -> None:
        assert EmbeddingConfig().model_path is None

    def test_a_model_path_is_loaded_from_disk_instead_of_by_name(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        loaded = MagicMock()
        sentence_transformers = ModuleType("sentence_transformers")
        sentence_transformers.SentenceTransformer = loaded  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "sentence_transformers", sentence_transformers)

        service = SentenceTransformerEmbedding(model_path="/bundle/models/all-MiniLM-L12-v2")
        service.warm_up()
        loaded.assert_called_once_with("/bundle/models/all-MiniLM-L12-v2")
        assert service.model_name == "all-MiniLM-L12-v2"

    def test_with_no_model_path_the_model_is_loaded_by_name(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        loaded = MagicMock()
        sentence_transformers = ModuleType("sentence_transformers")
        sentence_transformers.SentenceTransformer = loaded  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "sentence_transformers", sentence_transformers)

        SentenceTransformerEmbedding().warm_up()
        loaded.assert_called_once_with("all-MiniLM-L12-v2")
