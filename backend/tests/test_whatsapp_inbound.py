from app.models import InboundKind
from app.whatsapp.inbound import parse_webhook


def test_parse_text_message():
    payload = {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "919876543210",
                                    "id": "wamid.test123",
                                    "timestamp": "1796292000",
                                    "type": "text",
                                    "text": {"body": "Hi, I want to place an order"},
                                }
                            ]
                        }
                    }
                ]
            }
        ],
    }

    messages = parse_webhook(payload)

    assert len(messages) == 1
    message = messages[0]
    assert message.phone == "919876543210"
    assert message.kind == InboundKind.text
    assert message.message_id == "wamid.test123"
    assert message.text == "Hi, I want to place an order"


def test_parse_button_reply():
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "919876543210",
                                    "timestamp": "1796292000",
                                    "type": "interactive",
                                    "interactive": {
                                        "type": "button_reply",
                                        "button_reply": {
                                            "id": "YES:42",
                                            "title": "Yes",
                                        },
                                    },
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    messages = parse_webhook(payload)

    assert len(messages) == 1
    message = messages[0]
    assert message.phone == "919876543210"
    assert message.kind == InboundKind.button
    assert message.button_payload == "YES:42"
    assert message.button_title == "Yes"


def test_parse_image_message():
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "919876543210",
                                    "timestamp": "1796292000",
                                    "type": "image",
                                    "image": {
                                        "id": "media-image-123",
                                        "mime_type": "image/jpeg",
                                    },
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    messages = parse_webhook(payload)

    assert len(messages) == 1
    message = messages[0]
    assert message.phone == "919876543210"
    assert message.kind == InboundKind.image
    assert message.media_id == "media-image-123"


def test_parse_contact_card():
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "919876543210",
                                    "timestamp": "1796292000",
                                    "type": "contacts",
                                    "contacts": [
                                        {
                                            "name": {
                                                "formatted_name": "Asha Patel",
                                            },
                                            "phones": [
                                                {
                                                    "phone": "919812345678",
                                                }
                                            ],
                                        }
                                    ],
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }

    messages = parse_webhook(payload)

    assert len(messages) == 1
    message = messages[0]
    assert message.phone == "919876543210"
    assert message.kind == InboundKind.contacts
    assert message.contact_name == "Asha Patel"
    assert message.contact_phone == "919812345678"


def test_parse_ignores_status_notifications_and_unknown_types():
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "statuses": [{"id": "wamid.status1", "status": "delivered"}],
                            "messages": [
                                {"from": "919876543210", "id": "wamid.u1", "type": "sticker"}
                            ],
                        }
                    }
                ]
            }
        ]
    }

    assert parse_webhook(payload) == []
