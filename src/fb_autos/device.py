"""Conexão com o celular real via uiautomator2.

Todo o resto do código fala com o celular só pela interface `Device`. Assim os testes
usam um celular falso com a mesma interface.
"""

from pathlib import Path
from typing import Any, Protocol

from fb_autos import adb


class DeviceError(RuntimeError):
    """Falha ao falar com o celular."""


class DeviceUnavailable(DeviceError):
    """Celular desconectado, sem autorização ou sem o agente uiautomator2."""


class Device(Protocol):
    def dump_xml(self) -> str: ...
    def click(self, x: int, y: int) -> None: ...
    def send_text(self, text: str) -> None: ...
    def swipe_up(self) -> None: ...
    def back(self) -> None: ...
    def open_url(self, url: str) -> None: ...
    def start_app(self, package: str) -> None: ...
    def screen_on(self) -> None: ...
    def is_locked(self) -> bool: ...
    def screenshot(self, path: Path) -> None: ...


class RealDevice:
    def __init__(self, u2_device: Any):
        self._d = u2_device

    def _call(self, what: str, fn, *args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # o uiautomator2 lança vários tipos diferentes
            raise DeviceError(f"Falha ao {what}: {exc}") from exc

    def _shell(self, command: list[str]) -> str:
        result = self._call(f"rodar {' '.join(command)}", self._d.shell, command)
        return getattr(result, "output", str(result))

    def dump_xml(self) -> str:
        return self._call("ler a tela", self._d.dump_hierarchy)

    def click(self, x: int, y: int) -> None:
        self._call(f"tocar em ({x}, {y})", self._d.click, x, y)

    def send_text(self, text: str) -> None:
        self._call("digitar", self._d.send_keys, text, clear=True)

    def swipe_up(self) -> None:
        self._call("rolar a tela", self._d.swipe_ext, "up", scale=0.6)

    def back(self) -> None:
        self._call("voltar", self._d.press, "back")

    def open_url(self, url: str) -> None:
        self._shell(
            ["am", "start", "-a", "android.intent.action.VIEW", "-d", url, adb.FACEBOOK_PKG]
        )

    def start_app(self, package: str) -> None:
        self._call(f"abrir {package}", self._d.app_start, package)

    def screen_on(self) -> None:
        self._call("ligar a tela", self._d.screen_on)
        self._shell(["svc", "power", "stayon", "usb"])

    def is_locked(self) -> bool:
        return adb.parse_keyguard_showing(self._shell(["dumpsys", "window"]))

    def screenshot(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._call("tirar screenshot", self._d.screenshot, str(path))


def connect(serial: str | None = None, u2_module: Any = None) -> RealDevice:
    """Conecta no celular plugado. Lança DeviceUnavailable se não conseguir."""
    try:
        if u2_module is None:
            import uiautomator2 as u2_module
        u2_device = u2_module.connect(serial)
        _ = u2_device.info  # força a conexão de verdade
    except Exception as exc:
        raise DeviceUnavailable(f"Celular indisponível: {exc}") from exc
    return RealDevice(u2_device)
