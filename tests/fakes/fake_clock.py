from datetime import datetime, timedelta


class FakeClock:
    """Relógio controlado pelo teste: `sleep` avança o tempo na hora, sem esperar."""

    def __init__(self, start: datetime = datetime(2026, 1, 5, 9, 0, 0)):
        self._now = start
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return self._now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self._now += timedelta(seconds=seconds)

    def advance(self, **kwargs) -> None:
        self._now += timedelta(**kwargs)

    def set(self, moment: datetime) -> None:
        self._now = moment
