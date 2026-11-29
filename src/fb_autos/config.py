"""Carrega e valida o config.yaml."""

import os
from datetime import time
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveFloat,
    ValidationError,
    field_validator,
    model_validator,
)


class ConfigError(ValueError):
    """config.yaml ausente ou inválido."""


def _check_bounds(value: tuple[float, float]) -> tuple[float, float]:
    low, high = value
    if low < 0 or high < low:
        raise ValueError(
            f"intervalo inválido {list(value)}: use [mínimo, máximo] com 0 ≤ mín ≤ máx"
        )
    return value


Bounds = Annotated[tuple[float, float], AfterValidator(_check_bounds)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FriendsConfig(_Strict):
    enabled: bool = True
    max_per_cycle: NonNegativeInt = 10
    max_per_hour: NonNegativeInt = 30
    max_per_day: NonNegativeInt = 150
    delay_seconds: Bounds = (15, 45)


class MessengerConfig(_Strict):
    enabled: bool = True
    include_message_requests: bool = True
    max_per_hour: NonNegativeInt = 40
    delay_seconds: Bounds = (10, 30)


class AlertsConfig(_Strict):
    local_notifications: bool = True
    telegram_token: str | None = None
    telegram_chat_id: str | None = None


class Config(_Strict):
    reply_message: str
    cycle_minutes: Bounds = (5, 10)
    friends: FriendsConfig = Field(default_factory=FriendsConfig)
    messenger: MessengerConfig = Field(default_factory=MessengerConfig)
    active_hours: tuple[time, time] = (time(7, 0), time(23, 0))
    dry_run: bool = False
    checkpoint_pause_hours: PositiveFloat = 24
    device_serial: str | None = None
    db_path: Path = Path("data/fb_autos.db")
    log_dir: Path = Path("logs")
    alerts: AlertsConfig = Field(default_factory=AlertsConfig)

    @field_validator("reply_message")
    @classmethod
    def _message_not_empty(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("reply_message não pode ser vazia")
        return value

    @model_validator(mode="after")
    def _check_hours(self) -> "Config":
        start, end = self.active_hours
        if start >= end:
            raise ValueError("active_hours: o início precisa ser antes do fim")
        if self.cycle_minutes[1] <= 0:
            raise ValueError("cycle_minutes: o máximo precisa ser maior que zero")
        return self


def load_config(path: Path) -> Config:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"Arquivo de configuração não encontrado: {path}")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path} não é um YAML válido: {exc}") from exc

    alerts = data.setdefault("alerts", {}) or {}
    data["alerts"] = alerts
    alerts.setdefault("telegram_token", os.environ.get("TELEGRAM_TOKEN"))
    alerts.setdefault("telegram_chat_id", os.environ.get("TELEGRAM_CHAT_ID"))

    try:
        config = Config.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(str(p) for p in err['loc']) or 'config'}: {err['msg']}"
            for err in exc.errors()
        )
        raise ConfigError(f"Configuração inválida em {path}: {problems}") from exc

    base = path.parent
    if not config.db_path.is_absolute():
        config.db_path = base / config.db_path
    if not config.log_dir.is_absolute():
        config.log_dir = base / config.log_dir
    return config
