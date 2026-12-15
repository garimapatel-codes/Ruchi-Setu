"""Send one message on whichever chat app reaches the person.

Telegram first if the person has opened the Telegram bot, else WhatsApp. When a
buyer can't be reached, the seller gets it on Telegram to forward (if linked).
"""

import logging

from app.models import OutboundMessage

log = logging.getLogger(__name__)


def deliver(out: OutboundMessage, seller_phone: str | None = None) -> str:
    """Returns the channel used: 'telegram' or 'whatsapp'. Raises if none worked."""
    from app import telegram, whatsapp

    if telegram.chat_for_phone(out.to) is not None:
        telegram.send(out)
        return "telegram"
    try:
        whatsapp.send(out)
        return "whatsapp"
    except Exception as exc:
        seller_chat = telegram.chat_for_phone(seller_phone) if seller_phone else None
        if seller_chat is None:
            raise
        log.info("WhatsApp failed for %s (%s); sending to the seller on Telegram", out.to, exc)
        telegram.send(out, seller_chat_id=seller_chat)
        return "telegram"
