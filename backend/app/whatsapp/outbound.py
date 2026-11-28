from app.models import OutboundMessage


def send(msg: OutboundMessage) -> None:
    """Send one message via WhatsApp Cloud API (text, reply buttons, or PDF document)."""
    raise NotImplementedError
