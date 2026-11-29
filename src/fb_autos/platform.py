"""Tudo o que muda entre macOS e Ubuntu fica aqui.

O resto do código nunca pergunta qual é o sistema: sempre usa este módulo.
"""

import json
import sys
from pathlib import Path

MACOS = "macos"
UBUNTU = "ubuntu"
SUPPORTED = (MACOS, UBUNTU)


class UnsupportedPlatform(RuntimeError):
    """Sistema operacional não suportado."""


def _parse_os_release(text: str) -> dict[str, str]:
    info = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            info[key.strip()] = value.strip().strip('"')
    return info


def current(sys_platform: str | None = None, os_release: Path = Path("/etc/os-release")) -> str:
    """Devolve "macos" ou "ubuntu". Qualquer outro sistema gera UnsupportedPlatform."""
    plat = sys_platform or sys.platform
    if plat == "darwin":
        return MACOS
    if plat.startswith("linux"):
        info = _parse_os_release(os_release.read_text()) if os_release.exists() else {}
        ids = {info.get("ID", "")} | set(info.get("ID_LIKE", "").split())
        if UBUNTU in ids:
            return UBUNTU
        name = info.get("PRETTY_NAME", "Linux desconhecido")
        raise UnsupportedPlatform(f"Distribuição Linux não suportada: {name} (use Ubuntu)")
    raise UnsupportedPlatform(f"Sistema não suportado: {plat} (use macOS ou Ubuntu)")


def _require(os_name: str) -> str:
    if os_name not in SUPPORTED:
        raise UnsupportedPlatform(f"Sistema não suportado: {os_name}")
    return os_name


def adb_install_hint(os_name: str) -> str:
    if _require(os_name) == MACOS:
        return "brew install --cask android-platform-tools"
    return "sudo apt install -y adb"


def service_manager(os_name: str) -> str:
    return "launchd" if _require(os_name) == MACOS else "systemd"


def notify_command(os_name: str, title: str, message: str) -> list[str]:
    if _require(os_name) == MACOS:
        script = f"display notification {json.dumps(message)} with title {json.dumps(title)}"
        return ["osascript", "-e", script]
    return ["notify-send", title, message]


def sleep_prevention_command(os_name: str) -> list[str]:
    """Prefixo que impede o PC de dormir enquanto o comando seguinte roda."""
    if _require(os_name) == MACOS:
        return ["caffeinate", "-s"]
    return ["systemd-inhibit", "--what=sleep:idle", "--why=fb-autos rodando"]
