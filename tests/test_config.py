import json
import pytest
from pathlib import Path

from config import AppConfig, load_config, save_config, DEFAULT_COLS, DEFAULT_ROWS, DEFAULT_FORMAT


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    """各テストでsettings.jsonをtmp_pathに隔離する"""
    monkeypatch.setattr("config.SETTINGS_FILE", str(tmp_path / "settings.json"))


class TestAppConfig:
    def test_defaults(self):
        cfg = AppConfig()
        assert cfg.cols == DEFAULT_COLS
        assert cfg.rows == DEFAULT_ROWS
        assert cfg.output_format == DEFAULT_FORMAT
        assert cfg.output_dir == ""

    def test_max_images(self):
        cfg = AppConfig(cols=3, rows=2)
        assert cfg.max_images == 6


class TestLoadConfig:
    def test_returns_defaults_when_no_file(self):
        cfg = load_config()
        assert cfg.cols == DEFAULT_COLS
        assert cfg.output_format == DEFAULT_FORMAT

    def test_loads_saved_values(self):
        import config as cfg_module
        data = {"cols": 3, "rows": 4, "output_format": "JPEG", "output_dir": "/tmp"}
        Path(cfg_module.SETTINGS_FILE).write_text(json.dumps(data))
        cfg = load_config()
        assert cfg.cols == 3
        assert cfg.rows == 4
        assert cfg.output_format == "JPEG"
        assert cfg.output_dir == "/tmp"

    def test_returns_defaults_on_broken_json(self, tmp_path):
        (tmp_path / "settings.json").write_text("broken{json")
        cfg = load_config()
        assert cfg.cols == DEFAULT_COLS


class TestSaveConfig:
    def test_creates_file(self):
        import config as cfg_module
        save_config(AppConfig())
        assert Path(cfg_module.SETTINGS_FILE).exists()

    def test_roundtrip(self):
        original = AppConfig(cols=4, rows=3, output_format="JPEG", output_dir="/out")
        save_config(original)
        loaded = load_config()
        assert loaded.cols == 4
        assert loaded.rows == 3
        assert loaded.output_format == "JPEG"
        assert loaded.output_dir == "/out"
