"""📱 Fase 2.5: conexão real com o celular."""

import pytest

from fb_autos.ui import parse

pytestmark = pytest.mark.device


def test_phone_ok(phone):
    assert phone.is_locked() is False, "Desbloqueie o celular (etapa 0.5)"
    root = parse(phone.dump_xml())
    assert any(True for _ in root.iter())


def test_screenshot(phone, tmp_path):
    path = tmp_path / "tela.png"
    phone.screenshot(path)
    assert path.stat().st_size > 1000
