"""Inicia o robô: `python -m fb_autos`.

Lê o config.yaml da pasta do projeto (ou do caminho em FB_AUTOS_CONFIG) e roda para sempre.
"""

import os
import random
import sys
from pathlib import Path

from loguru import logger

from fb_autos import device, platform
from fb_autos.alerts import Alerter
from fb_autos.clock import SystemClock
from fb_autos.config import ConfigError, load_config
from fb_autos.logging_setup import setup_logging
from fb_autos.scheduler import Scheduler
from fb_autos.storage import Storage

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config.yaml"


def main() -> int:
    config_path = Path(os.environ.get("FB_AUTOS_CONFIG", DEFAULT_CONFIG))
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(exc, file=sys.stderr)
        return 2

    setup_logging(config.log_dir)
    try:
        os_name = platform.current()
    except platform.UnsupportedPlatform as exc:
        logger.error(str(exc))
        return 2

    logger.info("fb-autos iniciando no {} (simulação: {})", os_name, config.dry_run)
    with Storage(config.db_path) as storage:
        scheduler = Scheduler(
            config=config,
            storage=storage,
            connect=lambda: device.connect(config.device_serial),
            clock=SystemClock(),
            rng=random.Random(),
            alerter=Alerter(config.alerts, os_name),
        )
        try:
            scheduler.run()
        except KeyboardInterrupt:
            logger.info("Encerrado pelo usuário")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
