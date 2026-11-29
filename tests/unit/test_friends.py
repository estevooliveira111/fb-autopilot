"""Fase 3: aceitar amizades (tarefas 2 e 3 do .todo.md)."""

from datetime import timedelta

from fb_autos.friends import FriendsBot
from fb_autos.scheduler import Scheduler
from fb_autos.selectors import FRIEND_REQUESTS_URL
from fb_autos.storage import ACCEPT
from tests.conftest import make_config
from tests.fakes.fake_device import FakeDevice

FAST = {"delay_seconds": [15, 45]}


def names(n):
    return [f"Pessoa {i:03d}" for i in range(n)]


def make_bot(bot_env, storage, clock, device, **cfg):
    config, safety, ui = bot_env(device, **cfg)
    return FriendsBot(device, ui, storage, safety, config, clock)


def test_opens_requests(bot_env, storage, clock):  # 3.1
    d = FakeDevice(friend_requests=["Ana"])
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert ("url", FRIEND_REQUESTS_URL) in d.calls
    assert result.screen_ok


def test_wrong_screen_aborts(bot_env, storage, clock):  # 3.1
    d = FakeDevice(friend_requests=["Ana"])
    d.open_url = lambda url: d.calls.append(("url", url))  # não navega
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.screen_ok is False
    assert d.clicks == []


def test_accepts_all_visible(bot_env, storage, clock):  # 3.2
    d = FakeDevice(friend_requests=["Ana", "Bruno", "Carla"])
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.accepted == ["Ana", "Bruno", "Carla"]
    assert d.accepted_friends == ["Ana", "Bruno", "Carla"]
    assert d.friend_requests == []
    assert storage.count_total(ACCEPT) == 3


def test_pause_between_accepts(bot_env, storage, clock):  # 3.2
    d = FakeDevice(friend_requests=["Ana", "Bruno", "Carla"])
    make_bot(bot_env, storage, clock, d, friends=FAST).run_cycle()
    long_pauses = [s for s in clock.sleeps if s >= 15]
    assert len(long_pauses) == 3
    assert all(15 <= s <= 45 for s in long_pauses)


def test_empty_list(bot_env, storage, clock):  # 3.2
    d = FakeDevice(friend_requests=[])
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.accepted == []
    assert d.clicks == []


def test_stops_at_max_per_cycle(bot_env, storage, clock):  # 3.3
    d = FakeDevice(friend_requests=names(25))
    result = make_bot(bot_env, storage, clock, d, friends={"max_per_cycle": 10}).run_cycle()
    assert len(result.accepted) == 10
    assert len(d.friend_requests) == 15


def test_respects_hourly_limit(bot_env, storage, clock):  # 3.3
    for _ in range(29):
        storage.record_accept("antigo", clock.now())
    d = FakeDevice(friend_requests=names(5))
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert len(result.accepted) == 1


def test_respects_daily_limit(bot_env, storage, clock):  # 3.3
    for _ in range(150):
        storage.record_accept("antigo", clock.now() - timedelta(hours=2))
    d = FakeDevice(friend_requests=names(5))
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.accepted == []
    assert ("url", FRIEND_REQUESTS_URL) not in d.calls


def test_disabled(bot_env, storage, clock):
    d = FakeDevice(friend_requests=names(5))
    result = make_bot(bot_env, storage, clock, d, friends={"enabled": False}).run_cycle()
    assert result.accepted == []


def test_scrolls_until_end(bot_env, storage, clock):  # 3.3
    d = FakeDevice(friend_requests=names(12), page_size=5)
    result = make_bot(
        bot_env, storage, clock, d, dry_run=True, friends={"max_per_cycle": 50}
    ).run_cycle()
    assert result.would_accept == names(12)
    assert any(c == ("swipe",) for c in d.calls)


def test_dry_run_never_clicks(bot_env, storage, clock):  # 3.4
    d = FakeDevice(friend_requests=["Ana", "Bruno"])
    result = make_bot(bot_env, storage, clock, d, dry_run=True).run_cycle()
    assert result.would_accept == ["Ana", "Bruno"]
    assert d.clicks == []
    assert d.friend_requests == ["Ana", "Bruno"]
    assert storage.count_total(ACCEPT) == 0


def test_backlog_spread(tmp_path, storage, clock, rng):  # 3.6
    """400 pendentes em 3 dias: nunca passa de 30/hora nem de 150/dia e zera a lista."""
    d = FakeDevice(friend_requests=names(400))
    config = make_config(tmp_path, messenger={"enabled": False})
    scheduler = Scheduler(config, storage, lambda: d, clock, rng)
    start = clock.now()
    while d.friend_requests and clock.now() - start < timedelta(days=4):
        scheduler.cycle()
        clock.sleep(scheduler.next_delay())

    assert d.friend_requests == []
    assert len(d.accepted_friends) == 400
    times = [
        clock.now().fromisoformat(r[0])
        for r in storage.conn.execute("SELECT at FROM events WHERE kind = 'accept' ORDER BY at")
    ]
    for i, t in enumerate(times):
        window = [x for x in times[i:] if x - t < timedelta(hours=1)]
        assert len(window) <= 30
    per_day = {}
    for t in times:
        per_day[t.date()] = per_day.get(t.date(), 0) + 1
    assert max(per_day.values()) <= 150
    assert len(per_day) == 3
