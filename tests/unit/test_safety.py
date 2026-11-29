from datetime import datetime, time, timedelta

import pytest

from fb_autos.safety import CheckpointDetected, Safety
from fb_autos.storage import Storage
from fb_autos.ui import parse
from tests.conftest import SCREENS, make_config


@pytest.fixture
def safety(storage, clock):
    return Safety(make_config(), storage, clock)


@pytest.mark.parametrize(
    "hour,minute,active",
    [(6, 59, False), (7, 0, True), (12, 0, True), (22, 59, True), (23, 0, False), (23, 1, False)],
)
def test_active_hours(safety, hour, minute, active):  # 5.2
    assert safety.in_active_hours(datetime(2026, 1, 5, hour, minute)) is active


def test_remaining_accepts_hour_and_day(safety, storage, clock):
    for _ in range(29):
        storage.record_accept("x", clock.now())
    assert safety.remaining_accepts() == 1
    clock.advance(hours=2)
    assert safety.remaining_accepts() == 30
    for _ in range(121):
        storage.record_accept("x", clock.now())
        clock.advance(seconds=1)
    clock.advance(hours=2)
    assert safety.remaining_accepts() == 0  # 150 no dia


def test_remaining_replies(safety, storage, clock):
    for i in range(40):
        storage.record_reply(f"p{i}", f"p{i}", clock.now())
    assert safety.remaining_replies() == 0


def test_checkpoint_pauses_24h(safety, clock):  # 5.3
    root = parse((SCREENS / "checkpoint.xml").read_text())
    with pytest.raises(CheckpointDetected, match="Confirme sua identidade"):
        safety.check_screen(root)
    until = safety.pause("Confirme sua identidade")
    assert until == clock.now() + timedelta(hours=24)
    clock.advance(hours=23, minutes=59)
    assert safety.paused_until() == until
    clock.advance(minutes=2)
    assert safety.paused_until() is None
    assert safety.storage.get_meta("paused_reason") is None


def test_pause_survives_restart(tmp_path, clock):  # 5.3
    path = tmp_path / "db.sqlite"
    with Storage(path) as s:
        Safety(make_config(), s, clock).pause("bloqueio")
    with Storage(path) as s:
        assert Safety(make_config(), s, clock).paused_until() is not None


def test_custom_active_hours(storage, clock):
    s = Safety(make_config(active_hours=["08:30", "18:00"]), storage, clock)
    assert s.config.active_hours == (time(8, 30), time(18, 0))
    assert not s.in_active_hours(datetime(2026, 1, 5, 8, 29))
