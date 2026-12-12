import logging
import os
from pathlib import Path

import httpx

from app.models import OutboundKind, OutboundMessage

log = logging.getLogger(__name__)


def _api_version() -> str:
    return os.getenv("WHATSAPP_API_VERSION") or "v20.0"


def _token() -> str | None:
    return os.getenv("WHATSAPP_TOKEN") or os.getenv("WHATSAPP_ACCESS_TOKEN")


def send(msg: OutboundMessage) -> None:
    """Send a text, interactive button, or PDF document message via WhatsApp Cloud API."""
    token = _token()
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

    if not token or not phone_number_id:
        raise RuntimeError("WhatsApp credentials are not configured")

    base_url = f"https://graph.facebook.com/{_api_version()}/{phone_number_id}"
    headers = {"Authorization": f"Bearer {token}"}

    payload: dict = {
        "messaging_product": "whatsapp",
        "to": msg.to,
    }

    with httpx.Client(timeout=30.0) as client:
        if msg.kind == OutboundKind.text:
            payload.update(
                {
                    "type": "text",
                    "text": {"body": msg.text or ""},
                }
            )

        elif msg.kind == OutboundKind.buttons:
            if not 1 <= len(msg.buttons) <= 3:
                raise ValueError("WhatsApp requires 1 to 3 reply buttons")
            for button in msg.buttons:
                if len(button.title) > 20:
                    raise ValueError("WhatsApp button title must be at most 20 characters")

            payload.update(
                {
                    "type": "interactive",
                    "interactive": {
                        "type": "button",
                        "body": {"text": msg.text or ""},
                        "action": {
                            "buttons": [
                                {
                                    "type": "reply",
                                    "reply": {
                                        "id": button.id,
                                        "title": button.title,
                                    },
                                }
                                for button in msg.buttons
                            ]
                        },
                    },
                }
            )

        elif msg.kind == OutboundKind.document:
            if not msg.document_path:
                raise ValueError("Document path is required")

            file_path = Path(msg.document_path)
            if not file_path.is_file():
                raise FileNotFoundError(file_path)

            try:
                with file_path.open("rb") as pdf_file:
                    upload_response = client.post(
                        f"{base_url}/media",
                        headers=headers,
                        data={"messaging_product": "whatsapp"},
                        files={
                            "file": (
                                file_path.name,
                                pdf_file,
                                "application/pdf",
                            )
                        },
                    )
                upload_response.raise_for_status()
            except httpx.HTTPError as exc:
                log.error("WhatsApp media upload failed for %s: %s", msg.to, exc)
                raise

            media_id = upload_response.json().get("id")
            if not media_id:
                raise RuntimeError("WhatsApp did not return a media ID")

            document: dict = {
                "id": media_id,
                "filename": file_path.name,
            }
            if msg.caption:
                document["caption"] = msg.caption

            payload.update(
                {
                    "type": "document",
                    "document": document,
                }
            )

        else:
            raise NotImplementedError(f"Unsupported outbound message kind: {msg.kind}")

        try:
            response = client.post(
                f"{base_url}/messages",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            log.error("WhatsApp send (%s) failed for %s: %s", msg.kind, msg.to, exc)
            raise

        json_fn = getattr(response, "json", None)
        if callable(json_fn):
            body = json_fn()
            if isinstance(body, dict) and body.get("error"):
                raise RuntimeError(f"WhatsApp API error: {body['error']}")
