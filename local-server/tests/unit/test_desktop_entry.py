"""Unit tests for the desktop entry point's set-up: arguments, TLS, folders and config.json."""

import json
import os
import ssl
import stat
from pathlib import Path

import certifi
import pytest

import desktop_entry
from desktop_entry import DesktopPaths


def mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


@pytest.fixture
def paths(tmp_path: Path) -> DesktopPaths:
    return DesktopPaths(data_dir=tmp_path / "data", log_dir=tmp_path / "logs")


class TestParseArgs:
    def test_folders_become_absolute(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "model").mkdir()
        parsed = desktop_entry.parse_args(
            ["--data-dir", "data", "--log-dir", "logs", "--model-dir", "model"]
        )
        assert parsed.data_dir == Path("data").resolve()
        assert parsed.log_dir == Path("logs").resolve()
        assert parsed.model_dir == Path("model").resolve()
        assert parsed.config_path == Path("data").resolve() / "config.json"

    def test_a_model_dir_that_is_not_a_folder_is_refused(self, tmp_path: Path) -> None:
        with pytest.raises(SystemExit):
            desktop_entry.parse_args(
                ["--data-dir", "d", "--log-dir", "l", "--model-dir", str(tmp_path / "missing")]
            )

    def test_ui_dir_is_absolute_and_needs_an_index_html(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / "ui").mkdir()
        with pytest.raises(SystemExit):
            desktop_entry.parse_args(["--data-dir", "d", "--log-dir", "l", "--ui-dir", "ui"])
        (tmp_path / "ui" / "index.html").write_text("<html></html>")
        parsed = desktop_entry.parse_args(["--data-dir", "d", "--log-dir", "l", "--ui-dir", "ui"])
        assert parsed.ui_dir == Path("ui").resolve()

    def test_ui_dir_is_optional(self) -> None:
        parsed = desktop_entry.parse_args(["--data-dir", "d", "--log-dir", "l"])
        assert parsed.ui_dir is None

    def test_model_dir_is_optional(self) -> None:
        parsed = desktop_entry.parse_args(["--data-dir", "d", "--log-dir", "l"])
        assert parsed.model_dir is None

    def test_data_dir_and_log_dir_are_required(self) -> None:
        with pytest.raises(SystemExit):
            desktop_entry.parse_args(["--data-dir", "d"])


class TestConfigureTls:
    def test_points_ssl_cert_file_at_certifi(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("SSL_CERT_FILE", raising=False)
        desktop_entry.configure_tls()
        assert os.environ["SSL_CERT_FILE"] == certifi.where()
        # What urllib's default context loads
        assert ssl.get_default_verify_paths().cafile == certifi.where()

    def test_keeps_a_bundle_the_user_set(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("SSL_CERT_FILE", "/etc/ssl/corporate.pem")
        desktop_entry.configure_tls()
        assert os.environ["SSL_CERT_FILE"] == "/etc/ssl/corporate.pem"


class TestMakeFolders:
    def test_creates_both_folders_for_this_user_only(self, paths: DesktopPaths) -> None:
        desktop_entry.make_folders(paths)
        assert mode(paths.data_dir) == 0o700
        assert mode(paths.log_dir) == 0o700


class TestPrepareConfig:
    def test_first_run_writes_defaults_with_every_database_in_the_data_folder(
        self, paths: DesktopPaths
    ) -> None:
        desktop_entry.make_folders(paths)
        desktop_entry.prepare_config(paths)

        config = json.loads(paths.config_path.read_text())
        data = paths.data_dir
        assert config["database"] == {
            "local_db_path": str(data / "local.db"),
            "operations_db_path": str(data / "operations.db"),
        }
        assert config["reference"]["reference_db_path"] == str(data / "reference.db")
        assert config["reference"]["proxy"]["cache_db_path"] == str(data / "reference_api_cache.db")
        assert "embedding" not in config
        assert mode(paths.config_path) == 0o600

    def test_model_dir_becomes_the_embedding_model_path(self, paths: DesktopPaths) -> None:
        desktop_entry.make_folders(paths)
        bundled = DesktopPaths(paths.data_dir, paths.log_dir, model_dir=paths.data_dir / "model")
        desktop_entry.prepare_config(bundled)

        config = json.loads(paths.config_path.read_text())
        assert config["embedding"]["model_path"] == str(paths.data_dir / "model")

    def test_ui_dir_becomes_server_ui_dir(self, paths: DesktopPaths) -> None:
        desktop_entry.make_folders(paths)
        paths.config_path.write_text(
            json.dumps({"server": {"port": 8123, "ui_dir": "/old/bundle/ui"}})
        )
        bundled = DesktopPaths(paths.data_dir, paths.log_dir, ui_dir=Path("/new/bundle/ui"))
        desktop_entry.prepare_config(bundled)

        config = json.loads(paths.config_path.read_text())
        assert config["server"] == {"port": 8123, "ui_dir": "/new/bundle/ui"}

    def test_first_run_without_a_ui_dir_writes_no_server_section(
        self, paths: DesktopPaths
    ) -> None:
        desktop_entry.make_folders(paths)
        desktop_entry.prepare_config(paths)
        assert "server" not in json.loads(paths.config_path.read_text())

    def test_existing_config_is_kept_and_follows_the_bundle(self, paths: DesktopPaths) -> None:
        desktop_entry.make_folders(paths)
        paths.config_path.write_text(
            json.dumps(
                {
                    "database": {"local_db_path": "/elsewhere/local.db"},
                    "embedding": {"provider": "fake", "model_path": "/old/bundle/model"},
                    "llm": {"anthropic_api_key": "sk-test"},
                }
            )
        )
        os.chmod(paths.config_path, 0o640)
        bundled = DesktopPaths(paths.data_dir, paths.log_dir, model_dir=Path("/new/bundle/model"))
        desktop_entry.prepare_config(bundled)

        config = json.loads(paths.config_path.read_text())
        assert config["database"] == {"local_db_path": "/elsewhere/local.db"}
        assert config["llm"] == {"anthropic_api_key": "sk-test"}
        assert config["embedding"] == {"provider": "fake", "model_path": "/new/bundle/model"}
        assert mode(paths.config_path) == 0o600

    def test_a_config_that_is_not_json_is_left_for_the_server_to_report(
        self, paths: DesktopPaths
    ) -> None:
        desktop_entry.make_folders(paths)
        paths.config_path.write_text("{not json")
        desktop_entry.prepare_config(paths)
        assert paths.config_path.read_text() == "{not json"
