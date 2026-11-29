"""Avisos: notificação no PC (macOS ou Ubuntu) e, se configurado, no Telegram."""

import subprocess
import urllib.parse
import urllib.request
from collections.abc import Callable

from loguru import logger

from fb_autos import platform
from fb_autos.config import AlertsConfig

TELEGRAM_URL = "https://api.telegram.org/bot{token}/sendMessage"


class Alerter:
    def __init__(
        self,
        config: AlertsConfig,
        os_name: str | None,
        run: Callable = subprocess.run,
        urlopen: Callable = urllib.request.urlopen,
    ):
        self.config = config
        self.os_name = os_name
        self._run = run
        self._urlopen = urlopen

    def send(self, title: str, message: str) -> None:
        """Nunca lança erro: um aviso que falha não pode derrubar o robô."""
        logger.warning("ALERTA: {}: {}", title, message)
        if self.config.local_notifications and self.os_name:
            try:
                command = platform.notify_command(self.os_name, title, message)
                self._run(command, check=False, timeout=10, capture_output=True)
            except Exception as exc:
                logger.warning("Falha na notificação local: {}", exc)
        if self.config.telegram_token and self.config.telegram_chat_id:
            try:
                data = urllib.parse.urlencode(
                    {"chat_id": self.config.telegram_chat_id, "text": f"{title}\n{message}"}
                ).encode()
                url = TELEGRAM_URL.format(token=self.config.telegram_token)
                self._urlopen(url, data=data, timeout=10)
            except Exception as exc:
                logger.warning("Falha ao enviar alerta no Telegram: {}", exc)
