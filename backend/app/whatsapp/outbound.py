import os
from pathlib import Path

import httpx

from app.models import OutboundKind, OutboundMessage


def send(msg: OutboundMessage) -> None:
    """Send a message through WhatsApp Cloud API."""
    token = os.getenv("WHATSAPP_TOKEN")
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

    if not token or not phone_number_id:
        raise RuntimeError("WhatsApp credentials are not configured")

    base_url = f"https://graph.facebook.com/v20.0/{phone_number_id}"
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "messaging_product": "whatsapp",
        "to": msg.to,
    }

    with httpx.Client(timeout=30.0) as client:
        if msg.kind == OutboundKind.text:
            payload.update({
                "type": "text",
                "text": {"body": msg.text or ""},
            })

        elif msg.kind == OutboundKind.buttons:
            if not 1 <= len(msg.buttons) <= 3:
                raise ValueError("WhatsApp requires 1 to 3 reply buttons")

            payload.update({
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
            })

        elif msg.kind == OutboundKind.document:
            if not msg.document_path:
                raise ValueError("Document path is required")

            file_path = Path(msg.document_path)

            if not file_path.is_file():
                raise FileNotFoundError(file_path)

            # First upload the PDF to WhatsApp.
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
            media_id = upload_response.json().get("id")

            if not media_id:
                raise RuntimeError("WhatsApp did not return a media ID")

            # Then send the uploaded PDF to the recipient.
            document = {
                "id": media_id,
                "filename": file_path.name,
            }

            if msg.caption:
                document["caption"] = msg.caption

            payload.update({
                "type": "document",
                "document": document,
            })

        else:
            raise NotImplementedError(
                f"Unsupported outbound message kind: {msg.kind}"
            )

        response = client.post(
            f"{base_url}/messages",
            json=payload,
            headers=headers,
        )
        response.raise_for_status()