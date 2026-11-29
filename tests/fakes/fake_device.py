"""Celular falso: imita o Facebook e o Messenger e entrega as telas no formato XML real.

Registra cada ação (toques, textos, links) em `calls` para os testes conferirem.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from fb_autos import adb
from fb_autos.device import DeviceError, DeviceUnavailable
from fb_autos.selectors import FRIEND_REQUESTS_URL

ROW_HEIGHT = 100
WIDTH = 1080


@dataclass
class FakeThread:
    name: str
    unread: bool = True
    messages: list[str] = field(default_factory=lambda: ["Oi, tudo bem?"])
    is_request: bool = False
    accepted: bool = False


class FakeDevice:
    def __init__(
        self,
        friend_requests: list[str] | None = None,
        threads: list[FakeThread | str] | None = None,
        message_requests: list[str] | None = None,
        page_size: int = 5,
    ):
        self.friend_requests = list(friend_requests or [])
        self.accepted_friends: list[str] = []
        self.threads: dict[str, FakeThread] = {}
        for t in threads or []:
            thread = FakeThread(t) if isinstance(t, str) else t
            self.threads[thread.name] = thread
        for name in message_requests or []:
            self.threads[name] = FakeThread(name, is_request=True)
        self.page_size = page_size

        self.screen: str | tuple[str, str] = "home"
        self._previous: str | tuple[str, str] = "home"
        self.offset = 0
        self.composer_focused = False
        self.composer_text = ""

        self.connected = True
        self.locked = False
        self.checkpoint = False
        self.fail_send = False
        self.errors: dict[str, Exception] = {}
        self.calls: list[tuple] = []
        self._actions: dict[tuple[int, int], callable] = {}

    # --- helpers --------------------------------------------------------
    def _guard(self, method: str) -> None:
        if not self.connected:
            raise DeviceUnavailable("celular falso desconectado")
        if method in self.errors:
            raise self.errors[method]

    @property
    def clicks(self) -> list[tuple]:
        return [c for c in self.calls if c[0] == "click"]

    @property
    def typed(self) -> list[str]:
        return [c[1] for c in self.calls if c[0] == "text"]

    # --- interface Device ----------------------------------------------
    def dump_xml(self) -> str:
        self._guard("dump_xml")
        return self.render()

    def click(self, x: int, y: int) -> None:
        self._guard("click")
        self.calls.append(("click", x, y))
        action = self._actions.get((x, y))
        if action is not None:
            action()

    def send_text(self, text: str) -> None:
        self._guard("send_text")
        self.calls.append(("text", text))
        if self.composer_focused:
            self.composer_text = text

    def swipe_up(self) -> None:
        self._guard("swipe_up")
        self.calls.append(("swipe",))
        self.offset = min(self.offset + 3, max(0, len(self.friend_requests) - 1))

    def back(self) -> None:
        self._guard("back")
        self.calls.append(("back",))
        self.composer_focused = False
        if isinstance(self.screen, tuple):
            self.screen = self._previous
        elif self.screen in ("requests", "menu"):
            self.screen = "inbox"
        else:
            self.screen = "home"

    def open_url(self, url: str) -> None:
        self._guard("open_url")
        self.calls.append(("url", url))
        if url == FRIEND_REQUESTS_URL:
            self.screen = "friend_requests"
            self.offset = 0

    def start_app(self, package: str) -> None:
        self._guard("start_app")
        self.calls.append(("app", package))
        self.screen = "inbox" if package == adb.MESSENGER_PKG else "home"

    def screen_on(self) -> None:
        self._guard("screen_on")
        self.calls.append(("screen_on",))

    def is_locked(self) -> bool:
        self._guard("is_locked")
        return self.locked

    def screenshot(self, path: Path) -> None:
        self._guard("screenshot")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fake-png")
        self.calls.append(("screenshot", str(path)))

    # --- ações dos botões ----------------------------------------------
    def _accept_friend(self, name: str) -> None:
        self.friend_requests.remove(name)
        self.accepted_friends.append(name)

    def _open_thread(self, name: str) -> None:
        self._previous = self.screen
        self.screen = ("thread", name)
        self.threads[name].unread = False

    def _accept_request(self, name: str) -> None:
        self.threads[name].accepted = True

    def _focus_composer(self) -> None:
        self.composer_focused = True

    def _send(self) -> None:
        if self.fail_send or not self.composer_text:
            return
        _, name = self.screen
        self.threads[name].messages.append(self.composer_text)
        self.composer_text = ""

    def _go(self, screen: str) -> None:
        self.screen = screen

    # --- desenho das telas ---------------------------------------------
    def render(self) -> str:
        self._actions = {}
        self._y = 0
        package = adb.MESSENGER_PKG if self.screen != "home" else adb.FACEBOOK_PKG
        if self.screen == "friend_requests":
            package = adb.FACEBOOK_PKG
        self._pkg = package
        root = ET.Element("hierarchy", {"rotation": "0"})
        frame = self._node(root, "android.widget.FrameLayout")

        if self.checkpoint:
            self._node(frame, "android.widget.TextView", text="Confirme sua identidade")
        elif self.screen == "home":
            self._node(frame, "android.widget.TextView", text="Feed")
            self._node(frame, "android.widget.Button", desc="Amigos", clickable=True)
        elif self.screen == "friend_requests":
            self._render_friend_requests(frame)
        elif self.screen == "inbox":
            self._render_inbox(frame)
        elif self.screen == "menu":
            self._node(
                frame,
                "android.widget.TextView",
                text="Solicitações de mensagem",
                clickable=True,
                action=lambda: self._go("requests"),
            )
        elif self.screen == "requests":
            self._render_requests(frame)
        else:
            self._render_thread(frame, self.screen[1])

        ET.indent(root)
        return ET.tostring(root, encoding="unicode")

    def _node(self, parent, cls, *, text="", desc="", clickable=False, action=None):
        top = self._y
        self._y += ROW_HEIGHT
        attrs = {
            "index": str(len(parent)),
            "text": text,
            "resource-id": "",
            "class": cls,
            "package": self._pkg,
            "content-desc": desc,
            "clickable": "true" if clickable else "false",
            "bounds": f"[0,{top}][{WIDTH},{top + ROW_HEIGHT}]",
        }
        element = ET.SubElement(parent, "node", attrs)
        if action is not None:
            self._actions[(WIDTH // 2, top + ROW_HEIGHT // 2)] = action
        return element

    def _render_friend_requests(self, frame) -> None:
        self._node(frame, "android.widget.TextView", text="Solicitações de amizade")
        visible = self.friend_requests[self.offset : self.offset + self.page_size]
        for name in visible:
            item = self._node(frame, "android.view.ViewGroup")
            self._node(item, "android.widget.TextView", text=name)
            self._node(item, "android.widget.TextView", text="3 amigos em comum")
            self._node(
                item,
                "android.widget.Button",
                text="Confirmar",
                clickable=True,
                action=lambda n=name: self._accept_friend(n),
            )
            self._node(item, "android.widget.Button", text="Excluir", clickable=True)

    def _render_inbox(self, frame) -> None:
        self._node(frame, "android.widget.TextView", text="Conversas")
        self._node(
            frame,
            "android.widget.Button",
            desc="Menu",
            clickable=True,
            action=lambda: self._go("menu"),
        )
        for thread in self.threads.values():
            if thread.is_request and not thread.accepted:
                continue
            state = "mensagem não lida, " if thread.unread else ""
            self._node(
                frame,
                "android.view.ViewGroup",
                desc=f"{thread.name}, {state}{thread.messages[-1]}, 10:30",
                clickable=True,
                action=lambda n=thread.name: self._open_thread(n),
            )

    def _render_requests(self, frame) -> None:
        self._node(frame, "android.widget.TextView", text="Solicitações de mensagem")
        for thread in self.threads.values():
            if thread.is_request and not thread.accepted:
                self._node(
                    frame,
                    "android.view.ViewGroup",
                    desc=f"Solicitação de mensagem de {thread.name}, {thread.messages[-1]}",
                    clickable=True,
                    action=lambda n=thread.name: self._open_thread(n),
                )

    def _render_thread(self, frame, name: str) -> None:
        thread = self.threads[name]
        self._node(frame, "android.widget.TextView", text=name)
        for message in thread.messages:
            self._node(frame, "android.widget.TextView", text=message)
        if thread.is_request and not thread.accepted:
            self._node(
                frame,
                "android.widget.Button",
                text="Aceitar",
                clickable=True,
                action=lambda: self._accept_request(name),
            )
            return
        self._node(
            frame,
            "android.widget.EditText",
            text=self.composer_text or "Mensagem",
            clickable=True,
            action=self._focus_composer,
        )
        self._node(frame, "android.widget.Button", desc="Enviar", clickable=True, action=self._send)


__all__ = ["DeviceError", "FakeDevice", "FakeThread"]
