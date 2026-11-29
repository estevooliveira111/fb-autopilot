import random

from fb_autos.humanize import pause, random_seconds


def test_values_stay_in_bounds_and_vary():
    rng = random.Random(1)
    values = [random_seconds(rng, (15, 45)) for _ in range(1000)]
    assert all(15 <= v <= 45 for v in values)
    assert len({round(v, 3) for v in values}) > 900


def test_pause_sleeps_on_clock(clock):
    seconds = pause(clock, random.Random(1), (2, 3))
    assert clock.sleeps == [seconds]
    assert 2 <= seconds <= 3
