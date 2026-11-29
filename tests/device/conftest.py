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
