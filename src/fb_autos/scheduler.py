"""Loop principal: a cada 5–10 min, responde no Messenger e depois aceita amizades."""

import random
from collections.abc import Callable
from dataclasses import dataclass, field

from loguru import logger

from fb_autos.alerts import Alerter
from fb_autos.clock import Clock
from fb_autos.config import Config
from fb_autos.device import Device, DeviceError
from fb_autos.friends import FriendsBot, FriendsResult
from fb_autos.messenger import MessengerBot, MessengerResult
from fb_autos.safety import CheckpointDetected, Safety
from fb_autos.screen import Ui
from fb_autos.storage import Storage

OK = "ok"
PAUSED = "paused"
INACTIVE = "inactive"
DEVICE_UNAVAILABLE = "device_unavailable"
LOCKED = "locked"
CHECKPOINT = "checkpoint"


@dataclass
class CycleReport:
    status: str
    messenger: MessengerResult | None = None
    friends: FriendsResult | None = None
    errors: list[str] = field(default_factory=list)


class Scheduler:
    def __init__(
        self,
        config: Config,
        storage: Storage,
        connect: Callable[[], Device],
        clock: Clock,
        rng: random.Random,
        alerter: Alerter | None = None,
    ):
        self.config = config
        self.storage = storage
        self.connect = connect
        self.clock = clock
        self.rng = rng
        self.alerter = alerter
        self.safety = Safety(config, storage, clock)
        self._device_alerted = False

    def _alert(self, title: str, message: str) -> None:
        if self.alerter is not None:
            self.alerter.send(title, message)

    def _screenshot(self, device: Device, reason: str) -> None:
        stamp = self.clock.now().strftime("%Y%m%d-%H%M%S")
        path = self.config.log_dir / "screenshots" / f"{stamp}-{reason}.png"
        try:
            device.screenshot(path)
            logger.info("Screenshot salvo em {}", path)
        except Exception as exc:
            logger.warning("Não deu para salvar o screenshot: {}", exc)

    def cycle(self) -> CycleReport:
        until = self.safety.paused_until()
        if until is not None:
            logger.info("Pausado por segurança até {}", until)
            return CycleReport(PAUSED)
        if not self.safety.in_active_hours():
            logger.info("Fora do horário ativo, aguardando")
            return CycleReport(INACTIVE)

        try:
            device = self.connect()
            device.screen_on()
            locked = device.is_locked()
        except DeviceError as exc:
            logger.error("Celular indisponível: {}", exc)
            if not self._device_alerted:
                self._alert("fb-autos: celular desconectado", str(exc))
                self._device_alerted = True
            return CycleReport(DEVICE_UNAVAILABLE, errors=[str(exc)])
        self._device_alerted = False
        if locked:
            logger.warning("Tela do celular bloqueada, pulando o ciclo")
            return CycleReport(LOCKED)

        ui = Ui(device, self.safety, self.clock, self.rng)
        report = CycleReport(OK)
        bots = (
            (
                "messenger",
                MessengerBot(device, ui, self.storage, self.safety, self.config, self.clock),
            ),
            ("friends", FriendsBot(device, ui, self.storage, self.safety, self.config, self.clock)),
        )
        for name, bot in bots:
            try:
                setattr(report, name, bot.run_cycle())
            except CheckpointDetected as exc:
                until = self.safety.pause(str(exc))
                self._screenshot(device, "checkpoint")
                self._alert(
                    "fb-autos: verificação do Facebook",
                    f"Tela '{exc}' detectada. Tudo pausado até {until:%d/%m %H:%M}.",
                )
                report.status = CHECKPOINT
                return report
            except Exception as exc:
                logger.exception("Erro na etapa {}", name)
                report.errors.append(f"{name}: {exc}")
                self._screenshot(device, f"erro-{name}")
        return report

    def next_delay(self) -> float:
        return self.rng.uniform(*self.config.cycle_minutes) * 60

    def run(self, max_cycles: int | None = None) -> None:
        count = 0
        while True:
            report = self.cycle()
            logger.info("Ciclo {} terminou: {}", count + 1, report.status)
            count += 1
            if max_cycles is not None and count >= max_cycles:
                return
            self.clock.sleep(self.next_delay())
