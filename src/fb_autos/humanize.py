"""Pausas aleatórias para o robô não ter um ritmo de máquina."""

import random

from fb_autos.clock import Clock


def random_seconds(rng: random.Random, bounds: tuple[float, float]) -> float:
    low, high = bounds
    return rng.uniform(low, high)


def pause(clock: Clock, rng: random.Random, bounds: tuple[float, float]) -> float:
    seconds = random_seconds(rng, bounds)
    clock.sleep(seconds)
    return seconds
