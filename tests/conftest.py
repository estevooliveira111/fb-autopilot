import sys

import pytest


def pytest_collection_modifyitems(config, items):
    """Pula testes marcados para outro sistema operacional."""
    is_macos = sys.platform == "darwin"
    is_linux = sys.platform.startswith("linux")
    for item in items:
        if "macos" in item.keywords and not is_macos:
            item.add_marker(pytest.mark.skip(reason="só roda no macOS"))
        if "ubuntu" in item.keywords and not is_linux:
            item.add_marker(pytest.mark.skip(reason="só roda no Ubuntu"))


import random  # noqa: E402
from datetime import datetime  # noqa: E402
from pathlib import Path  # noqa: E402

from fb_autos.config import Config  # noqa: E402
from fb_autos.safety import Safety  # noqa: E402
from fb_autos.screen import Ui  # noqa: E402
from fb_autos.storage import Storage  # noqa: E402
from tests.fakes.fake_clock import FakeClock  # noqa: E402

MESSAGE = (
    "Uso apenas o Instagram para conversar. Me chama lá no @danieleamaral_bjj "
    "ou clique no link: https://www.instagram.com/danieleamaral_bjj"
)
SCREENS = Path(__file__).parent / "fixtures" / "screens"


def make_config(tmp_path: Path | None = None, **overrides) -> Config:
    data = {"reply_message": MESSAGE}
    for key, value in overrides.items():
        if isinstance(value, dict):
            data.setdefault(key, {}).update(value)
        else:
            data[key] = value
    if tmp_path is not None:
        data.setdefault("db_path", str(tmp_path / "db.sqlite"))
        data.setdefault("log_dir", str(tmp_path / "logs"))
    return Config.model_validate(data)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(datetime(2026, 1, 5, 9, 0, 0))


@pytest.fixture
def storage():
    with Storage(":memory:") as s:
        yield s


@pytest.fixture
def rng() -> random.Random:
    return random.Random(42)


@pytest.fixture
def bot_env(tmp_path, clock, storage, rng):
    """Monta (config, safety, ui) para um FakeDevice."""

    def build(device, **config_overrides):
        config = make_config(tmp_path, **config_overrides)
        safety = Safety(config, storage, clock)
        ui = Ui(device, safety, clock, rng)
        return config, safety, ui

    return build
