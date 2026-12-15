import logging
import os
import re

import httpx

log = logging.getLogger(__name__)

MAX_MEDIA_BYTES = 8 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
# WhatsApp voice notes are OGG/Opus; other phones may send AAC/MP4/MPEG audio.
AUDIO_CONTENT_TYPES = {
    "audio/ogg",
    "audio/opus",
    "audio/mpeg",
    "audio/mp4",
    "audio/aac",
    "audio/amr",
}
_SAFE_MEDIA_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


def _api_version() -> str:
    return os.getenv("WHATSAPP_API_VERSION") or "v20.0"


def _token() -> str | None:
    return os.getenv("WHATSAPP_TOKEN") or os.getenv("WHATSAPP_ACCESS_TOKEN")


def download_media(media_id: str, allowed: set[str] = ALLOWED_CONTENT_TYPES) -> bytes:
    """Download an image (or, with `allowed`, a voice note) sent on WhatsApp.

    Validates the ID, content type and size.
    """
    if media_id and media_id.startswith("tg:"):  # sent on Telegram, not WhatsApp
        from app.telegram import download_file

        kind = "audio" if allowed & AUDIO_CONTENT_TYPES else "image"
        return download_file(media_id[3:], kind)

    if not media_id or not _SAFE_MEDIA_ID.fullmatch(media_id):
        raise ValueError("Invalid WhatsApp media ID")

    token = _token()
    if not token:
        raise RuntimeError("WhatsApp credentials are not configured")

    headers = {"Authorization": f"Bearer {token}"}
    base_url = f"https://graph.facebook.com/{_api_version()}"

    with httpx.Client(timeout=30.0) as client:
        try:
            response = client.get(f"{base_url}/{media_id}", headers=headers)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            log.error("WhatsApp media lookup failed for %s: %s", media_id, exc)
            raise

        media_url = response.json().get("url")
        if not media_url or not str(media_url).startswith("https://"):
            raise RuntimeError("WhatsApp did not return a valid media URL")

        try:
            media_response = client.get(media_url, headers=headers)
            media_response.raise_for_status()
        except httpx.HTTPError as exc:
            log.error("WhatsApp media download failed for %s: %s", media_id, exc)
            raise

    resp_headers = getattr(media_response, "headers", None) or {}
    content_type = resp_headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type and content_type not in allowed:
        raise ValueError(f"Unsupported media content type: {content_type}")

    content_length = resp_headers.get("content-length")
    if content_length and int(content_length) > MAX_MEDIA_BYTES:
        raise ValueError("Downloaded media exceeds 8 MB limit")

    content = media_response.content
    if not content:
        raise RuntimeError("Downloaded media file is empty")
    if len(content) > MAX_MEDIA_BYTES:
        raise ValueError("Downloaded media exceeds 8 MB limit")

    return content
