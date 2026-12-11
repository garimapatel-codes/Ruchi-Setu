"""Small helpers to build outgoing messages and format money and dates."""

from datetime import datetime

from app.models import Button, OutboundKind, OutboundMessage
from app.orchestrator.replies import button_title


def text(to: str, text: str, buyer: bool = False) -> OutboundMessage:
    return OutboundMessage(to=to, kind=OutboundKind.text, text=text, is_business_initiated=buyer)


def ask(to: str, text: str, *buttons: tuple[str, int]) -> OutboundMessage:
    """A message with reply buttons. buttons = (ACTION, id) pairs -> payload 'ACTION:id'."""
    return OutboundMessage(
        to=to,
        kind=OutboundKind.buttons,
        text=text,
        buttons=[Button(id=f"{a}:{i}", title=button_title(a)) for a, i in buttons],
    )


def doc(to: str, path: str, caption: str, buyer: bool = False) -> OutboundMessage:
    return OutboundMessage(
        to=to,
        kind=OutboundKind.document,
        document_path=path,
        caption=caption,
        is_business_initiated=buyer,
    )


def rupees(paise: int) -> str:
    """12000 -> '₹120', 378050 -> '₹3,780.50'."""
    if paise % 100 == 0:
        return f"₹{paise // 100:,}"
    return f"₹{paise / 100:,.2f}"


def nice_date(iso: str) -> str:
    """'2026-12-11' -> 'Fri 11 Dec'."""
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%a %d %b").replace(" 0", " ")
