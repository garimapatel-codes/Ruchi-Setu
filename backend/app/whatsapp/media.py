import os

import httpx


def download_media(media_id: str) -> bytes:
    """Download an image/audio file sent on WhatsApp."""
    token = os.getenv("WHATSAPP_TOKEN")

    if not token:
        raise RuntimeError("WhatsApp credentials are not configured")

    headers = {"Authorization": f"Bearer {token}"}
    base_url = "https://graph.facebook.com/v20.0"

    with httpx.Client(timeout=30.0) as client:
        # Step 1: Get the media download URL.
        response = client.get(
            f"{base_url}/{media_id}",
            headers=headers,
        )
        response.raise_for_status()

        media_url = response.json().get("url")

        if not media_url:
            raise RuntimeError("WhatsApp did not return a media URL")

        # Step 2: Download the actual media file.
        media_response = client.get(
            media_url,
            headers=headers,
        )
        media_response.raise_for_status()

        return media_response.content