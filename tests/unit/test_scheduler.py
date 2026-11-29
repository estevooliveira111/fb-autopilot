"""Fase 5: loop contínuo, horário ativo, bloqueio e recuperação de erros."""

from datetime import datetime
from unittest.mock import MagicMock

from fb_autos import adb
from fb_autos.device import DeviceError, DeviceUnavailable
from fb_autos.scheduler import (
    CHECKPOINT,
    DEVICE_UNAVAILABLE,
    INACTIVE,
    LOCKED,
    OK,
    PAUSED,
    Scheduler,
)
from fb_autos.selectors import FRIEND_REQUESTS_URL
from tests.conftest import make_config
from tests.fakes.fake_device import FakeDevice


def make(tmp_path, storage, clock, rng, connect, alerter=None, **cfg):
    return Scheduler(make_config(tmp_path, **cfg), storage, connect, clock, rng, alerter)


def test_cycle_order(tmp_path, storage, clock, rng):  # 5.1
    d = FakeDevice(friend_requests=["Ana"], threads=["Bia"])
    report = make(tmp_path, storage, clock, rng, lambda: d).cycle()
    assert report.status == OK
    actions = [c for c in d.calls if c[0] in ("screen_on", "app", "url")]
    assert actions[0] == ("screen_on",)
    assert actions.index(("app", adb.MESSENGER_PKG)) < actions.index(("url", FRIEND_REQUESTS_URL))
    assert report.messenger.replied == ["Bia"]
    assert report.friends.accepted == ["Ana"]


def test_cycle_interval(tmp_path, storage, clock, rng):  # 5.1
    s = make(tmp_path, storage, clock, rng, lambda: FakeDevice())
    delays = [s.next_delay() for _ in range(500)]
    assert all(300 <= x <= 600 for x in delays)


def test_run_cycles_and_sleeps(tmp_path, storage, clock, rng):  # 5.1
    s = make(tmp_path, storage, clock, rng, lambda: FakeDevice())
    s.run(max_cycles=3)
    cycle_sleeps = [x for x in clock.sleeps if x >= 300]
    assert len(cycle_sleeps) == 2


def test_active_hours(tmp_path, storage, clock, rng):  # 5.2
    d = FakeDevice()
    s = make(tmp_path, storage, clock, rng, lambda: d)
    for hour, minute, expected in [(6, 59, INACTIVE), (7, 0, OK), (22, 59, OK), (23, 1, INACTIVE)]:
        clock.set(datetime(2026, 1, 5, hour, minute))
        assert s.cycle().status == expected


def test_checkpoint_pauses_and_alerts(tmp_path, storage, clock, rng):  # 5.3
    d = FakeDevice(threads=["Ana"])
    d.checkpoint = True
    alerter = MagicMock()
    s = make(tmp_path, storage, clock, rng, lambda: d, alerter)
    assert s.cycle().status == CHECKPOINT
    assert any(c[0] == "screenshot" and "checkpoint" in c[1] for c in d.calls)
    alerter.send.assert_called_once()
    d.checkpoint = False
    assert s.cycle().status == PAUSED
    clock.advance(hours=24, minutes=1)
    assert s.cycle().status == OK


def test_device_disconnect(tmp_path, storage, clock, rng):  # 5.4
    d = FakeDevice(threads=["Ana"])
    state = {"n": 0}
    alerter = MagicMock()

    def connect():
        state["n"] += 1
        if state["n"] in (2, 3):
            raise DeviceUnavailable("cabo solto")
        return d

    s = make(tmp_path, storage, clock, rng, connect, alerter)
    statuses = [s.cycle().status for _ in range(4)]
    assert statuses == [OK, DEVICE_UNAVAILABLE, DEVICE_UNAVAILABLE, OK]
    assert alerter.send.call_count == 1  # avisa uma vez só por desconexão


def test_app_crash_does_not_stop_friends(tmp_path, storage, clock, rng):  # 5.4
    d = FakeDevice(friend_requests=["Ana"], threads=["Bia"])
    d.errors["start_app"] = DeviceError("Messenger travou")
    report = make(tmp_path, storage, clock, rng, lambda: d).cycle()
    assert report.status == OK
    assert report.errors and "Messenger travou" in report.errors[0]
    assert report.friends.accepted == ["Ana"]
    assert any(c[0] == "screenshot" for c in d.calls)


def test_screenshot_failure_is_tolerated(tmp_path, storage, clock, rng):
    d = FakeDevice()
    d.errors["start_app"] = DeviceError("travou")
    d.errors["screenshot"] = DeviceError("sem screenshot")
    assert make(tmp_path, storage, clock, rng, lambda: d).cycle().status == OK


def test_locked_screen_skips_cycle(tmp_path, storage, clock, rng):
    d = FakeDevice(threads=["Ana"])
    d.locked = True
    assert make(tmp_path, storage, clock, rng, lambda: d).cycle().status == LOCKED
    assert d.typed == []


def test_no_alerter_is_fine(tmp_path, storage, clock, rng):
    def connect():
        raise DeviceUnavailable("x")

    assert make(tmp_path, storage, clock, rng, connect).cycle().status == DEVICE_UNAVAILABLE
