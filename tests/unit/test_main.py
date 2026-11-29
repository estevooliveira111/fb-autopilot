from unittest.mock import patch

from loguru import logger

from fb_autos import __main__ as entry
from fb_autos.logging_setup import LOG_FILE, setup_logging


def test_logging_writes_file(tmp_path):
    path = setup_logging(tmp_path / "logs")
    logger.info("olá log")
    logger.remove()
    assert path.name == LOG_FILE
    assert "olá log" in path.read_text(encoding="utf-8")


def test_main_invalid_config(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("FB_AUTOS_CONFIG", str(tmp_path / "nada.yaml"))
    assert entry.main() == 2
    assert "não encontrado" in capsys.readouterr().err


def _config(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("reply_message: oi\n", encoding="utf-8")
    return path


def test_main_runs_scheduler(tmp_path, monkeypatch):
    monkeypatch.setenv("FB_AUTOS_CONFIG", str(_config(tmp_path)))
    with patch.object(entry.Scheduler, "run", side_effect=KeyboardInterrupt) as run:
        assert entry.main() == 0
    run.assert_called_once()
    assert (tmp_path / "data" / "fb_autos.db").exists()
    logger.remove()


def test_main_unsupported_os(tmp_path, monkeypatch):
    monkeypatch.setenv("FB_AUTOS_CONFIG", str(_config(tmp_path)))
    with patch.object(
        entry.platform, "current", side_effect=entry.platform.UnsupportedPlatform("win")
    ):
        assert entry.main() == 2
    logger.remove()


def test_default_config_points_to_project_root():
    assert entry.DEFAULT_CONFIG.name == "config.yaml"
    assert entry.DEFAULT_CONFIG.exists()
