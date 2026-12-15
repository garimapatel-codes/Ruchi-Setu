"""Remember which Telegram chat belongs to which phone number."""

from datetime import UTC, datetime

from app.db import get_conn


def phone_for_chat(chat_id: int) -> str | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT phone FROM telegram_links WHERE chat_id = ?", (chat_id,)
        ).fetchone()
    return row["phone"] if row else None


def chat_for_phone(phone: str) -> int | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT chat_id FROM telegram_links WHERE phone = ?", (phone,)
        ).fetchone()
    return row["chat_id"] if row else None


def link(chat_id: int, phone: str) -> None:
    """Link this chat to this phone; any older link of either one is replaced."""
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with get_conn() as conn:
        conn.execute("DELETE FROM telegram_links WHERE chat_id = ? OR phone = ?", (chat_id, phone))
        conn.execute(
            "INSERT INTO telegram_links (chat_id, phone, linked_at) VALUES (?, ?, ?)",
            (chat_id, phone, now),
        )


def unlink(chat_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM telegram_links WHERE chat_id = ?", (chat_id,))
