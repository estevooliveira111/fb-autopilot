from datetime import datetime, timedelta

from fb_autos.storage import ACCEPT, REPLY, Storage

NOW = datetime(2026, 1, 5, 9, 0, 0)


def test_accept_and_count(storage):
    storage.record_accept("Ana", NOW)
    storage.record_accept("Bia", NOW + timedelta(minutes=1))
    assert storage.count_events(ACCEPT, NOW - timedelta(hours=1)) == 2
    assert storage.count_events(REPLY, NOW - timedelta(hours=1)) == 0
    assert storage.count_total(ACCEPT) == 2


def test_reply_is_not_duplicated(storage):
    assert storage.record_reply("Ana", "Ana", NOW) is True
    assert storage.record_reply("Ana", "Ana", NOW + timedelta(minutes=5)) is False
    assert storage.has_replied("Ana")
    assert not storage.has_replied("Bia")
    assert storage.count_total(REPLY) == 1


def test_pending_cleared_after_reply(storage):
    storage.mark_pending("Ana", "Ana", NOW)
    storage.mark_pending("Ana", "Ana", NOW)
    assert storage.pending_keys() == {"Ana"}
    storage.record_reply("Ana", "Ana", NOW)
    assert storage.pending_keys() == set()


def test_hourly_window_rolls(storage):
    storage.record_accept("Ana", NOW)
    later = NOW + timedelta(hours=1, seconds=1)
    assert storage.count_events(ACCEPT, later - timedelta(hours=1)) == 0


def test_stats_daily_counters_reset_next_day(storage):
    storage.record_accept("Ana", NOW)
    storage.record_reply("Bia", "Bia", NOW)
    today = storage.stats(NOW)
    assert today["aceitos_hoje"] == 1
    assert today["respondidos_hoje"] == 1
    tomorrow = storage.stats(NOW + timedelta(days=1))
    assert tomorrow["aceitos_hoje"] == 0
    assert tomorrow["respondidos_hoje"] == 0
    assert tomorrow["aceitos_total"] == 1


def test_meta(storage):
    assert storage.get_meta("x") is None
    storage.set_meta("x", "1")
    storage.set_meta("x", "2")
    assert storage.get_meta("x") == "2"
    storage.delete_meta("x")
    assert storage.get_meta("x") is None


def test_data_survives_reopen(tmp_path):
    path = tmp_path / "sub" / "db.sqlite"
    with Storage(path) as s:
        s.record_reply("Ana", "Ana", NOW)
        s.record_accept("Bia", NOW)
    with Storage(path) as s:
        assert s.has_replied("Ana")
        assert s.count_total(ACCEPT) == 1
