"""SQLite connection helper. Owner: Data & tools."""

import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv("DB_PATH", str(Path(__file__).resolve().parents[3] / "data" / "ruchi.db"))
SCHEMA = Path(__file__).with_name("schema.sql")


def get_conn() -> sqlite3.Connection:
    """Open a connection with foreign keys on and rows as dicts."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create all tables if they don't exist and apply safe column migrations."""
    with get_conn() as conn:
        conn.executescript(SCHEMA.read_text())
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(messages)").fetchall()}
        migrations = {
            "wamid": "ALTER TABLE messages ADD COLUMN wamid TEXT",
            "status": "ALTER TABLE messages ADD COLUMN status TEXT",
            "error_code": "ALTER TABLE messages ADD COLUMN error_code INTEGER",
            "error_message": "ALTER TABLE messages ADD COLUMN error_message TEXT",
        }
        for col, ddl in migrations.items():
            if col not in cols:
                conn.execute(ddl)
