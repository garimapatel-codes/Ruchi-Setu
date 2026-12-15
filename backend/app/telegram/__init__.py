"""Telegram bot: a second chat channel next to WhatsApp, running the same bot.

Public: parse_update, process_update, webhook_secret, register_webhook,
download_file, send, chat_for_phone.
"""

from .api import download_file, register_webhook, webhook_secret
from .bot import process_update, send
from .inbound import parse_update
from .links import chat_for_phone

__all__ = [
    "chat_for_phone",
    "download_file",
    "parse_update",
    "process_update",
    "register_webhook",
    "send",
    "webhook_secret",
]
