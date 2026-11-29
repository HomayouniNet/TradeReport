"""SQLite ledger. One row per symbol, report date, market, model, and prompt version."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

UTC = timezone.utc

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals (
  id INTEGER PRIMARY KEY,
  symbol TEXT NOT NULL,
  report_date TEXT NOT NULL,
  market TEXT NOT NULL,
  model TEXT NOT NULL,
  prompt_version TEXT NOT NULL,
  prompt_hash TEXT NOT NULL,
  packet_json TEXT NOT NULL,
  raw_response TEXT,
  signal_json TEXT,
  status TEXT NOT NULL,
  reject_reason TEXT,
  action TEXT,
  entry_type TEXT,
  entry REAL,
  stop REAL,
  take_profit REAL,
  horizon_hours INTEGER,
  signaled_at TEXT NOT NULL,
  session_close_at TEXT NOT NULL,
  deadline_at TEXT,
  fill_price REAL,
  fill_at TEXT,
  exit_price REAL,
  exit_at TEXT,
  r_price REAL,
  r_net REAL,
  fee_r REAL,
  funding_r REAL,
  funding_note TEXT,
  leverage REAL,
  score_version TEXT NOT NULL,
  last_checked_at TEXT,
  UNIQUE(symbol, report_date, market, model, prompt_version)
);

CREATE TABLE IF NOT EXISTS checks (
  id INTEGER PRIMARY KEY,
  signal_id INTEGER NOT NULL,
  checked_at TEXT NOT NULL,
  status TEXT NOT NULL,
  note TEXT,
  FOREIGN KEY(signal_id) REFERENCES signals(id)
);
"""


def iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    def has_signal(self, symbol: str, report_date: str, market: str, model: str, prompt_version: str) -> bool:
        row = self.conn.execute(
            """
            SELECT 1 FROM signals
            WHERE symbol=? AND report_date=? AND market=? AND model=? AND prompt_version=?
            """,
            (symbol, report_date, market, model, prompt_version),
        ).fetchone()
        return row is not None

    def insert_signal(self, row: dict) -> int:
        columns = list(row)
        placeholders = ",".join("?" for _ in columns)
        names = ",".join(columns)
        cur = self.conn.execute(
            f"INSERT INTO signals ({names}) VALUES ({placeholders})",
            [row[name] for name in columns],
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def active_signals(self) -> list[sqlite3.Row]:
        return list(
            self.conn.execute(
                "SELECT * FROM signals WHERE status IN ('pending', 'open') ORDER BY id"
            )
        )

    def update_signal(self, signal_id: int, fields: dict) -> None:
        assignments = ", ".join(f"{name}=?" for name in fields)
        self.conn.execute(
            f"UPDATE signals SET {assignments} WHERE id=?",
            [*fields.values(), signal_id],
        )
        self.conn.commit()

    def add_check(self, signal_id: int, checked_at: str, status: str, note: str) -> None:
        self.conn.execute(
            "INSERT INTO checks (signal_id, checked_at, status, note) VALUES (?, ?, ?, ?)",
            (signal_id, checked_at, status, note),
        )
        self.conn.commit()

    def all_signals(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT * FROM signals ORDER BY id"))
