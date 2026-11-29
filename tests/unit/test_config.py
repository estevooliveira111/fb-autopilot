from datetime import time
from pathlib import Path

import pytest

from fb_autos.config import Config, ConfigError, load_config
from tests.conftest import MESSAGE

ROOT = Path(__file__).parents[2]


def write(tmp_path, text):
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_project_config_loads():
    config = load_config(ROOT / "config.yaml")
    assert config.friends.max_per_hour == 30
    assert config.active_hours == (time(7, 0), time(23, 0))
    assert config.db_path == ROOT / "data" / "fb_autos.db"


def test_message_is_exactly_the_requested_text():
    config = load_config(ROOT / "config.yaml")
    assert config.reply_message == MESSAGE
    assert "@danieleamaral_bjj" in config.reply_message
    assert "https://www.instagram.com/danieleamaral_bjj" in config.reply_message


def test_message_matches_todo_file_when_present():
    todo = ROOT / ".todo.md"
    if not todo.exists():
        pytest.skip(".todo.md não existe nesta máquina (fica fora do Git)")
    assert MESSAGE in " ".join(todo.read_text(encoding="utf-8").replace(">", " ").split())


def test_defaults():
    config = Config(reply_message="oi")
    assert config.cycle_minutes == (5, 10)
    assert config.messenger.include_message_requests is True
    assert config.dry_run is False


@pytest.mark.parametrize(
    "body,error",
    [
        ("reply_message: '   '", "reply_message"),
        ("reply_message: oi\nfriends:\n  max_per_hour: -1", "friends.max_per_hour"),
        ("reply_message: oi\nfriends:\n  delay_seconds: [30, 10]", "intervalo inválido"),
        ("reply_message: oi\ncycle_minutes: [0, 0]", "cycle_minutes"),
        ("reply_message: oi\nactive_hours: ['23:00', '07:00']", "active_hours"),
        ("reply_message: oi\ncampo_que_nao_existe: 1", "campo_que_nao_existe"),
        ("friends: {}", "reply_message"),
    ],
)
def test_invalid_configs(tmp_path, body, error):
    with pytest.raises(ConfigError, match=error):
        load_config(write(tmp_path, body))


def test_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="não encontrado"):
        load_config(tmp_path / "nada.yaml")


def test_invalid_yaml(tmp_path):
    with pytest.raises(ConfigError, match="YAML"):
        load_config(write(tmp_path, "reply_message: [abre"))


def test_relative_paths_resolved_from_config_dir(tmp_path):
    config = load_config(write(tmp_path, "reply_message: oi\ndb_path: x/db.sqlite"))
    assert config.db_path == tmp_path / "x" / "db.sqlite"
    assert config.log_dir == tmp_path / "logs"


def test_telegram_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv("TELEGRAM_TOKEN", "abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123")
    config = load_config(write(tmp_path, "reply_message: oi"))
    assert config.alerts.telegram_token == "abc"
    assert config.alerts.telegram_chat_id == "123"
