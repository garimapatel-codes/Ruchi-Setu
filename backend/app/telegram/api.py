"""Thin wrapper around the Telegram Bot API (https://core.telegram.org/bots/api)."""

import hashlib
import logging
import os
from pathlib import Path

import httpx

log = logging.getLogger(__name__)

API = "https://api.telegram.org"
MAX_TEXT = 4096  # Telegram's limit for one message
MAX_CAPTION = 1024
MAX_FILE_BYTES = 8 * 1024 * 1024

# First bytes of the file types we accept.
_IMAGE_MAGIC = (b"\xff\xd8\xff", b"\x89PNG")
_AUDIO_MAGIC = (b"OggS",)


def token() -> str | None:
    return os.getenv("TELEGRAM_BOT_TOKEN") or None


def webhook_secret() -> str | None:
    """Telegram sends this back in a header with every update, so we know it's Telegram.

    Made from the bot token, so there is no second secret to set up.
    """
    tok = token()
    if not tok:
        return None
    return hashlib.sha256(f"ruchi-setu-webhook:{tok}".encode()).hexdigest()[:48]


def call(method: str, *, files: dict | None = None, **params) -> dict:
    """Call one Bot API method. Raises RuntimeError if Telegram says no."""
    tok = token()
    if not tok:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    url = f"{API}/bot{tok}/{method}"
    with httpx.Client(timeout=30.0) as client:
        if files:
            response = client.post(url, data=params, files=files)
        else:
            response = client.post(url, json=params)
    try:
        body = response.json()
    except ValueError:
        body = {}
    if not body.get("ok"):
        # Never log the URL: it holds the token.
        raise RuntimeError(
            f"Telegram {method} failed: HTTP {response.status_code} "
            f"{body.get('error_code')} {body.get('description')}"
        )
    return body.get("result")


def send_text(chat_id: int, text: str, reply_markup: dict | None = None) -> None:
    params: dict = {"chat_id": chat_id, "text": (text or " ")[:MAX_TEXT]}
    if reply_markup:
        params["reply_markup"] = reply_markup
    call("sendMessage", **params)


def send_document(chat_id: int, path: str, caption: str | None = None) -> None:
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(file_path)
    params: dict = {"chat_id": chat_id}
    if caption:
        params["caption"] = caption[:MAX_CAPTION]
    with file_path.open("rb") as handle:
        call(
            "sendDocument",
            files={"document": (file_path.name, handle, "application/pdf")},
            **params,
        )


def answer_callback(callback_id: str) -> None:
    """Stop the little clock on a tapped button."""
    try:
        call("answerCallbackQuery", callback_query_id=callback_id)
    except Exception as exc:  # noqa: BLE001 - cosmetic only
        log.info("Could not answer Telegram button tap: %s", exc)


def download_file(file_id: str, kind: str) -> bytes:
    """Download a photo (kind='image') or voice note (kind='audio') sent to the bot."""
    tok = token()
    if not tok:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    info = call("getFile", file_id=file_id)
    if (info.get("file_size") or 0) > MAX_FILE_BYTES:
        raise ValueError("File is larger than 8 MB")
    file_path = info.get("file_path")
    if not file_path:
        raise RuntimeError("Telegram did not return a file path")
    with httpx.Client(timeout=30.0) as client:
        response = client.get(f"{API}/file/bot{tok}/{file_path}")
    if response.status_code != 200:
        raise RuntimeError(f"Telegram file download failed: HTTP {response.status_code}")
    content = response.content
    if not content:
        raise RuntimeError("Downloaded file is empty")
    if len(content) > MAX_FILE_BYTES:
        raise ValueError("File is larger than 8 MB")
    magic = _AUDIO_MAGIC if kind == "audio" else _IMAGE_MAGIC
    is_webp = kind == "image" and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if not (content.startswith(magic) or is_webp):
        raise ValueError(f"Unsupported {kind} file")
    return content


def register_webhook(public_base_url: str | None) -> bool:
    """Tell Telegram where to send messages. Safe to call on every start."""
    if not token():
        return False
    base = (public_base_url or "").rstrip("/")
    if not base.startswith("https://"):
        log.info("Telegram webhook not registered: PUBLIC_BASE_URL must be https")
        return False
    try:
        call(
            "setWebhook",
            url=f"{base}/telegram/webhook",
            secret_token=webhook_secret(),
            allowed_updates=["message", "callback_query"],
            drop_pending_updates=False,
        )
        call(
            "setMyCommands",
            commands=[
                {"command": "start", "description": "Start or link your seller account"},
                {"command": "stock", "description": "Show my stock"},
                {"command": "help", "description": "What I can do"},
                {"command": "unlink", "description": "Disconnect this chat"},
            ],
        )
    except Exception as exc:  # noqa: BLE001 - the website must still start
        log.warning("Could not register the Telegram webhook: %s", exc)
        return False
    log.info("Telegram webhook registered at %s/telegram/webhook", base)
    return True
