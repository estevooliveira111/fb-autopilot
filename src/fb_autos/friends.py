"""Tarefas 2 e 3: aceitar solicitações de amizade (novas e pendentes)."""

from dataclasses import dataclass, field

from loguru import logger

from fb_autos import selectors as sel
from fb_autos.clock import Clock
from fb_autos.config import Config
from fb_autos.device import Device
from fb_autos.safety import Safety
from fb_autos.screen import Ui
from fb_autos.storage import Storage
from fb_autos.ui import exists, find_all

MAX_STALE_SCROLLS = 2


@dataclass
class FriendsResult:
    accepted: list[str] = field(default_factory=list)
    would_accept: list[str] = field(default_factory=list)
    screen_ok: bool = True


class FriendsBot:
    def __init__(
        self,
        device: Device,
        ui: Ui,
        storage: Storage,
        safety: Safety,
        config: Config,
        clock: Clock,
    ):
        self.device = device
        self.ui = ui
        self.storage = storage
        self.safety = safety
        self.config = config
        self.clock = clock

    def run_cycle(self) -> FriendsResult:
        cfg = self.config.friends
        result = FriendsResult()
        limit = min(cfg.max_per_cycle, self.safety.remaining_accepts())
        if not cfg.enabled or limit <= 0:
            logger.info("Amizades: nada a fazer agora (limite atingido ou desativado)")
            return result

        self.device.open_url(sel.FRIEND_REQUESTS_URL)
        self.ui.wait()
        root = self.ui.dump()
        if not exists(root, sel.FRIEND_REQUESTS_SCREEN):
            logger.warning("Amizades: a tela de solicitações não abriu")
            result.screen_ok = False
            return result

        seen: set[str] = set()
        stale_scrolls = 0
        while len(result.accepted) + len(result.would_accept) < limit:
            buttons = find_all(root, sel.CONFIRM_BUTTON)
            if not buttons:
                break
            candidates = []
            for button in buttons:
                name = sel.request_name(button)
                if name and name not in seen:
                    candidates.append((name, button))
            if not candidates:
                if stale_scrolls >= MAX_STALE_SCROLLS:
                    break
                self.device.swipe_up()
                self.ui.wait()
                stale_scrolls += 1
                root = self.ui.dump()
                continue

            stale_scrolls = 0
            name, button = candidates[0]
            seen.add(name)
            if self.config.dry_run:
                logger.info("Amizades [simulação]: aceitaria {}", name)
                result.would_accept.append(name)
            else:
                self.ui.tap(button)
                self.storage.record_accept(name, self.clock.now())
                result.accepted.append(name)
                logger.info("Amizades: aceitou {}", name)
                self.ui.wait(cfg.delay_seconds)
            root = self.ui.dump()

        return result
