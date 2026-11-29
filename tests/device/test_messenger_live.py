"""📱 Fase 4.6: resposta real. Mande antes uma mensagem de uma conta amiga e de uma não amiga
e defina FB_AUTOS_LIVE_MESSENGER="Nome Amigo,Nome Nao Amigo"."""

import pytest

from fb_autos.messenger import MessengerBot
from tests.device.conftest import require_env

pytestmark = pytest.mark.device


def test_replies_once_to_each(phone, live_env):
    names = [n.strip() for n in require_env("FB_AUTOS_LIVE_MESSENGER").split(",")]
    config, storage, safety, ui, clock = live_env()
    first = MessengerBot(phone, ui, storage, safety, config, clock).run_cycle()
    for name in names:
        assert storage.has_replied(name), f"{name} não recebeu resposta: {first}"
    second = MessengerBot(phone, ui, storage, safety, config, clock).run_cycle()
    assert not set(second.replied) & set(names), "Respondeu a mesma pessoa duas vezes"
