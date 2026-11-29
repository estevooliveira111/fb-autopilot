import pytest

from fb_autos import adb
from fb_autos.device import DeviceError, DeviceUnavailable
from fb_autos.ui import parse
from tests.fakes.fake_device import FakeDevice


def test_fake_device_renders_and_records(tmp_path):
    d = FakeDevice(friend_requests=["Ana"])
    d.open_url("https://www.facebook.com/friends/requests")
    root = parse(d.dump_xml())
    button = next(n for n in root.iter() if n.text == "Confirmar")
    d.click(*button.center)
    assert d.accepted_friends == ["Ana"]
    assert d.clicks == [("click", *button.center)]
    d.screenshot(tmp_path / "s.png")
    assert (tmp_path / "s.png").exists()


def test_fake_device_errors():
    d = FakeDevice()
    d.errors["start_app"] = DeviceError("app travou")
    with pytest.raises(DeviceError, match="travou"):
        d.start_app(adb.MESSENGER_PKG)
    d.connected = False
    with pytest.raises(DeviceUnavailable):
        d.dump_xml()


def test_fake_device_navigation():
    d = FakeDevice(threads=["Ana"])
    d.start_app(adb.MESSENGER_PKG)
    assert d.screen == "inbox"
    d._go("menu")
    d.back()
    assert d.screen == "inbox"
    d.start_app(adb.FACEBOOK_PKG)
    assert d.screen == "home"
    d.back()
    assert d.screen == "home"
    d.swipe_up()
    assert d.offset == 0
    assert not d.is_locked()
    d.screen_on()
    d.send_text("ignorado sem foco")
    assert d.composer_text == ""
    d.click(1, 1)  # toque fora de qualquer botão não faz nada


def test_fake_clock(clock):
    start = clock.now()
    clock.sleep(30)
    clock.advance(minutes=1)
    assert (clock.now() - start).total_seconds() == 90
    assert clock.sleeps == [30]
    clock.set(start)
    assert clock.now() == start
