"""Logs no terminal e em arquivo rotativo dentro de logs/."""

import sys
from pathlib import Path

from loguru import logger

LOG_FILE = "fb_autos.log"


def setup_logging(log_dir: Path, level: str = "INFO") -> Path:
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / LOG_FILE
    logger.remove()
    logger.add(sys.stderr, level=level)
    logger.add(path, level=level, rotation="1 day", retention="14 days", encoding="utf-8")
    return path
