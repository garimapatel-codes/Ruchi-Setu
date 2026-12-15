"""Voice notes (SRS F12): WhatsApp audio -> text with Groq Whisper.

The transcript is then handled exactly like a typed message.
Set GROQ_WHISPER_MODEL in .env to change the model.
"""

import logging
import os

import httpx

from app.whatsapp.media import AUDIO_CONTENT_TYPES, download_media

log = logging.getLogger(__name__)

GROQ_AUDIO_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
# The full model mishears fewer words than "-turbo"; voice notes are short, so
# the extra second does not matter.
DEFAULT_WHISPER_MODEL = "whisper-large-v3"

# Whisper uses this as context, so it expects these words and spellings.
# Kept short: Groq allows about 224 tokens.
BASE_HINT = (
    "A home food maker in India talking about her business. "
    "I made 20 jars of mango pickle today. "
    "Ramesh Stores wants 24 jars of lemon pickle, 200 gram jar, by Friday. "
    "Add product. Chilli pickle, chakli, papad, masala, ragi, jaggery."
)
MAX_AUDIO_BYTES = 8 * 1024 * 1024


class VoiceError(RuntimeError):
    """The voice note could not be turned into text."""


def make_hint(product_names: list[str] | None = None) -> str:
    """Context for Whisper: the usual phrases plus this seller's own products."""
    if not product_names:
        return BASE_HINT
    return f"{BASE_HINT} Products: {', '.join(product_names[:15])}."


def transcribe_bytes(audio: bytes, filename: str = "voice.ogg", hint: str | None = None) -> str:
    """Send audio to Groq Whisper and return the text (English, per the MVP)."""
    if not audio:
        raise VoiceError("The voice note is empty.")
    if len(audio) > MAX_AUDIO_BYTES:
        raise VoiceError("The voice note is too long. Please keep it under 8 MB.")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise VoiceError("GROQ_API_KEY is not set in backend/.env")

    try:
        response = httpx.post(
            GROQ_AUDIO_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            data={
                "model": os.getenv("GROQ_WHISPER_MODEL") or DEFAULT_WHISPER_MODEL,
                "language": "en",
                "response_format": "json",
                "temperature": "0",
                "prompt": hint or BASE_HINT,
            },
            files={"file": (filename, audio)},
            timeout=60.0,
        )
    except httpx.HTTPError as exc:
        raise VoiceError(f"Groq call failed: {exc}") from exc
    if response.status_code != 200:
        raise VoiceError(f"Groq returned {response.status_code}: {response.text[:200]}")

    text = (response.json().get("text") or "").strip()
    if not text:
        raise VoiceError("No words were heard in the voice note.")
    return text


def transcribe(media_id: str, hint: str | None = None) -> str:
    """Download a WhatsApp voice note and return its transcript."""
    audio = download_media(media_id, allowed=AUDIO_CONTENT_TYPES)
    return transcribe_bytes(audio, hint=hint)


def hint_for_phone(phone: str) -> str:
    """Hint with the product names of the seller who owns this WhatsApp number."""
    from app.db import get_conn

    with get_conn() as conn:
        rows = conn.execute(
            "SELECT p.name FROM products p JOIN sellers s ON s.id = p.seller_id WHERE s.phone = ?",
            (phone,),
        ).fetchall()
    return make_hint([r["name"] for r in rows])
