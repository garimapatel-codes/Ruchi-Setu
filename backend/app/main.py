"""FastAPI entry point. Owner: WhatsApp & backend.

Run from backend/:  uvicorn app.main:app --reload
"""

import hashlib
import hmac
import json
import logging
import os
import sqlite3
from datetime import UTC, datetime

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse

from app.api import auth, fssai, orders, products, public, stock
from app.api.sellers import router as sellers_router
from app.db import get_conn, init_db
from app.models import InboundKind, InboundMessage, OutboundKind, OutboundMessage

load_dotenv()

logging.basicConfig(level=logging.INFO)
# httpx logs every request's full URL; Telegram's URLs contain the bot token.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
log = logging.getLogger(__name__)
app = FastAPI(title="Ruchi-Setu")

# Websites allowed to call this API: local dev plus the deployed website(s),
# e.g. CORS_ORIGINS=https://ruchi-setu.onrender.com (comma-separated).
_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
_origins += [o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
if os.getenv("DASHBOARD_URL"):
    _origins.append(os.environ["DASHBOARD_URL"].strip().rstrip("/"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(set(_origins)),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(sellers_router)
app.include_router(auth.router)
# Website API (products, stock, orders, FSSAI) and the public QR batch page
for _module in (products, stock, orders, fssai, public):
    app.include_router(_module.router)


@app.on_event("startup")
def startup() -> None:
    init_db()
    _seed_demo_if_empty()
    _register_telegram()


def _register_telegram() -> None:
    """If TELEGRAM_BOT_TOKEN is set, point the Telegram bot at this server."""
    from app import telegram

    telegram.register_webhook(os.getenv("PUBLIC_BASE_URL"))


def _seed_demo_if_empty() -> None:
    """On free hosting the database file is wiped on every restart. With
    SEED_DEMO_ON_EMPTY=1 the demo seller and products are loaded again, but
    only when there are no sellers at all (never over real data)."""
    if os.getenv("SEED_DEMO_ON_EMPTY") != "1":
        return
    with get_conn() as conn:
        if conn.execute("SELECT COUNT(*) FROM sellers").fetchone()[0]:
            return
    from app.db.seed import seed

    log.warning("Database is empty: loading demo data (SEED_DEMO_ON_EMPTY=1).")
    seed()


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/webhook", response_class=PlainTextResponse)
def verify_webhook(
    mode: str = Query(alias="hub.mode"),
    token: str = Query(alias="hub.verify_token"),
    challenge: str = Query(alias="hub.challenge"),
) -> str:
    """Meta calls this once when you register the webhook URL."""
    verify_token = os.getenv("WHATSAPP_VERIFY_TOKEN")
    if verify_token and mode == "subscribe" and token == verify_token:
        return challenge
    raise HTTPException(status_code=403)


def _verify_signature(raw_body: bytes, signature_header: str | None) -> bool:
    app_secret = os.getenv("WHATSAPP_APP_SECRET")
    if not app_secret:
        return True
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = (
        "sha256="
        + hmac.new(
            app_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()
    )
    return hmac.compare_digest(expected, signature_header)


def _now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _record_inbound(msg: InboundMessage) -> bool:
    """Persist inbound message and deduplicate by message_id. Returns False if duplicate."""
    now = _now_iso()
    body = msg.text or msg.button_payload or msg.contact_phone or msg.contact_name
    with get_conn() as conn:
        if msg.message_id:
            try:
                conn.execute(
                    """
                    INSERT INTO webhook_events (message_id, phone, status, created_at, updated_at)
                    VALUES (?, ?, 'pending', ?, ?)
                    """,
                    (msg.message_id, msg.phone, now, now),
                )
            except sqlite3.IntegrityError:
                return False
        conn.execute(
            """
            INSERT INTO messages (direction, channel, phone, kind, body, media_id, created_at)
            VALUES ('in', ?, ?, ?, ?, ?, ?)
            """,
            (msg.channel.value, msg.phone, msg.kind.value, body, msg.media_id, now),
        )
    return True


def _record_outbound(out: OutboundMessage) -> None:
    body = out.text or out.caption or out.document_path
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO messages (direction, channel, phone, kind, body, media_id, created_at)
            VALUES ('out', 'whatsapp', ?, ?, ?, NULL, ?)
            """,
            (out.to, out.kind.value, body, _now_iso()),
        )


def _update_webhook_status(message_id: str | None, status: str, error: str | None = None) -> None:
    if not message_id:
        return
    with get_conn() as conn:
        conn.execute(
            "UPDATE webhook_events SET status = ?, error = ?, updated_at = ? WHERE message_id = ?",
            (status, error, _now_iso(), message_id),
        )


def _transcribe_voice(msg: InboundMessage) -> list[OutboundMessage]:
    """Fill msg.text from the voice note. Returns a reply only if that failed."""
    from app.whatsapp import voice

    try:
        msg.text = voice.transcribe(msg.media_id, hint=voice.hint_for_phone(msg.phone))
        log.info("Voice note from %s: %s", msg.phone, msg.text)
        return []
    except Exception as exc:  # noqa: BLE001 - any failure: ask her to type instead
        log.warning("Could not transcribe voice note %s: %s", msg.media_id, exc)
        return [
            OutboundMessage(
                to=msg.phone,
                kind=OutboundKind.text,
                text="Sorry, I couldn't understand that voice note. Please type the message.",
            )
        ]


def _process_messages(messages: list[InboundMessage]) -> None:
    from app.orchestrator import handle_message
    from app.whatsapp import send

    for msg in messages:
        try:
            if msg.kind == InboundKind.audio and msg.media_id and not msg.text:
                replies = _transcribe_voice(msg)
                if replies:  # could not hear it: tell the seller, skip the bot
                    for out in replies:
                        send(out)
                        _record_outbound(out)
                    _update_webhook_status(msg.message_id, "processed")
                    continue
            for out in handle_message(msg):
                send(out)
                _record_outbound(out)
            _update_webhook_status(msg.message_id, "processed")
        except Exception as exc:  # noqa: BLE001 - log and mark failed without crashing worker
            log.exception("Failed processing WhatsApp message %s", msg.message_id)
            _update_webhook_status(msg.message_id, "failed", str(exc))


@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks) -> dict:
    """Meta posts every incoming message here. Always return 200 quickly."""
    from app.whatsapp import parse_webhook

    raw_body = await request.body()
    if not _verify_signature(raw_body, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=403, detail="Invalid webhook signature.")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Webhook payload must be a JSON object.")

    accepted = [msg for msg in parse_webhook(payload) if _record_inbound(msg)]
    if accepted:
        background_tasks.add_task(_process_messages, accepted)

    return {"ok": True}


@app.post("/telegram/webhook")
async def receive_telegram(request: Request, background_tasks: BackgroundTasks) -> dict:
    """Telegram posts every message sent to the bot here. Answer fast, work after."""
    from app import telegram

    secret = telegram.webhook_secret()
    sent = request.headers.get("X-Telegram-Bot-Api-Secret-Token") or ""
    if not secret or not hmac.compare_digest(secret, sent):
        raise HTTPException(status_code=403, detail="Not from our Telegram bot.")

    try:
        payload = json.loads((await request.body()).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.") from exc

    update = telegram.parse_update(payload)
    if update is None:
        return {"ok": True}

    message_id = f"tg:{update.update_id}"
    now = _now_iso()
    with get_conn() as conn:
        try:  # Telegram retries when we're slow: handle each update once
            conn.execute(
                """
                INSERT INTO webhook_events (message_id, phone, status, created_at, updated_at)
                VALUES (?, ?, 'pending', ?, ?)
                """,
                (message_id, f"tg-chat:{update.chat_id}", now, now),
            )
        except sqlite3.IntegrityError:
            return {"ok": True}

    background_tasks.add_task(_process_telegram, update)
    return {"ok": True}


def _process_telegram(update) -> None:
    from app import telegram

    message_id = f"tg:{update.update_id}"
    try:
        telegram.process_update(update)
        _update_webhook_status(message_id, "processed")
    except Exception as exc:  # noqa: BLE001 - log and keep the server running
        log.exception("Failed processing Telegram update %s", update.update_id)
        _update_webhook_status(message_id, "failed", str(exc))
