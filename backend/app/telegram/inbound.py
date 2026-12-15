"""Turn one Telegram update into a small, flat object the bot can act on."""

from datetime import UTC, datetime

from pydantic import BaseModel


class TelegramUpdate(BaseModel):
    update_id: int
    chat_id: int
    user_id: int | None = None
    kind: str  # text | command | voice | photo | contact | button | other
    text: str | None = None
    command: str | None = None  # 'start', 'help', 'unlink' (no slash)
    file_id: str | None = None
    contact_phone: str | None = None
    contact_user_id: int | None = None
    contact_name: str | None = None
    callback_id: str | None = None
    button_data: str | None = None
    received_at: str


def _when(ts) -> str:
    try:
        return datetime.fromtimestamp(int(ts), tz=UTC).isoformat()
    except (TypeError, ValueError):
        return datetime.now(UTC).isoformat()


def parse_update(update: dict) -> TelegramUpdate | None:
    """Return None for anything the bot ignores (edits, groups, channels, stickers...)."""
    if not isinstance(update, dict) or not isinstance(update.get("update_id"), int):
        return None
    update_id = update["update_id"]

    callback = update.get("callback_query")
    if isinstance(callback, dict):
        message = callback.get("message") or {}
        chat = message.get("chat") or {}
        if chat.get("type") != "private" or not isinstance(chat.get("id"), int):
            return None
        return TelegramUpdate(
            update_id=update_id,
            chat_id=chat["id"],
            user_id=(callback.get("from") or {}).get("id"),
            kind="button",
            callback_id=str(callback.get("id") or ""),
            button_data=callback.get("data"),
            received_at=datetime.now(UTC).isoformat(),
        )

    message = update.get("message")
    if not isinstance(message, dict):
        return None
    chat = message.get("chat") or {}
    if chat.get("type") != "private" or not isinstance(chat.get("id"), int):
        return None  # only one-to-one chats with the bot

    base = {
        "update_id": update_id,
        "chat_id": chat["id"],
        "user_id": (message.get("from") or {}).get("id"),
        "received_at": _when(message.get("date")),
    }

    if isinstance(message.get("contact"), dict):
        contact = message["contact"]
        name = " ".join(p for p in (contact.get("first_name"), contact.get("last_name")) if p)
        return TelegramUpdate(
            **base,
            kind="contact",
            contact_phone=contact.get("phone_number"),
            contact_user_id=contact.get("user_id"),
            contact_name=name or None,
        )

    if isinstance(message.get("voice"), dict):
        return TelegramUpdate(**base, kind="voice", file_id=message["voice"].get("file_id"))

    if isinstance(message.get("photo"), list) and message["photo"]:
        biggest = max(message["photo"], key=lambda p: p.get("file_size") or 0)
        return TelegramUpdate(**base, kind="photo", file_id=biggest.get("file_id"))

    document = message.get("document")
    if isinstance(document, dict) and str(document.get("mime_type", "")).startswith("image/"):
        return TelegramUpdate(**base, kind="photo", file_id=document.get("file_id"))

    text = message.get("text")
    if isinstance(text, str) and text.strip():
        stripped = text.strip()
        if stripped.startswith("/"):
            command = stripped[1:].split()[0].split("@")[0].lower()
            return TelegramUpdate(**base, kind="command", command=command, text=stripped)
        return TelegramUpdate(**base, kind="text", text=stripped)

    return TelegramUpdate(**base, kind="other")
