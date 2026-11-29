import subprocess
from unittest.mock import patch

import pytest

from fb_autos import adb

DEVICES_OUTPUT = """List of devices attached
R58M123ABC\tdevice
emulator-5554\tunauthorized

"""


def test_parse_devices():
    assert adb.parse_devices(DEVICES_OUTPUT) == [
        adb.Device("R58M123ABC", "device"),
        adb.Device("emulator-5554", "unauthorized"),
    ]


def test_parse_devices_empty():
    assert adb.parse_devices("List of devices attached\n\n") == []


def test_parse_devices_ignores_daemon_lines():
    out = (
        "* daemon not running; starting now\n* daemon started\n"
        "List of devices attached\nX\tdevice\n"
    )
    assert adb.parse_devices(out) == [adb.Device("X", "device")]


def test_parse_package_version():
    out = (
        "Packages:\n  Package [com.facebook.katana]\n"
        "    versionCode=1 \n    versionName=480.0.0.1\n"
    )
    assert adb.parse_package_version(out) == "480.0.0.1"


def test_parse_package_version_missing():
    assert adb.parse_package_version("nada aqui") is None


@pytest.mark.parametrize(
    "text,expected",
    [
        ("mDreamingLockscreen=true mShowingDream=false", True),
        ("isKeyguardShowing=true", True),
        ("mDreamingLockscreen=false isKeyguardShowing=false", False),
    ],
)
def test_parse_keyguard_showing(text, expected):
    assert adb.parse_keyguard_showing(text) is expected


def _completed(stdout="", returncode=0, stderr=""):
    return subprocess.CompletedProcess(["adb"], returncode, stdout=stdout, stderr=stderr)


def test_run_success():
    with patch("subprocess.run", return_value=_completed("ok\n")) as m:
        assert adb.run("devices") == "ok\n"
    assert m.call_args.args[0] == ["adb", "devices"]


def test_run_nonzero_raises():
    with (
        patch("subprocess.run", return_value=_completed(returncode=1, stderr="boom")),
        pytest.raises(adb.AdbError, match="boom"),
    ):
        adb.run("devices")


@pytest.mark.parametrize(
    "os_name,hint",
    [("macos", "brew install --cask android-platform-tools"), ("ubuntu", "sudo apt install")],
)
def test_run_adb_missing_shows_install_hint(os_name, hint):
    with (
        patch("fb_autos.platform.current", return_value=os_name),
        patch("subprocess.run", side_effect=FileNotFoundError),
        pytest.raises(adb.AdbError, match=hint),
    ):
        adb.run("devices")


def test_install_hint_unsupported_os():
    with patch("fb_autos.platform.current", side_effect=adb.platform.UnsupportedPlatform):
        assert "platform-tools" in adb.install_hint()


def test_run_timeout():
    with (
        patch("subprocess.run", side_effect=subprocess.TimeoutExpired("adb", 1)),
        pytest.raises(adb.AdbError, match="demorou"),
    ):
        adb.run("devices", timeout=1)


def test_shell_helpers():
    with patch("subprocess.run", return_value=_completed(" 1 \n")):
        assert adb.get_setting("global", "adb_enabled") == "1"
    with patch("subprocess.run", return_value=_completed(DEVICES_OUTPUT)):
        assert len(adb.devices()) == 2
    with patch("subprocess.run", return_value=_completed("package:com.facebook.katana\n")):
        assert adb.is_installed(adb.FACEBOOK_PKG)
        assert not adb.is_installed(adb.MESSENGER_PKG)
    with patch("subprocess.run", return_value=_completed("versionName=1.2\n")):
        assert adb.package_version(adb.FACEBOOK_PKG) == "1.2"
    with patch("subprocess.run", return_value=_completed("isKeyguardShowing=false")):
        assert adb.keyguard_showing() is False
