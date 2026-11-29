"""Fase 1: os seletores encontram os elementos certos nas telas salvas em XML."""

import pytest

from fb_autos import selectors as sel
from fb_autos.ui import exists, find_all, parse
from tests.conftest import SCREENS


def screen(name):
    return parse((SCREENS / f"{name}.xml").read_text(encoding="utf-8"))


def test_friend_requests():  # 1.2
    root = screen("friend_requests")
    assert exists(root, sel.FRIEND_REQUESTS_SCREEN)
    buttons = find_all(root, sel.CONFIRM_BUTTON)
    assert len(buttons) == 3
    assert [sel.request_name(b) for b in buttons] == ["Ana Souza", "Bruno Lima", "Carla Dias"]


def test_friend_requests_empty():  # 1.2
    root = screen("friend_requests_empty")
    assert exists(root, sel.FRIEND_REQUESTS_SCREEN)
    assert find_all(root, sel.CONFIRM_BUTTON) == []


def test_request_name_without_name():
    root = parse(
        '<hierarchy><node class="g"><node text="Confirmar" bounds="[0,0][1,1]"/></node></hierarchy>'
    )
    assert sel.request_name(find_all(root, sel.CONFIRM_BUTTON)[0]) is None


def test_inbox_unread():  # 1.3
    root = screen("messenger_inbox")
    assert exists(root, sel.INBOX_SCREEN)
    threads = find_all(root, sel.INBOX_THREAD)
    assert [sel.thread_name(t) for t in threads] == ["Diego Rocha", "Elisa Prado", "Fábio Nunes"]
    unread = [sel.thread_name(t) for t in threads if sel.is_unread(t)]
    assert unread == ["Diego Rocha", "Fábio Nunes"]
    assert exists(root, sel.MENU_BUTTON)


def test_thread():  # 1.4
    root = screen("messenger_thread")
    assert len(find_all(root, sel.COMPOSER)) == 1
    assert len(find_all(root, sel.SEND_BUTTON)) == 1
    assert root.iter() and any(n.text == "Diego Rocha" for n in root.iter())


def test_message_requests():  # 1.5
    root = screen("message_requests")
    rows = find_all(root, sel.REQUEST_THREAD)
    assert [sel.thread_name(r) for r in rows] == ["Gabi Torres", "Hugo Melo"]
    # As solicitações não aparecem como conversas normais na inbox
    inbox = screen("messenger_inbox")
    names = {sel.thread_name(t) for t in find_all(inbox, sel.INBOX_THREAD)}
    assert "Gabi Torres" not in names


def test_thread_name_edge_cases():
    root = parse('<hierarchy><node content-desc="  " clickable="true"/></hierarchy>')
    assert sel.thread_name(root.children[0]) is None


def test_checkpoint_detection():  # 1.6
    assert sel.checkpoint_phrase(screen("checkpoint")) == "Confirme sua identidade"


@pytest.mark.parametrize(
    "name",
    [
        "friend_requests",
        "friend_requests_empty",
        "messenger_inbox",
        "messenger_thread",
        "message_requests",
        "home",
    ],
)
def test_no_checkpoint_false_positive(name):  # 1.6
    assert sel.checkpoint_phrase(screen(name)) is None


def test_all_fixtures_are_valid_xml():
    files = sorted(SCREENS.glob("*.xml"))
    assert len(files) >= 7
    for path in files:
        parse(path.read_text(encoding="utf-8"))
