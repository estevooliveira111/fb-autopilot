"""Fase 4: responder mensagens (tarefa 1 do .todo.md)."""

from fb_autos import adb
from fb_autos.messenger import MessengerBot
from fb_autos.storage import REPLY, Storage
from tests.conftest import MESSAGE
from tests.fakes.fake_device import FakeDevice, FakeThread


def make_bot(bot_env, storage, clock, device, **cfg):
    config, safety, ui = bot_env(device, **cfg)
    return MessengerBot(device, ui, storage, safety, config, clock)


def test_lists_unread_only(bot_env, storage, clock):  # 4.1
    d = FakeDevice(threads=["Ana", FakeThread("Bia", unread=False), "Caio"])
    result = make_bot(bot_env, storage, clock, d, dry_run=True).run_cycle()
    assert result.would_reply == ["Ana", "Caio"]


def test_sends_exact_message(bot_env, storage, clock):  # 4.2
    d = FakeDevice(threads=["Ana"])
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.replied == ["Ana"]
    assert d.typed == [MESSAGE]
    assert d.threads["Ana"].messages[-1] == MESSAGE
    assert ("app", adb.MESSENGER_PKG) in d.calls


def test_records_after_send(bot_env, storage, clock):  # 4.2
    d = FakeDevice(threads=["Ana"])
    make_bot(bot_env, storage, clock, d).run_cycle()
    assert storage.has_replied("Ana")
    assert storage.count_total(REPLY) == 1


def test_send_failure_not_recorded_and_retried(bot_env, storage, clock):  # 4.2
    d = FakeDevice(threads=["Ana"])
    d.fail_send = True
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.failed == ["Ana"]
    assert not storage.has_replied("Ana")
    assert storage.pending_keys() == {"Ana"}

    # Próximo ciclo: a conversa já está lida, mas continua pendente e é tentada de novo
    d.fail_send = False
    assert d.threads["Ana"].unread is False
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.replied == ["Ana"]
    assert storage.pending_keys() == set()


def test_no_double_reply(bot_env, storage, clock):  # 4.3
    d = FakeDevice(threads=["Ana"])
    make_bot(bot_env, storage, clock, d).run_cycle()
    d.threads["Ana"].messages.append("Oi de novo")
    d.threads["Ana"].unread = True
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.skipped == ["Ana"]
    assert d.typed == [MESSAGE]


def test_survives_restart(bot_env, tmp_path, clock):  # 4.3
    path = tmp_path / "db.sqlite"
    d = FakeDevice(threads=["Ana"])
    with Storage(path) as s:
        make_bot(bot_env, s, clock, d).run_cycle()
    d.threads["Ana"].unread = True
    with Storage(path) as s:
        result = make_bot(bot_env, s, clock, d).run_cycle()
    assert result.skipped == ["Ana"]
    assert len(d.typed) == 1


def test_message_requests(bot_env, storage, clock):  # 4.4
    d = FakeDevice(threads=["Ana"], message_requests=["Gabi", "Hugo"])
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.replied == ["Ana", "Gabi", "Hugo"]
    assert d.threads["Gabi"].accepted
    assert d.threads["Hugo"].messages[-1] == MESSAGE


def test_message_requests_disabled(bot_env, storage, clock):
    d = FakeDevice(message_requests=["Gabi"])
    result = make_bot(
        bot_env, storage, clock, d, messenger={"include_message_requests": False}
    ).run_cycle()
    assert result.replied == []


def test_hourly_limit(bot_env, storage, clock):  # 4.5
    d = FakeDevice(threads=[f"P{i}" for i in range(5)])
    result = make_bot(bot_env, storage, clock, d, messenger={"max_per_hour": 3}).run_cycle()
    assert len(result.replied) == 3


def test_limit_reached_does_nothing(bot_env, storage, clock):
    d = FakeDevice(threads=["Ana"])
    result = make_bot(bot_env, storage, clock, d, messenger={"max_per_hour": 0}).run_cycle()
    assert result.replied == []
    assert d.calls == []


def test_dry_run_never_types(bot_env, storage, clock):  # 4.5
    d = FakeDevice(threads=["Ana"], message_requests=["Gabi"])
    result = make_bot(bot_env, storage, clock, d, dry_run=True).run_cycle()
    assert result.would_reply == ["Ana", "Gabi"]
    assert d.typed == []
    assert d.clicks == [c for c in d.clicks if c]  # só navegação
    assert storage.count_total(REPLY) == 0


def test_missing_composer_marks_pending(bot_env, storage, clock):
    d = FakeDevice(threads=["Ana"])
    original = d._render_thread
    d._render_thread = lambda frame, name: d._node(frame, "android.widget.TextView", text=name)
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.failed == ["Ana"]
    assert storage.pending_keys() == {"Ana"}
    d._render_thread = original


def test_missing_send_button_marks_pending(bot_env, storage, clock):
    d = FakeDevice(threads=["Ana"])

    def thread_without_send(frame, name):
        d._node(frame, "android.widget.EditText", clickable=True, action=d._focus_composer)

    d._render_thread = thread_without_send
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.failed == ["Ana"]


def test_missing_menu_skips_requests(bot_env, storage, clock):
    d = FakeDevice(message_requests=["Gabi"])
    d._render_inbox = lambda frame: d._node(frame, "android.widget.TextView", text="Conversas")
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.replied == []


def test_missing_requests_entry(bot_env, storage, clock):
    d = FakeDevice(message_requests=["Gabi"])
    original = d.render

    def render():
        if d.screen == "menu":
            d._actions, d._y, d._pkg = {}, 0, adb.MESSENGER_PKG
            return "<hierarchy><node text='Outra coisa' bounds='[0,0][1,1]'/></hierarchy>"
        return original()

    d.render = render
    result = make_bot(bot_env, storage, clock, d).run_cycle()
    assert result.replied == []
    assert ("back",) in d.calls
