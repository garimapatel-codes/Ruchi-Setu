from app.models import InboundMessage


def parse_webhook(payload: dict) -> list[InboundMessage]:
    """Turn a raw Meta webhook payload into InboundMessages (audio gets transcribed)."""
    raise NotImplementedError
