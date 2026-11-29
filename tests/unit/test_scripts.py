"""Fases 0.10 e 6: scripts de instalação e arquivos de serviço (macOS e Ubuntu)."""

import configparser
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]
SCRIPTS = ROOT / "scripts"


def run_script(name, *args, os_name):
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": "/tmp/fake-home", "USER": "tester"}
    env.update({"FB_AUTOS_OS": os_name, "FB_AUTOS_UV": "/opt/uv/bin/uv"})
    return subprocess.run(
        ["bash", str(SCRIPTS / name), *args], capture_output=True, text=True, env=env, check=False
    )


# --- setup.sh (0.10) -------------------------------------------------------
def test_setup_dry_run_macos():
    out = run_script("setup.sh", "--dry-run", os_name="macos")
    assert out.returncode == 0, out.stderr
    assert "+ brew install --cask android-platform-tools" in out.stdout
    assert "apt-get" not in out.stdout
    assert "+ uv sync" in out.stdout


def test_setup_dry_run_ubuntu():
    out = run_script("setup.sh", "--dry-run", os_name="ubuntu")
    assert out.returncode == 0, out.stderr
    assert "sudo apt-get install -y adb" in out.stdout
    assert "+ sudo usermod -aG plugdev tester" in out.stdout
    assert "astral.sh/uv/install.sh" in out.stdout
    assert "brew" not in out.stdout


def test_setup_unsupported():
    out = run_script("setup.sh", "--dry-run", os_name="unsupported")
    assert out.returncode == 1
    assert "não suportado" in out.stderr


def test_setup_unknown_option():
    assert run_script("setup.sh", "--xpto", os_name="macos").returncode == 2


# --- install_service.sh (6.3) ---------------------------------------------
def test_install_service_dry_run_macos():
    out = run_script("install_service.sh", "--dry-run", os_name="macos")
    assert out.returncode == 0, out.stderr
    assert "Library/LaunchAgents/com.fbautos.plist" in out.stdout
    assert "+ launchctl bootstrap gui/" in out.stdout
    assert "systemctl" not in out.stdout


def test_install_service_dry_run_ubuntu():
    out = run_script("install_service.sh", "--dry-run", os_name="ubuntu")
    assert out.returncode == 0, out.stderr
    assert ".config/systemd/user/fb-autos.service" in out.stdout
    assert "+ systemctl --user enable --now fb-autos.service" in out.stdout
    assert "+ loginctl enable-linger tester" in out.stdout
    assert "launchctl" not in out.stdout


@pytest.mark.parametrize("os_name", ["macos", "ubuntu"])
@pytest.mark.parametrize("action", ["--status", "--uninstall"])
def test_install_service_other_actions(os_name, action):
    out = run_script("install_service.sh", "--dry-run", action, os_name=os_name)
    assert out.returncode == 0, out.stderr
    assert out.stdout.startswith("+ ")


def test_install_service_unsupported():
    assert run_script("install_service.sh", "--dry-run", os_name="x").returncode == 1


# --- arquivos de serviço (6.1 e 6.2) ---------------------------------------
def test_macos_plist(tmp_path):  # 6.1
    out = run_script("install_service.sh", "--render", os_name="macos")
    assert out.returncode == 0, out.stderr
    plist = plistlib.loads(out.stdout.encode())
    assert plist["Label"] == "com.fbautos"
    assert plist["RunAtLoad"] is True
    assert plist["KeepAlive"] is True
    args = plist["ProgramArguments"]
    assert args[:2] == ["/usr/bin/caffeinate", "-s"]
    assert args[2] == "/opt/uv/bin/uv"
    assert str(ROOT) in args
    assert args[-3:] == ["python", "-m", "fb_autos"]
    assert plist["EnvironmentVariables"]["FB_AUTOS_CONFIG"] == f"{ROOT}/config.yaml"
    assert "{{" not in out.stdout
    if sys.platform == "darwin" and shutil.which("plutil"):
        path = tmp_path / "com.fbautos.plist"
        path.write_text(out.stdout)
        lint = subprocess.run(["plutil", "-lint", str(path)], capture_output=True, text=True)
        assert lint.returncode == 0, lint.stdout


def test_ubuntu_unit(tmp_path):  # 6.2
    out = run_script("install_service.sh", "--render", os_name="ubuntu")
    assert out.returncode == 0, out.stderr
    unit = configparser.ConfigParser(strict=False, interpolation=None)
    unit.optionxform = str
    unit.read_string(out.stdout)
    assert set(unit.sections()) == {"Unit", "Service", "Install"}
    assert unit["Service"]["Restart"] == "always"
    assert unit["Service"]["RestartSec"] == "30"
    assert unit["Install"]["WantedBy"] == "default.target"
    exec_start = unit["Service"]["ExecStart"]
    assert exec_start.startswith("/usr/bin/systemd-inhibit --what=sleep:idle")
    assert exec_start.endswith("python -m fb_autos")
    assert "{{" not in out.stdout
    if sys.platform.startswith("linux") and shutil.which("systemd-analyze"):
        path = tmp_path / "fb-autos.service"
        path.write_text(out.stdout)
        verify = subprocess.run(
            ["systemd-analyze", "verify", str(path)], capture_output=True, text=True
        )
        assert "fb-autos.service" not in verify.stderr or verify.returncode == 0, verify.stderr


@pytest.mark.skipif(not shutil.which("shellcheck"), reason="shellcheck não instalado")
def test_shellcheck():
    out = subprocess.run(
        ["shellcheck", "-x", *map(str, SCRIPTS.glob("*.sh"))],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert out.returncode == 0, out.stdout
