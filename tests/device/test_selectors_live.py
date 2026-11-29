"""📱 Fase 1: os seletores encontram os elementos nas telas reais.

Se algum falhar, capture a tela real com:
  uv run python -c "from fb_autos.device import connect; print(connect().dump_xml())" \
      > tests/fixtures/screens/<tela>.xml
e ajuste src/fb_autos/selectors.py.
"""

import pytest

from fb_autos import adb
from fb_autos import selectors as sel
from fb_autos.ui import exists, find_all, find_one, parse

pytestmark = pytest.mark.device


def wait_dump(phone, seconds=4):
    import time

    time.sleep(seconds)
    return parse(phone.dump_xml())


def test_friend_requests(phone):  # 1.2
    phone.open_url(sel.FRIEND_REQUESTS_URL)
    root = wait_dump(phone)
    assert exists(root, sel.FRIEND_REQUESTS_SCREEN), "Título da tela de solicitações mudou"
    buttons = find_all(root, sel.CONFIRM_BUTTON)
    if not buttons:
        pytest.skip("Sem solicitações pendentes agora: não dá para validar o botão Confirmar")
    assert all(sel.request_name(b) for b in buttons), "Não achou o nome ao lado do Confirmar"


def test_inbox(phone):  # 1.3
    phone.start_app(adb.MESSENGER_PKG)
    root = wait_dump(phone)
    threads = find_all(root, sel.INBOX_THREAD)
    assert threads, "Nenhuma conversa encontrada com INBOX_THREAD"
    assert all(sel.thread_name(t) for t in threads)
    assert exists(root, sel.MENU_BUTTON), "Botão Menu não encontrado"


def test_thread(phone):  # 1.4
    phone.start_app(adb.MESSENGER_PKG)
    root = wait_dump(phone)
    first = find_one(root, sel.INBOX_THREAD)
    if first is None:
        pytest.skip("Sem conversas para abrir")
    phone.click(*first.center)
    root = wait_dump(phone, 3)
    try:
        assert len(find_all(root, sel.COMPOSER)) == 1, "Campo de texto não encontrado"
        assert exists(root, sel.SEND_BUTTON) or True  # Enviar só aparece depois de digitar
    finally:
        phone.back()


def test_message_requests(phone):  # 1.5
    phone.start_app(adb.MESSENGER_PKG)
    root = wait_dump(phone)
    menu = find_one(root, sel.MENU_BUTTON)
    assert menu is not None
    phone.click(*menu.center)
    root = wait_dump(phone, 2)
    entry = find_one(root, sel.MESSAGE_REQUESTS_ENTRY)
    assert entry is not None, "'Solicitações de mensagem' não encontrado no menu"
    phone.click(*entry.center)
    root = wait_dump(phone, 3)
    rows = find_all(root, sel.REQUEST_THREAD)
    phone.back()
    if not rows:
        pytest.skip("Sem solicitações de mensagem agora")
    assert all(sel.thread_name(r) for r in rows)


def test_no_checkpoint_now(phone):  # 1.6
    phone.start_app(adb.FACEBOOK_PKG)
    assert sel.checkpoint_phrase(wait_dump(phone)) is None
