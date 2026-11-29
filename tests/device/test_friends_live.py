"""📱 Fase 3: aceitar amizades no celular real."""

import pytest

from fb_autos.friends import FriendsBot
from fb_autos.storage import ACCEPT
from tests.device.conftest import require_env

pytestmark = pytest.mark.device


def test_dry_run(phone, live_env):  # 3.4
    config, storage, safety, ui, clock = live_env(dry_run=True)
    result = FriendsBot(phone, ui, storage, safety, config, clock).run_cycle()
    assert result.screen_ok
    assert result.accepted == []
    assert storage.count_total(ACCEPT) == 0


def test_accept_three(phone, live_env):  # 3.5 — aceita pessoas de verdade!
    require_env("FB_AUTOS_LIVE_ACCEPT")
    config, storage, safety, ui, clock = live_env(friends={"max_per_cycle": 3})
    result = FriendsBot(phone, ui, storage, safety, config, clock).run_cycle()
    assert len(result.accepted) == 3
    assert storage.count_total(ACCEPT) == 3
