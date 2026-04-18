from __future__ import annotations

import sqlite3
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS esp_devices (
    device_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    firmware_version TEXT DEFAULT '',
    ip_address TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'offline',
    last_seen TEXT,
    last_rssi INTEGER,
    meta_json TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS ir_captures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL UNIQUE,
    device_id TEXT NOT NULL,
    status TEXT NOT NULL,
    protocol TEXT NOT NULL DEFAULT 'raw',
    carrier_khz INTEGER DEFAULT 38,
    nec_address INTEGER,
    nec_command INTEGER,
    pulses_json TEXT,
    sample_count INTEGER DEFAULT 0,
    summary TEXT DEFAULT '',
    failure_reason TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY(device_id) REFERENCES esp_devices(device_id)
);

CREATE TABLE IF NOT EXISTS commands (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    capture_id INTEGER NOT NULL,
    device_type TEXT NOT NULL,
    name TEXT NOT NULL,
    slot_key TEXT DEFAULT '',
    protocol TEXT NOT NULL DEFAULT 'raw',
    nec_address INTEGER,
    nec_command INTEGER,
    repeat_count INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    UNIQUE(device_type, name),
    FOREIGN KEY(capture_id) REFERENCES ir_captures(id)
);

CREATE TABLE IF NOT EXISTS execution_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL,
    command_id INTEGER,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    source TEXT NOT NULL,
    details TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY(device_id) REFERENCES esp_devices(device_id),
    FOREIGN KEY(command_id) REFERENCES commands(id)
);

CREATE TABLE IF NOT EXISTS client_whitelist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL,
    ip_address TEXT DEFAULT '',
    token TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ir_captures_device ON ir_captures(device_id);
CREATE INDEX IF NOT EXISTS idx_commands_device_type ON commands(device_type);
CREATE INDEX IF NOT EXISTS idx_logs_device ON execution_logs(device_id);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    _ensure_columns(
        conn,
        "ir_captures",
        {
            "protocol": "TEXT NOT NULL DEFAULT 'raw'",
            "nec_address": "INTEGER",
            "nec_command": "INTEGER",
        },
    )
    _ensure_columns(
        conn,
        "commands",
        {
            "protocol": "TEXT NOT NULL DEFAULT 'raw'",
            "nec_address": "INTEGER",
            "nec_command": "INTEGER",
        },
    )
    conn.commit()


def _ensure_columns(conn: sqlite3.Connection, table: str, columns: dict[str, str]) -> None:
    existing_rows = conn.execute("PRAGMA table_info(%s)" % table).fetchall()
    existing = {row["name"] for row in existing_rows}
    for name, definition in columns.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
