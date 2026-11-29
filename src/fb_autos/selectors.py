"""Todos os textos e IDs dos botões dos apps (em pt-BR) ficam aqui.

⚠️ PROVISÓRIO: estes seletores foram escritos antes de inspecionar o celular real.
Na Fase 1, rode `python -m fb_autos dump <tela>` em cada tela, compare com este arquivo e
ajuste. Quando o Facebook mudar o layout, este é o único arquivo de código a atualizar.
"""

from fb_autos.ui import Node, Selector

# --- Facebook: solicitações de amizade -------------------------------------
FRIEND_REQUESTS_URL = "https://www.facebook.com/friends/requests"
FRIEND_REQUESTS_SCREEN = Selector(label_contains="Solicitações de amizade")
CONFIRM_BUTTON = Selector(label="Confirmar")
REQUEST_BUTTON_LABELS = frozenset({"Confirmar", "Excluir", "Remover"})
MUTUAL_FRIENDS_MARK = "em comum"

# --- Messenger --------------------------------------------------------------
INBOX_SCREEN = Selector(label="Conversas")
INBOX_THREAD = Selector(desc_contains=", ", clickable=True)
UNREAD_MARK = "não lida"
MENU_BUTTON = Selector(label="Menu")
MESSAGE_REQUESTS_ENTRY = Selector(label="Solicitações de mensagem", clickable=True)
REQUEST_THREAD = Selector(desc_contains="Solicitação de mensagem de ", clickable=True)
REQUEST_THREAD_PREFIX = "Solicitação de mensagem de "
ACCEPT_REQUEST_BUTTON = Selector(label="Aceitar")
COMPOSER = Selector(class_name="android.widget.EditText")
SEND_BUTTON = Selector(label="Enviar")

# --- Login e telas de risco -------------------------------------------------
LOGIN_BUTTON = Selector(label="Entrar")
CHECKPOINT_PHRASES = (
    "Confirme sua identidade",
    "Você está temporariamente bloqueado",
    "Você foi bloqueado temporariamente",
    "Parece que você estava usando esse recurso de forma indevida",
    "Sua conta foi suspensa",
    "Precisamos confirmar que esta conta pertence a você",
)


def is_unread(thread: Node) -> bool:
    return UNREAD_MARK in thread.desc.casefold()


def thread_name(thread: Node) -> str | None:
    """Nome do contato a partir da descrição da linha da conversa ("Nome, mensagem, hora")."""
    desc = thread.desc.strip()
    if desc.startswith(REQUEST_THREAD_PREFIX):
        desc = desc[len(REQUEST_THREAD_PREFIX) :]
    name = desc.split(",", 1)[0].strip()
    return name or None


def request_name(confirm_button: Node) -> str | None:
    """Nome da pessoa dona da solicitação de amizade ao lado do botão "Confirmar"."""
    for level, ancestor in enumerate(confirm_button.ancestors()):
        if level >= 3:
            break
        for node in ancestor.iter():
            text = node.text.strip()
            if (
                text
                and text not in REQUEST_BUTTON_LABELS
                and MUTUAL_FRIENDS_MARK not in text
                and not FRIEND_REQUESTS_SCREEN.matches(node)
            ):
                return text
    return None


def checkpoint_phrase(root: Node) -> str | None:
    """Devolve a frase de bloqueio/verificação se ela aparecer na tela."""
    for node in root.iter():
        for phrase in CHECKPOINT_PHRASES:
            if phrase.casefold() in node.text.casefold():
                return phrase
    return None
