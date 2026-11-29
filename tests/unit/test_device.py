from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from fb_autos import adb
from fb_autos.device import DeviceError, DeviceUnavailable, RealDevice, connect


@pytest.fixture
def u2():
    d = MagicMock()
    d.shell.return_value = SimpleNamespace(output="isKeyguardShowing=false", exit_code=0)
    d.dump_hierarchy.return_value = "<hierarchy/>"
    return d


def test_connect_ok(u2):
    module = MagicMock()
    module.connect.return_value = u2
    device = connect("ABC", u2_module=module)
    module.connect.assert_called_once_with("ABC")
    assert isinstance(device, RealDevice)


def test_connect_unavailable():
    module = MagicMock()
    module.connect.side_effect = ConnectionError("sem celular")
    with pytest.raises(DeviceUnavailable, match="sem celular"):
        connect(u2_module=module)


def test_real_device_calls(u2, tmp_path):
    d = RealDevice(u2)
    assert d.dump_xml() == "<hierarchy/>"
    d.click(10, 20)
    u2.click.assert_called_once_with(10, 20)
    d.send_text("oi")
    u2.send_keys.assert_called_once_with("oi", clear=True)
    d.swipe_up()
    u2.swipe_ext.assert_called_once()
    d.back()
    u2.press.assert_called_once_with("back")
    d.start_app(adb.MESSENGER_PKG)
    u2.app_start.assert_called_once_with(adb.MESSENGER_PKG)
    d.open_url("https://x")
    assert "https://x" in u2.shell.call_args.args[0]
    d.screen_on()
    u2.screen_on.assert_called_once()
    assert d.is_locked() is False
    d.screenshot(tmp_path / "a" / "s.png")
    assert Path(u2.screenshot.call_args.args[0]).parent.exists()


def test_real_device_wraps_errors(u2):
    u2.click.side_effect = OSError("cabo solto")
    with pytest.raises(DeviceError, match="cabo solto"):
        RealDevice(u2).click(1, 1)


def test_locked_detection(u2):
    u2.shell.return_value = SimpleNamespace(output="mDreamingLockscreen=true")
    assert RealDevice(u2).is_locked() is True
