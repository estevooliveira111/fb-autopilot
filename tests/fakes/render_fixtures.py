"""Gera as telas XML provisórias em tests/fixtures/screens/.

Na Fase 1 elas devem ser substituídas pelas telas reais capturadas do celular.
Uso: uv run python -m tests.fakes.render_fixtures
"""

from pathlib import Path

from fb_autos import adb
from fb_autos.selectors import FRIEND_REQUESTS_URL
from tests.fakes.fake_device import FakeDevice, FakeThread

OUT = Path(__file__).parents[1] / "fixtures" / "screens"


def build() -> dict[str, str]:
    screens = {}
    d = FakeDevice(friend_requests=["Ana Souza", "Bruno Lima", "Carla Dias"])
    d.open_url(FRIEND_REQUESTS_URL)
    screens["friend_requests"] = d.render()

    d = FakeDevice()
    d.open_url(FRIEND_REQUESTS_URL)
    screens["friend_requests_empty"] = d.render()

    d = FakeDevice(
        threads=["Diego Rocha", FakeThread("Elisa Prado", unread=False), "Fábio Nunes"],
        message_requests=["Gabi Torres", "Hugo Melo"],
    )
    d.start_app(adb.MESSENGER_PKG)
    screens["messenger_inbox"] = d.render()
    d._go("requests")
    screens["message_requests"] = d.render()
    d._go("inbox")
    d._open_thread("Diego Rocha")
    screens["messenger_thread"] = d.render()

    d = FakeDevice()
    d.checkpoint = True
    screens["checkpoint"] = d.render()

    d = FakeDevice()
    screens["home"] = d.render()
    return screens


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, xml in build().items():
        (OUT / f"{name}.xml").write_text(
            "<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>\n" + xml + "\n",
            encoding="utf-8",
        )
        print(OUT / f"{name}.xml")


if __name__ == "__main__":
    main()
