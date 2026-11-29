from unittest.mock import MagicMock

from fb_autos.alerts import Alerter
from fb_autos.config import AlertsConfig


def test_local_notification_per_os():
    for os_name, binary in (("macos", "osascript"), ("ubuntu", "notify-send")):
        run = MagicMock()
        Alerter(AlertsConfig(), os_name, run=run, urlopen=MagicMock()).send("T", "M")
        assert run.call_args.args[0][0] == binary


def test_telegram_sent_when_configured():
    urlopen = MagicMock()
    config = AlertsConfig(local_notifications=False, telegram_token="TOK", telegram_chat_id="42")
    Alerter(config, "ubuntu", run=MagicMock(), urlopen=urlopen).send(
        "fb-autos: celular desconectado", "cabo solto"
    )
    url = urlopen.call_args.args[0]
    data = urlopen.call_args.kwargs["data"].decode()
    assert url == "https://api.telegram.org/botTOK/sendMessage"
    assert "chat_id=42" in data
    assert "celular+desconectado" in data


def test_no_telegram_without_config():
    urlopen = MagicMock()
    Alerter(AlertsConfig(), "macos", run=MagicMock(), urlopen=urlopen).send("T", "M")
    urlopen.assert_not_called()


def test_failures_never_raise():
    run = MagicMock(side_effect=OSError("sem notify-send"))
    urlopen = MagicMock(side_effect=OSError("sem internet"))
    config = AlertsConfig(telegram_token="T", telegram_chat_id="1")
    Alerter(config, "ubuntu", run=run, urlopen=urlopen).send("T", "M")


def test_no_os_no_local_notification():
    run = MagicMock()
    Alerter(AlertsConfig(), None, run=run, urlopen=MagicMock()).send("T", "M")
    run.assert_not_called()
