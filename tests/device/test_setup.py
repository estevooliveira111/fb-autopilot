"""Testes 📱 da Fase 0: validam a configuração do celular real."""

import json
from pathlib import Path

import pytest

from fb_autos import adb

pytestmark = pytest.mark.device

VERSIONS_FILE = Path(__file__).parents[1] / "fixtures" / "app_versions.json"


def test_developer_mode(device):  # 0.3
    assert adb.get_setting("global", "development_settings_enabled") == "1"
    assert adb.get_setting("global", "adb_enabled") == "1"


def test_device_authorized(device):  # 0.4
    assert device.state == "device"


def test_stay_awake(device):  # 0.5
    assert adb.get_setting("global", "stay_on_while_plugged_in") not in ("0", "null", "")
    assert not adb.keyguard_showing(), "Tela de bloqueio ativa: remova o PIN/padrão"


def test_battery_whitelist(device):  # 0.6
    whitelist = adb.shell("dumpsys deviceidle whitelist")
    for pkg in (adb.FACEBOOK_PKG, adb.MESSENGER_PKG):
        assert pkg in whitelist, f"{pkg} ainda está com economia de bateria"


def test_app_versions(device):  # 0.7
    current = {pkg: adb.package_version(pkg) for pkg in (adb.FACEBOOK_PKG, adb.MESSENGER_PKG)}
    if not VERSIONS_FILE.exists():
        VERSIONS_FILE.write_text(json.dumps(current, indent=2) + "\n")
        pytest.skip(f"Versões gravadas pela primeira vez: {current}")
    saved = json.loads(VERSIONS_FILE.read_text())
    assert current == saved, f"Apps atualizaram ({saved} → {current}): revise os seletores"


def test_uiautomator_ready(device):  # 0.8
    import uiautomator2 as u2

    info = u2.connect(device.serial).info
    assert info["screenOn"] is True
    assert info["displayWidth"] > 0


def test_apps_logged_in(device):  # 0.9
    import uiautomator2 as u2

    for pkg in (adb.FACEBOOK_PKG, adb.MESSENGER_PKG):
        assert adb.is_installed(pkg), f"{pkg} não está instalado"

    d = u2.connect(device.serial)
    d.app_start(adb.FACEBOOK_PKG, stop=True)
    d.sleep(5)
    assert not d(text="Entrar").exists, "Facebook está deslogado"
    assert d(textContains="Amigos").exists or d(descriptionContains="Amigos").exists, (
        "Facebook não está em português (pt-BR)"
    )


@pytest.mark.ubuntu
def test_udev_permission():  # 0.1b
    import grp
    import os

    groups = {grp.getgrgid(g).gr_name for g in os.getgroups()}
    assert "plugdev" in groups, "Adicione o usuário ao grupo: sudo usermod -aG plugdev $USER"
    found = adb.devices()
    assert all(d.state != "no" for d in found), "adb sem permissão no USB: confira as regras udev"
