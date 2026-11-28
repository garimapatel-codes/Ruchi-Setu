from app.models import InboundMessage, OutboundMessage


def handle_message(msg: InboundMessage) -> list[OutboundMessage]:
    """Decide what happens next for one inbound message. Plain rules, no AI. See CONTRACTS.md §4."""
    raise NotImplementedError
