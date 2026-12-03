from datetime import UTC, datetime

from app.models import InboundKind, InboundMessage


def parse_webhook(payload: dict) -> list[InboundMessage]:
    """Parse incoming WhatsApp text and interactive button replies."""
    messages: list[InboundMessage] = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})

            for item in value.get("messages", []):
                message_type = item.get("type")

                timestamp = item.get("timestamp")
                received_at = (
                    datetime.fromtimestamp(int(timestamp), tz=UTC).isoformat()
                    if timestamp
                    else datetime.now(UTC).isoformat()
                )

                if message_type == "text":
                    messages.append(
                        InboundMessage(
                            phone=item["from"],
                            kind=InboundKind.text,
                            text=item.get("text", {}).get("body"),
                            received_at=received_at,
                        )
                    )

                elif message_type == "image":
                    image = item.get("image", {})
                    media_id = image.get("id")

                    if media_id:
                        messages.append(
                            InboundMessage(
                                phone=item["from"],
                                kind=InboundKind.image,
                                media_id=media_id,
                                received_at=received_at,
                            )
                        )
                elif message_type == "contacts":
                    contacts = item.get("contacts", [])

                    if contacts:
                        contact = contacts[0]
                        profile = contact.get("name", {})
                        phones = contact.get("phones", [])
                        contact_phone = (
                            phones[0].get("phone") or phones[0].get("wa_id") if phones else None
                        )

                        messages.append(
                            InboundMessage(
                                phone=item["from"],
                                kind=InboundKind.contacts,
                                contact_name=profile.get("formatted_name"),
                                contact_phone=contact_phone,
                                received_at=received_at,
                            )
                        )

                elif message_type == "interactive":
                    interactive = item.get("interactive", {})
                    if interactive.get("type") == "button_reply":
                        button_reply = interactive.get("button_reply", {})
                        messages.append(
                            InboundMessage(
                                phone=item["from"],
                                kind=InboundKind.button,
                                button_payload=button_reply.get("id"),
                                received_at=received_at,
                            )
                        )

    return messages
