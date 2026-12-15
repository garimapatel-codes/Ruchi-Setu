from datetime import UTC, datetime

from app.models import InboundKind, InboundMessage


def parse_webhook(payload: dict) -> list[InboundMessage]:
    """Parse incoming WhatsApp text, image, voice note, contacts and button replies."""
    if not isinstance(payload, dict):
        return []

    messages: list[InboundMessage] = []

    for entry in payload.get("entry") or []:
        if not isinstance(entry, dict):
            continue
        for change in entry.get("changes") or []:
            if not isinstance(change, dict):
                continue
            value = change.get("value") or {}
            if not isinstance(value, dict):
                continue

            for item in value.get("messages") or []:
                if not isinstance(item, dict):
                    continue

                phone = item.get("from")
                if not phone:
                    continue

                message_type = item.get("type")
                message_id = item.get("id")

                timestamp = item.get("timestamp")
                try:
                    received_at = (
                        datetime.fromtimestamp(int(timestamp), tz=UTC).isoformat()
                        if timestamp
                        else datetime.now(UTC).isoformat()
                    )
                except (TypeError, ValueError):
                    received_at = datetime.now(UTC).isoformat()

                if message_type == "text":
                    messages.append(
                        InboundMessage(
                            phone=phone,
                            kind=InboundKind.text,
                            message_id=message_id,
                            text=(item.get("text") or {}).get("body"),
                            received_at=received_at,
                        )
                    )

                elif message_type == "image":
                    image = item.get("image") or {}
                    media_id = image.get("id")

                    if media_id:
                        messages.append(
                            InboundMessage(
                                phone=phone,
                                kind=InboundKind.image,
                                message_id=message_id,
                                media_id=media_id,
                                received_at=received_at,
                            )
                        )
                elif message_type == "audio":
                    audio = item.get("audio") or {}
                    media_id = audio.get("id")

                    if media_id:
                        messages.append(
                            InboundMessage(
                                phone=phone,
                                kind=InboundKind.audio,
                                message_id=message_id,
                                media_id=media_id,
                                received_at=received_at,
                            )
                        )
                elif message_type == "contacts":
                    contacts = item.get("contacts") or []

                    if contacts and isinstance(contacts[0], dict):
                        contact = contacts[0]
                        profile = contact.get("name") or {}
                        phones = contact.get("phones") or []
                        contact_phone = (
                            phones[0].get("phone") or phones[0].get("wa_id") if phones else None
                        )

                        messages.append(
                            InboundMessage(
                                phone=phone,
                                kind=InboundKind.contacts,
                                message_id=message_id,
                                contact_name=profile.get("formatted_name"),
                                contact_phone=contact_phone,
                                received_at=received_at,
                            )
                        )

                elif message_type == "interactive":
                    interactive = item.get("interactive") or {}
                    if interactive.get("type") == "button_reply":
                        button_reply = interactive.get("button_reply") or {}
                        messages.append(
                            InboundMessage(
                                phone=phone,
                                kind=InboundKind.button,
                                message_id=message_id,
                                button_payload=button_reply.get("id"),
                                button_title=button_reply.get("title"),
                                received_at=received_at,
                            )
                        )

    return messages


def parse_status_webhook(payload: dict) -> list[dict]:
    """Parse Meta WhatsApp delivery status events (sent, delivered, read, failed)."""
    if not isinstance(payload, dict):
        return []

    statuses: list[dict] = []
    for entry in payload.get("entry") or []:
        if not isinstance(entry, dict):
            continue
        for change in entry.get("changes") or []:
            if not isinstance(change, dict):
                continue
            value = change.get("value") or {}
            if not isinstance(value, dict):
                continue

            for item in value.get("statuses") or []:
                if not isinstance(item, dict):
                    continue
                wamid = item.get("id")
                status = item.get("status")
                if not wamid or not status:
                    continue

                timestamp = item.get("timestamp")
                try:
                    ts_iso = (
                        datetime.fromtimestamp(int(timestamp), tz=UTC).isoformat()
                        if timestamp
                        else datetime.now(UTC).isoformat()
                    )
                except (TypeError, ValueError):
                    ts_iso = datetime.now(UTC).isoformat()

                errors = item.get("errors") or []
                first_err = errors[0] if errors and isinstance(errors[0], dict) else {}
                err_data = first_err.get("error_data")
                details = err_data.get("details") if isinstance(err_data, dict) else None

                statuses.append(
                    {
                        "wamid": wamid,
                        "recipient_id": item.get("recipient_id"),
                        "status": status,
                        "error_code": first_err.get("code"),
                        "error_message": first_err.get("message") or first_err.get("title"),
                        "error_details": details,
                        "timestamp": ts_iso,
                    }
                )

    return statuses
