"""Proteção da conta: limites, horário ativo e pausa ao detectar bloqueio."""

from datetime import datetime, timedelta

from fb_autos.clock import Clock
from fb_autos.config import Config
from fb_autos.selectors import checkpoint_phrase
from fb_autos.storage import ACCEPT, REPLY, Storage, start_of_day
from fb_autos.ui import Node

PAUSE_KEY = "paused_until"
PAUSE_REASON_KEY = "paused_reason"


class CheckpointDetected(RuntimeError):
    """O Facebook mostrou uma tela de verificação ou bloqueio."""


class Safety:
    def __init__(self, config: Config, storage: Storage, clock: Clock):
        self.config = config
        self.storage = storage
        self.clock = clock

    def in_active_hours(self, now: datetime | None = None) -> bool:
        now = now or self.clock.now()
        start, end = self.config.active_hours
        return start <= now.time() < end

    def remaining_accepts(self) -> int:
        now = self.clock.now()
        cfg = self.config.friends
        last_hour = self.storage.count_events(ACCEPT, now - timedelta(hours=1))
        today = self.storage.count_events(ACCEPT, start_of_day(now) - timedelta(seconds=1))
        return max(0, min(cfg.max_per_hour - last_hour, cfg.max_per_day - today))

    def remaining_replies(self) -> int:
        now = self.clock.now()
        last_hour = self.storage.count_events(REPLY, now - timedelta(hours=1))
        return max(0, self.config.messenger.max_per_hour - last_hour)

    def check_screen(self, root: Node) -> None:
        phrase = checkpoint_phrase(root)
        if phrase:
            raise CheckpointDetected(phrase)

    def pause(self, reason: str) -> datetime:
        until = self.clock.now() + timedelta(hours=self.config.checkpoint_pause_hours)
        self.storage.set_meta(PAUSE_KEY, until.isoformat(timespec="seconds"))
        self.storage.set_meta(PAUSE_REASON_KEY, reason)
        return until

    def paused_until(self) -> datetime | None:
        value = self.storage.get_meta(PAUSE_KEY)
        if value is None:
            return None
        until = datetime.fromisoformat(value)
        if until <= self.clock.now():
            self.storage.delete_meta(PAUSE_KEY)
            self.storage.delete_meta(PAUSE_REASON_KEY)
            return None
        return until
