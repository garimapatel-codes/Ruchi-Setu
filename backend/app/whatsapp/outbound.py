import os

import httpx

from app.models import OutboundKind, OutboundMessage


def send(msg: OutboundMessage) -> None:
    """Send one text message via WhatsApp Cloud API."""
    if msg.kind != OutboundKind.text:
        raise NotImplementedError(f"Unsupported outbound message kind: {msg.kind}")

    token = os.getenv("WHATSAPP_TOKEN")
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

    if not token or not phone_number_id:
        raise RuntimeError("WhatsApp credentials are not configured")

    url = f"https://graph.facebook.com/v20.0/{phone_number_id}/messages"
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "messaging_product": "whatsapp",
        "to": msg.to,
        "type": "text",
        "text": {"body": msg.text or ""},
    }

    with httpx.Client(timeout=10.0) as client:
        response = client.post(url, json=payload, headers=headers)
        response.raise_for_status()
