"""SQLite connection helper. Owner: Data & tools."""

import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv("DB_PATH", str(Path(__file__).resolve().parents[3] / "data" / "ruchi.db"))
SCHEMA = Path(__file__).with_name("schema.sql")


def get_conn() -> sqlite3.Connection:
    """Open a connection with foreign keys on and rows as dicts."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create all tables if they don't exist."""
    with get_conn() as conn:
        conn.executescript(SCHEMA.read_text())
