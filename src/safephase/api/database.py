"""Thread-safe SQLite persistence for events, hardware commands and status."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(self.path, check_same_thread=False)
        self._connection.row_factory = sqlite3.Row
        with self._lock:
            self._connection.execute("PRAGMA journal_mode=WAL")
            self._connection.executescript("""
                CREATE TABLE IF NOT EXISTS risk_events (
                    event_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    video_time_s REAL NOT NULL,
                    risk_level TEXT NOT NULL,
                    conflict_zone_id TEXT NOT NULL,
                    timestamp_utc TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_risk_events_time ON risk_events(timestamp_utc DESC);
                CREATE TABLE IF NOT EXISTS device_commands (
                    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT,
                    event_id TEXT,
                    state TEXT NOT NULL,
                    status TEXT NOT NULL,
                    sent_at TEXT NOT NULL,
                    acknowledgement_json TEXT,
                    error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_commands_time ON device_commands(sent_at DESC);
                CREATE TABLE IF NOT EXISTS system_status (
                    key TEXT PRIMARY KEY,
                    updated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
            """)
            self._connection.commit()

    def save_event(self, event: dict[str, Any]) -> None:
        with self._lock:
            self._connection.execute("""INSERT OR IGNORE INTO risk_events
                (event_id,session_id,source_id,video_time_s,risk_level,conflict_zone_id,timestamp_utc,payload_json)
                VALUES (?,?,?,?,?,?,?,?)""", (
                event["event_id"], event["session_id"], event["source_id"], float(event["video_time_s"]),
                event["risk_level"], event["conflict_zone_id"], event["timestamp_utc"],
                json.dumps(event, separators=(",", ":")),
            ))
            self._connection.commit()

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._connection.execute("SELECT payload_json FROM risk_events WHERE event_id=?", (event_id,)).fetchone()
        return json.loads(row["payload_json"]) if row else None

    def list_events(self, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT payload_json FROM risk_events ORDER BY timestamp_utc DESC,rowid DESC LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
        return [json.loads(row["payload_json"]) for row in rows]

    def event_count(self) -> int:
        with self._lock:
            return int(self._connection.execute("SELECT COUNT(*) FROM risk_events").fetchone()[0])

    def record_command(self, state: str, status: str, event_id: str | None = None,
                       message_id: str | None = None, acknowledgement: dict[str, Any] | None = None,
                       error: str | None = None) -> None:
        with self._lock:
            self._connection.execute("""INSERT INTO device_commands
                (message_id,event_id,state,status,sent_at,acknowledgement_json,error) VALUES (?,?,?,?,?,?,?)""", (
                message_id, event_id, state, status, utc_now(),
                json.dumps(acknowledgement, separators=(",", ":")) if acknowledgement else None, error,
            ))
            self._connection.commit()

    def list_commands(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._connection.execute("SELECT * FROM device_commands ORDER BY row_id DESC LIMIT ?", (limit,)).fetchall()
        return [{**dict(row), "acknowledgement": json.loads(row["acknowledgement_json"])
                 if row["acknowledgement_json"] else None} for row in rows]

    def save_status(self, key: str, payload: dict[str, Any]) -> None:
        with self._lock:
            self._connection.execute("""INSERT INTO system_status(key,updated_at,payload_json) VALUES(?,?,?)
                ON CONFLICT(key) DO UPDATE SET updated_at=excluded.updated_at,payload_json=excluded.payload_json""",
                (key, utc_now(), json.dumps(payload, separators=(",", ":"))))
            self._connection.commit()

    def get_status(self, key: str = "processing") -> dict[str, Any] | None:
        with self._lock:
            row = self._connection.execute("SELECT updated_at,payload_json FROM system_status WHERE key=?", (key,)).fetchone()
        return {"updated_at": row["updated_at"], **json.loads(row["payload_json"])} if row else None

    def close(self) -> None:
        with self._lock:
            self._connection.close()
