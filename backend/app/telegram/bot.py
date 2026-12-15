"""Run the Ruchi-Setu bot over Telegram.

The bot itself (app.orchestrator) works with phone numbers. Telegram gives a
chat id instead, so the first time someone opens the bot it asks them to tap
"Share my phone number". After that, every message from the chat is handled as
if it came from that phone, exactly like WhatsApp.

A Telegram bot cannot message someone who never opened it. Messages meant for a
buyer who isn't on the bot go to the seller instead, to forward.
"""

import logging
import os

from app.models import Channel, InboundKind, InboundMessage, OutboundKind, OutboundMessage
from app.orchestrator.replies import say
from app.telegram import api, links
from app.telegram.inbound import TelegramUpdate

log = logging.getLogger(__name__)

SHARE_BUTTON = "📱 Share my phone number"
SHARE_KEYBOARD = {
    "keyboard": [[{"text": SHARE_BUTTON, "request_contact": True}]],
    "resize_keyboard": True,
    "one_time_keyboard": True,
}
NO_KEYBOARD = {"remove_keyboard": True}


def _register_link() -> str:
    return (os.getenv("DASHBOARD_URL") or "http://localhost:5173").rstrip("/") + "/register"


def _pretty(phone: str) -> str:
    return f"+{phone[:2]} {phone[2:]}" if len(phone) == 12 else phone


# --- sending -------------------------------------------------------------------


def _deliver(chat_id: int, out: OutboundMessage, forward_note: str | None = None) -> None:
    if out.kind == OutboundKind.document:
        caption = out.caption or ""
        if forward_note:
            caption = f"{forward_note}\n{caption}".strip()
        api.send_document(chat_id, out.document_path or "", caption or None)
        return
    text = out.text or ""
    if forward_note:
        text = f"{forward_note}\n\n{text}"
    markup = None
    if out.kind == OutboundKind.buttons and out.buttons:
        markup = {
            "inline_keyboard": [[{"text": b.title, "callback_data": b.id}] for b in out.buttons]
        }
    api.send_text(chat_id, text, markup)


def send(out: OutboundMessage, seller_chat_id: int | None = None) -> bool:
    """Send on Telegram if `out.to` has opened the bot, else to the seller to forward.

    Returns False when there is nobody on Telegram to send it to.
    """
    chat_id = links.chat_for_phone(out.to)
    if chat_id is not None:
        _deliver(chat_id, out)
        return True
    if seller_chat_id is not None:
        note = f"📤 For your buyer ({_pretty(out.to)}). Please forward this:"
        _deliver(seller_chat_id, out, forward_note=note)
        return True
    return False


# --- receiving -----------------------------------------------------------------


def _ask_to_share(chat_id: int) -> None:
    api.send_text(
        chat_id,
        "Namaste! I'm the Ruchi-Setu assistant.\n\n"
        "To connect this chat to your seller account, tap the button below "
        "to share the phone number you registered with.",
        SHARE_KEYBOARD,
    )


def _link_from_contact(upd: TelegramUpdate) -> None:
    from app.agents.intake import normalise_phone
    from app.orchestrator import store

    if upd.contact_user_id is None or upd.contact_user_id != upd.user_id:
        api.send_text(
            upd.chat_id,
            "Please share your own number with the button below, not someone else's contact.",
            SHARE_KEYBOARD,
        )
        return
    phone = normalise_phone(upd.contact_phone)
    seller = store.seller_by_phone(phone) if phone else None
    if seller is None:
        api.send_text(
            upd.chat_id,
            f"I couldn't find a seller account for {_pretty(phone or '') or 'this number'}.\n"
            f"Please register on Ruchi-Setu with this phone number first: {_register_link()}\n"
            "Then tap the button again.",
            SHARE_KEYBOARD,
        )
        return
    links.link(upd.chat_id, phone)
    log.info("Telegram chat %s linked to seller %s", upd.chat_id, seller["id"])
    api.send_text(
        upd.chat_id,
        f"✅ Connected to {seller['business_name'] or seller['name']}.\n\n"
        "Send me orders, new batches or voice notes, just like on WhatsApp. "
        "For example: Made 30 jars of mango pickle 200g today",
        NO_KEYBOARD,
    )


def _to_inbound(upd: TelegramUpdate, phone: str) -> InboundMessage | None:
    common = {
        "phone": phone,
        "channel": Channel.telegram,
        "message_id": f"tg:{upd.update_id}",
        "received_at": upd.received_at,
    }
    if upd.kind == "button" and upd.button_data:
        return InboundMessage(**common, kind=InboundKind.button, button_payload=upd.button_data)
    if upd.kind == "voice" and upd.file_id:
        return InboundMessage(**common, kind=InboundKind.audio, media_id=f"tg:{upd.file_id}")
    if upd.kind == "photo" and upd.file_id:
        return InboundMessage(**common, kind=InboundKind.image, media_id=f"tg:{upd.file_id}")
    if upd.kind == "contact" and upd.contact_phone:
        return InboundMessage(
            **common,
            kind=InboundKind.contacts,
            contact_phone=upd.contact_phone,
            contact_name=upd.contact_name,
        )
    if upd.kind == "text" and upd.text:
        return InboundMessage(**common, kind=InboundKind.text, text=upd.text)
    return None


def process_update(upd: TelegramUpdate) -> None:
    """Handle one Telegram update end to end (runs after the webhook has answered)."""
    from app.orchestrator import handle_message
    from app.whatsapp import voice

    if upd.kind == "button" and upd.callback_id:
        api.answer_callback(upd.callback_id)

    phone = links.phone_for_chat(upd.chat_id)

    if phone is None:
        if upd.kind == "contact":
            _link_from_contact(upd)
        else:
            _ask_to_share(upd.chat_id)
        return

    if upd.kind == "command":
        if upd.command == "unlink":
            links.unlink(upd.chat_id)
            api.send_text(upd.chat_id, "Disconnected. Send /start to connect again.", NO_KEYBOARD)
            return
        if upd.command == "start":
            api.send_text(upd.chat_id, "✅ You're connected.\n\n" + say("help"), NO_KEYBOARD)
            return
        upd = upd.model_copy(update={"kind": "text", "text": upd.command})

    msg = _to_inbound(upd, phone)
    if msg is None:
        api.send_text(upd.chat_id, "Please send text, a voice note or a photo.")
        return

    if msg.kind == InboundKind.audio:
        try:
            msg.text = voice.transcribe(msg.media_id, hint=voice.hint_for_phone(phone))
        except Exception as exc:  # noqa: BLE001 - ask her to type instead
            log.warning("Could not transcribe Telegram voice note: %s", exc)
            api.send_text(
                upd.chat_id, "Sorry, I couldn't understand that voice note. Please type it."
            )
            return
        api.send_text(upd.chat_id, f"🎤 Heard: {msg.text}")

    for out in handle_message(msg):
        try:
            send(out, seller_chat_id=upd.chat_id)
        except Exception:  # noqa: BLE001 - one failed reply must not stop the rest
            log.exception("Failed to send a Telegram reply to %s", out.to)
