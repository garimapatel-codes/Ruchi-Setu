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


def _extract_meta_error(response: httpx.Response) -> dict:
    """Extract and classify Meta Graph API error details without exposing secrets."""
    code: int | None = None
    message = f"HTTP {response.status_code}"
    details: str | None = None
    try:
        body = response.json()
        err = body.get("error") if isinstance(body, dict) else None
        if isinstance(err, dict):
            code = err.get("code")
            message = err.get("message") or err.get("title") or message
            err_data = err.get("error_data")
            if isinstance(err_data, dict):
                details = err_data.get("details")
    except Exception:  # noqa: BLE001 - response may be non-JSON
        pass

    if response.status_code == 401 or code == 190:
        category = "auth_error"
    elif code in (131031, 141006):
        category = "account_locked"
    elif response.status_code == 429 or code in (130429, 80007):
        category = "rate_limited"
    else:
        category = "failed"

    return {
        "category": category,
        "http_status": response.status_code,
        "code": code,
        "message": message,
        "details": details,
    }


def send(msg: OutboundMessage) -> str | None:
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
        except httpx.HTTPStatusError as exc:
            meta_err = _extract_meta_error(exc.response)
            exc.meta_error = meta_err  # type: ignore[attr-defined]
            log.error(
                "WhatsApp send (%s) failed [%s] status=%s code=%s: %s",
                msg.kind,
                meta_err["category"],
                meta_err["http_status"],
                meta_err["code"],
                meta_err["message"],
            )
            raise
        except httpx.RequestError as exc:
            log.error("WhatsApp network error (%s): %s", msg.kind, exc)
            raise

        json_fn = getattr(response, "json", None)
        if callable(json_fn):
            body = json_fn()
            if isinstance(body, dict):
                if body.get("error"):
                    raise RuntimeError(f"WhatsApp API error: {body['error']}")
                msgs = body.get("messages")
                if isinstance(msgs, list) and msgs and isinstance(msgs[0], dict):
                    return msgs[0].get("id")
        return None
