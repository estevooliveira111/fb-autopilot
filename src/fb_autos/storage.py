"""Banco SQLite: quem já recebeu resposta, quem foi aceito e contadores de ações."""

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

ACCEPT = "accept"
REPLY = "reply"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS replied (
    key TEXT PRIMARY KEY, name TEXT NOT NULL, replied_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pending_reply (
    key TEXT PRIMARY KEY, name TEXT NOT NULL, since TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, name TEXT, at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_kind_at ON events(kind, at);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""


def _ts(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


def start_of_day(moment: datetime) -> datetime:
    return moment.replace(hour=0, minute=0, second=0, microsecond=0)


class Storage:
    def __init__(self, path: Path | str = ":memory:"):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.executescript(_SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "Storage":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # --- amizades -------------------------------------------------------
    def record_accept(self, name: str, at: datetime) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO events(kind, name, at) VALUES (?, ?, ?)", (ACCEPT, name, _ts(at))
            )

    # --- mensagens ------------------------------------------------------
    def has_replied(self, key: str) -> bool:
        row = self.conn.execute("SELECT 1 FROM replied WHERE key = ?", (key,)).fetchone()
        return row is not None

    def record_reply(self, key: str, name: str, at: datetime) -> bool:
        """Grava a resposta. Devolve False se essa conversa já tinha sido respondida."""
        with self.conn:
            cur = self.conn.execute(
                "INSERT OR IGNORE INTO replied(key, name, replied_at) VALUES (?, ?, ?)",
                (key, name, _ts(at)),
            )
            self.conn.execute("DELETE FROM pending_reply WHERE key = ?", (key,))
            if cur.rowcount == 0:
                return False
            self.conn.execute(
                "INSERT INTO events(kind, name, at) VALUES (?, ?, ?)", (REPLY, name, _ts(at))
            )
        return True

    def mark_pending(self, key: str, name: str, at: datetime) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT OR IGNORE INTO pending_reply(key, name, since) VALUES (?, ?, ?)",
                (key, name, _ts(at)),
            )

    def pending_keys(self) -> set[str]:
        return {r[0] for r in self.conn.execute("SELECT key FROM pending_reply")}

    # --- contadores -----------------------------------------------------
    def count_events(self, kind: str, since: datetime) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) FROM events WHERE kind = ? AND at > ?", (kind, _ts(since))
        ).fetchone()
        return row[0]

    def count_total(self, kind: str) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM events WHERE kind = ?", (kind,)).fetchone()[
            0
        ]

    # --- meta -----------------------------------------------------------
    def get_meta(self, key: str) -> str | None:
        row = self.conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row[0] if row else None

    def set_meta(self, key: str, value: str) -> None:
        with self.conn:
            self.conn.execute(
                "INSERT INTO meta(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, value),
            )

    def delete_meta(self, key: str) -> None:
        with self.conn:
            self.conn.execute("DELETE FROM meta WHERE key = ?", (key,))

    # --- resumo ---------------------------------------------------------
    def stats(self, now: datetime) -> dict[str, int | str | None]:
        hour_ago = now - timedelta(hours=1)
        day = start_of_day(now) - timedelta(seconds=1)
        return {
            "aceitos_ultima_hora": self.count_events(ACCEPT, hour_ago),
            "aceitos_hoje": self.count_events(ACCEPT, day),
            "aceitos_total": self.count_total(ACCEPT),
            "respondidos_ultima_hora": self.count_events(REPLY, hour_ago),
            "respondidos_hoje": self.count_events(REPLY, day),
            "respondidos_total": self.count_total(REPLY),
            "respostas_pendentes": len(self.pending_keys()),
            "pausado_ate": self.get_meta("paused_until"),
        }
