"""Tarefa 1: responder automaticamente quem manda mensagem (uma única vez por pessoa)."""

from dataclasses import dataclass, field

from loguru import logger

from fb_autos import adb
from fb_autos import selectors as sel
from fb_autos.clock import Clock
from fb_autos.config import Config
from fb_autos.device import Device
from fb_autos.safety import Safety
from fb_autos.screen import Ui
from fb_autos.storage import Storage
from fb_autos.ui import Node, find_all, find_one, normalize

TYPING_WAIT = (0.5, 1.5)


@dataclass
class MessengerResult:
    replied: list[str] = field(default_factory=list)
    would_reply: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    @property
    def handled(self) -> int:
        return len(self.replied) + len(self.would_reply) + len(self.failed)


class MessengerBot:
    def __init__(
        self,
        device: Device,
        ui: Ui,
        storage: Storage,
        safety: Safety,
        config: Config,
        clock: Clock,
    ):
        self.device = device
        self.ui = ui
        self.storage = storage
        self.safety = safety
        self.config = config
        self.clock = clock

    def run_cycle(self) -> MessengerResult:
        cfg = self.config.messenger
        result = MessengerResult()
        budget = self.safety.remaining_replies()
        if not cfg.enabled or budget <= 0:
            logger.info("Messenger: nada a fazer agora (limite atingido ou desativado)")
            return result

        self.device.start_app(adb.MESSENGER_PKG)
        self.ui.wait()
        self._process(result, budget, is_request=False)

        if cfg.include_message_requests and result.handled < budget and self._open_requests():
            self._process(result, budget, is_request=True)
        return result

    def _open_requests(self) -> bool:
        root = self.ui.dump()
        menu = find_one(root, sel.MENU_BUTTON)
        if menu is None:
            logger.warning("Messenger: botão Menu não encontrado")
            return False
        self.ui.tap(menu)
        self.ui.wait()
        entry = find_one(self.ui.dump(), sel.MESSAGE_REQUESTS_ENTRY)
        if entry is None:
            logger.warning("Messenger: 'Solicitações de mensagem' não encontrado")
            self.device.back()
            return False
        self.ui.tap(entry)
        self.ui.wait()
        return True

    def _process(self, result: MessengerResult, budget: int, is_request: bool) -> None:
        selector = sel.REQUEST_THREAD if is_request else sel.INBOX_THREAD
        pending = self.storage.pending_keys()
        seen: set[str] = set()
        while result.handled < budget:
            root = self.ui.dump()
            row = None
            for candidate in find_all(root, selector):
                name = sel.thread_name(candidate)
                if not name or name in seen:
                    continue
                if is_request or sel.is_unread(candidate) or name in pending:
                    row = (name, candidate)
                    break
            if row is None:
                return
            name, node = row
            seen.add(name)

            if self.storage.has_replied(name):
                result.skipped.append(name)
                continue
            if self.config.dry_run:
                logger.info("Messenger [simulação]: responderia {}", name)
                result.would_reply.append(name)
                continue
            if self._reply(node, name, is_request):
                result.replied.append(name)
            else:
                result.failed.append(name)

    @staticmethod
    def _message_visible(root: Node, message: str) -> bool:
        """A mensagem aparece na conversa (ignorando o próprio campo de digitação)."""
        return any(
            normalize(n.text) == message and not sel.COMPOSER.matches(n) for n in root.iter()
        )

    def _reply(self, row: Node, name: str, is_request: bool) -> bool:
        message = self.config.reply_message
        self.ui.tap(row)
        self.ui.wait()
        root = self.ui.dump()

        if is_request:
            accept = find_one(root, sel.ACCEPT_REQUEST_BUTTON)
            if accept is not None:
                self.ui.tap(accept)
                self.ui.wait()
                root = self.ui.dump()

        sent = False
        composer = find_one(root, sel.COMPOSER)
        if composer is None:
            logger.warning("Messenger: campo de texto não encontrado na conversa com {}", name)
        else:
            self.ui.tap(composer)
            self.device.send_text(message)
            self.ui.wait(TYPING_WAIT)
            send = find_one(self.ui.dump(), sel.SEND_BUTTON)
            if send is None:
                logger.warning("Messenger: botão Enviar não encontrado ({})", name)
            else:
                self.ui.tap(send)
                self.ui.wait()
                sent = self._message_visible(self.ui.dump(), message)

        if sent:
            self.storage.record_reply(name, name, self.clock.now())
            logger.info("Messenger: respondeu {}", name)
        else:
            self.storage.mark_pending(name, name, self.clock.now())
            logger.warning("Messenger: não confirmou o envio para {}, tenta de novo depois", name)

        self.device.back()
        self.ui.wait(self.config.messenger.delay_seconds)
        return sent
