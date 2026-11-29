"""Ações de tela usadas pelos robôs: ler (checando bloqueio), tocar e esperar."""

import random

from fb_autos.clock import Clock
from fb_autos.device import Device
from fb_autos.humanize import pause
from fb_autos.safety import Safety
from fb_autos.ui import Node, parse

NAVIGATION_WAIT = (1.5, 3.0)


class Ui:
    def __init__(self, device: Device, safety: Safety, clock: Clock, rng: random.Random):
        self.device = device
        self.safety = safety
        self.clock = clock
        self.rng = rng

    def dump(self) -> Node:
        root = parse(self.device.dump_xml())
        self.safety.check_screen(root)
        return root

    def tap(self, node: Node) -> None:
        x, y = node.center
        self.device.click(x, y)

    def wait(self, bounds: tuple[float, float] = NAVIGATION_WAIT) -> float:
        return pause(self.clock, self.rng, bounds)
