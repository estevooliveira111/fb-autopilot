import pytest

from fb_autos import adb


@pytest.fixture(scope="session")
def device() -> adb.Device:
    """Garante que há exatamente 1 celular autorizado antes dos testes 📱."""
    try:
        found = adb.devices()
    except adb.AdbError as exc:
        pytest.fail(str(exc))
    ready = [d for d in found if d.state == "device"]
    if len(ready) != 1:
        pytest.fail(f"Esperado 1 celular autorizado, encontrado: {found}")
    return ready[0]


@pytest.fixture(scope="session")
def phone(device):
    """Celular real já conectado pelo uiautomator2."""
    from fb_autos.device import connect

    d = connect(device.serial)
    d.screen_on()
    return d


@pytest.fixture
def live_env(phone, tmp_path):
    """(config, storage, safety, ui, clock) usando o celular real e o relógio do sistema."""
    import random

    from fb_autos.clock import SystemClock
    from fb_autos.safety import Safety
    from fb_autos.screen import Ui
    from fb_autos.storage import Storage
    from tests.conftest import make_config

    def build(**overrides):
        config = make_config(tmp_path, **overrides)
        storage = Storage(config.db_path)
        clock = SystemClock()
        safety = Safety(config, storage, clock)
        ui = Ui(phone, safety, clock, random.Random())
        return config, storage, safety, ui, clock

    return build


def require_env(name: str) -> str:
    import os

    value = os.environ.get(name)
    if not value:
        pytest.skip(f"Defina {name} para rodar este teste (ele age na conta real)")
    return value
