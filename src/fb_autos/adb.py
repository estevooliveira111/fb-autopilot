"""Comandos ADB usados para checar e controlar o celular."""

import subprocess
from dataclasses import dataclass

from fb_autos import platform

FACEBOOK_PKG = "com.facebook.katana"
MESSENGER_PKG = "com.facebook.orca"


class AdbError(RuntimeError):
    """Falha ao executar um comando ADB."""


@dataclass(frozen=True)
class Device:
    serial: str
    state: str  # "device", "unauthorized", "offline"...


def install_hint() -> str:
    try:
        return platform.adb_install_hint(platform.current())
    except platform.UnsupportedPlatform:
        return "o Android platform-tools do seu sistema"


def run(*args: str, timeout: float = 30) -> str:
    try:
        result = subprocess.run(
            ["adb", *args], capture_output=True, text=True, timeout=timeout, check=False
        )
    except FileNotFoundError as exc:
        raise AdbError(f"adb não encontrado. Instale com: {install_hint()}") from exc
    except subprocess.TimeoutExpired as exc:
        raise AdbError(f"adb {' '.join(args)} demorou mais que {timeout}s") from exc
    if result.returncode != 0:
        raise AdbError(f"adb {' '.join(args)} falhou: {result.stderr.strip()}")
    return result.stdout


def shell(command: str) -> str:
    return run("shell", command).strip()


def parse_devices(output: str) -> list[Device]:
    devices = []
    for line in output.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            devices.append(Device(serial=parts[0], state=parts[1]))
    return devices


def devices() -> list[Device]:
    return parse_devices(run("devices"))


def get_setting(namespace: str, key: str) -> str:
    return shell(f"settings get {namespace} {key}")


def parse_package_version(dumpsys_output: str) -> str | None:
    for line in dumpsys_output.splitlines():
        line = line.strip()
        if line.startswith("versionName="):
            return line.split("=", 1)[1]
    return None


def package_version(package: str) -> str | None:
    return parse_package_version(shell(f"dumpsys package {package}"))


def is_installed(package: str) -> bool:
    return f"package:{package}" in shell(f"pm list packages {package}").splitlines()


def parse_keyguard_showing(dumpsys_window: str) -> bool:
    for marker in ("mDreamingLockscreen=true", "isKeyguardShowing=true", "mShowingLockscreen=true"):
        if marker in dumpsys_window:
            return True
    return False


def keyguard_showing() -> bool:
    return parse_keyguard_showing(shell("dumpsys window"))
