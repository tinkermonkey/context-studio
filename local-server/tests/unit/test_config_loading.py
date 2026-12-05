"""Unit tests for loading config.json: one invalid value never discards the rest of the file."""

import json
import logging
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from config import REMOVED_LLM_KEYS, ConfigurationManager


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """No .env file, so only the file's content counts."""
    monkeypatch.setattr("config.load_dotenv", lambda *args, **kwargs: None)


def load(tmp_path, content) -> ConfigurationManager:
    """Write content as config.json and load it."""
    config_file = tmp_path / "config.json"
    config_file.write_text(json.dumps(content))
    return ConfigurationManager(config_file=str(config_file))


class TestLLMKeys:
    """The Anthropic key comes from config.json only; null, "" and missing all mean "not set"."""

    @pytest.mark.parametrize("llm_section", ["null", "empty", "missing"])
    def test_unset_key_loads_as_empty(self, tmp_path, llm_section):
        llm = {"null": {"anthropic_api_key": None}, "empty": {"anthropic_api_key": ""}}.get(
            llm_section, {}
        )

        settings = load(tmp_path, {"llm": llm}).get_settings()

        assert settings.llm.anthropic_api_key == ""

    def test_the_environment_never_supplies_the_key(self, tmp_path, monkeypatch):
        """Configuration is config.json only (#2037)."""
        monkeypatch.setenv("ANTHROPIC_API_KEY", "from-env")

        settings = load(tmp_path, {"llm": {}}).get_settings()

        assert settings.llm.anthropic_api_key == ""

    def test_a_key_in_the_file_is_kept(self, tmp_path):
        settings = load(tmp_path, {"llm": {"anthropic_api_key": "from-file"}}).get_settings()

        assert settings.llm.anthropic_api_key == "from-file"

    def test_null_key_warns_naming_the_field_and_keeps_the_rest_of_the_file(self, tmp_path, caplog):
        content = {"server": {"port": 9123}, "llm": {"anthropic_api_key": None}}

        with caplog.at_level(logging.WARNING, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert any(
            record.levelno == logging.WARNING and "llm.anthropic_api_key" in record.getMessage()
            for record in caplog.records
        )
        assert settings.server.port == 9123

    def test_the_warning_is_logged_once_even_when_other_values_are_invalid(self, tmp_path, caplog):
        content = {
            "llm": {"anthropic_api_key": None},
            "server": {"port": 80},
            "chat": {"max_tool_rounds": 0},
        }

        with caplog.at_level(logging.WARNING, logger="config"):
            load(tmp_path, content)

        warnings = [r for r in caplog.records if "llm.anthropic_api_key" in r.getMessage()]
        assert len(warnings) == 1

    def test_a_key_that_is_not_a_string_is_not_set(self, tmp_path, caplog):
        with caplog.at_level(logging.WARNING, logger="config"):
            settings = load(tmp_path, {"llm": {"anthropic_api_key": 12345}}).get_settings()

        assert settings.llm.anthropic_api_key == ""
        assert "llm.anthropic_api_key" in caplog.text

    @pytest.mark.parametrize("field", REMOVED_LLM_KEYS)
    def test_a_removed_providers_key_is_ignored_with_one_warning(self, tmp_path, caplog, field):
        content = {
            "llm": {field: "sk-old", "anthropic_api_key": "from-file"},
            "server": {"port": 80},
        }

        with caplog.at_level(logging.WARNING, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert not hasattr(settings.llm, field)
        assert settings.llm.anthropic_api_key == "from-file"
        warnings = [r for r in caplog.records if f"llm.{field}" in r.getMessage()]
        assert len(warnings) == 1
        assert "sk-old" not in caplog.text


class TestInvalidValues:
    """An invalid value is named in the log and takes its default; the rest loads."""

    def test_an_out_of_range_value_takes_its_default_and_other_fields_stay(self, tmp_path, caplog):
        content = {
            "server": {"port": 9123},
            "chat": {"max_tool_rounds": 999, "model": "claude-opus-5-5"},
            "database": {"local_db_path": "/data/mine.db"},
        }

        with caplog.at_level(logging.ERROR, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert settings.chat.max_tool_rounds == 8
        assert settings.chat.model == "claude-opus-5-5"
        assert settings.server.port == 9123
        assert settings.database.local_db_path == "/data/mine.db"
        assert "chat.max_tool_rounds" in caplog.text

    def test_a_value_inside_a_list_sets_the_whole_list_aside(self, tmp_path, caplog):
        content = {"sources": {"allowed_roots": ["/ok", "relative/path"], "max_bytes": 1000}}

        with caplog.at_level(logging.ERROR, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert settings.sources.allowed_roots == []
        assert settings.sources.max_bytes == 1000
        assert "sources.allowed_roots" in caplog.text

    def test_a_section_that_fails_as_a_whole_is_set_aside(self, tmp_path, caplog):
        content = {"sync": {"adapter": "s3"}, "server": {"port": 9123}}

        with caplog.at_level(logging.ERROR, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert settings.sync is None
        assert settings.server.port == 9123
        assert "sync" in caplog.text

    def test_a_missing_required_key_sets_the_object_that_lacks_it_aside(self, tmp_path, caplog):
        content = {
            "decision_models": {
                "models": {
                    "broken": {"model": "m"},
                    "fine": {"adapter": "llm", "model": "m"},
                }
            }
        }

        with caplog.at_level(logging.ERROR, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert list(settings.decision_models.models) == ["fine"]
        assert "decision_models.models.broken.adapter is missing" in caplog.text

    def test_several_invalid_values_are_all_named(self, tmp_path, caplog):
        content = {"server": {"port": 80}, "chat": {"max_tool_rounds": 0}, "llm": {}}

        with caplog.at_level(logging.ERROR, logger="config"):
            settings = load(tmp_path, content).get_settings()

        assert settings.server.port == 8000
        assert settings.chat.max_tool_rounds == 8
        assert "server.port" in caplog.text
        assert "chat.max_tool_rounds" in caplog.text

    def test_the_log_does_not_echo_a_credential_given_as_an_invalid_value(self, tmp_path, caplog):
        content = {"server": {"port": "sk-secret-credential-value"}}

        with caplog.at_level(logging.ERROR, logger="config"):
            load(tmp_path, content)

        assert "server.port" in caplog.text
        assert "sk-secret-credential-value" not in caplog.text

    def test_a_file_that_is_not_json_still_loads_the_defaults(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text("{not json")

        settings = ConfigurationManager(config_file=str(config_file)).get_settings()

        assert settings.server.port == 8000
