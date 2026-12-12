"""Website API: orders and the bot chat (SRS FR-6, FR-41).

The website uses the SAME orchestrator as WhatsApp: a typed order or a button press on
the website is turned into the same message the seller would send on WhatsApp.
Replies meant for the seller come back as JSON; messages for buyers are sent on WhatsApp.
"""

import logging
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, model_validator

from app.api.deps import Seller
from app.db import get_conn
from app.labels import label as label_mod
from app.models import InboundKind, InboundMessage, OutboundMessage
from app.orchestrator import handle_message
from app.whatsapp import send

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["orders"])


class ChatIn(BaseModel):
    """Exactly one of: text (anything she would type on WhatsApp) or button (e.g. 'YES:42')."""

    text: str | None = None
    button: str | None = None

    @model_validator(mode="after")
    def one_of(self):
        if bool(self.text) == bool(self.button):
            raise ValueError("Send either 'text' or 'button'.")
        return self


def chat_as_seller(seller, text: str | None = None, button: str | None = None) -> list[dict]:
    msg = InboundMessage(
        phone=seller["phone"],
        kind=InboundKind.button if button else InboundKind.text,
        text=text,
        button_payload=button,
        received_at=datetime.now().isoformat(timespec="seconds"),
    )
    replies: list[OutboundMessage] = handle_message(msg)
    to_seller = []
    for out in replies:
        if out.to == seller["phone"]:
            to_seller.append(out.model_dump())
        else:  # buyer messages still go out on WhatsApp
            try:
                send(out)
            except Exception:  # noqa: BLE001 - WhatsApp may not be set up on this laptop
                log.warning("Could not send WhatsApp message to buyer %s", out.to)
    return to_seller


@router.post("/chat")
def chat(body: ChatIn, seller: Seller) -> list[dict]:
    """Talk to the bot from the website. Returns the bot's replies (text, buttons, PDFs)."""
    return chat_as_seller(seller, body.text, body.button)


class OrderText(BaseModel):
    text: str  # e.g. "Ramesh Stores 9900000002 wants 24 mango pickle 200g by Friday"


@router.post("/orders")
def typed_order(body: OrderText, seller: Seller) -> list[dict]:
    """A typed order: same as forwarding it on WhatsApp. Reply = summary with YES/NO."""
    return chat_as_seller(seller, text=body.text)


@router.post("/orders/{order_id}/confirm")
def confirm_order(order_id: int, seller: Seller) -> list[dict]:
    """Same as tapping YES: reserves stock, then labels or a shortfall plan."""
    _own(order_id, seller)
    return chat_as_seller(seller, button=f"YES:{order_id}")


@router.post("/orders/{order_id}/approve")
def approve_order(order_id: int, seller: Seller) -> list[dict]:
    """Same as tapping APPROVE: labels approved, buyer gets label + note."""
    _own(order_id, seller)
    return chat_as_seller(seller, button=f"APPROVE:{order_id}")


@router.get("/orders")
def list_orders(
    seller: Seller,
    date_from: str | None = Query(None, alias="from"),
    date_to: str | None = Query(None, alias="to"),
) -> list[dict]:
    """Orders by delivery date, with items (sale price vs MRP), buyer and label links."""
    sql = """
        SELECT o.*, b.name AS buyer_name, b.phone AS buyer_phone
        FROM orders o LEFT JOIN buyers b ON b.id = o.buyer_id
        WHERE o.seller_id = ?
    """
    args: list = [seller["id"]]
    if date_from:
        sql += " AND o.delivery_date >= ?"
        args.append(date_from)
    if date_to:
        sql += " AND o.delivery_date <= ?"
        args.append(date_to)
    sql += " ORDER BY o.delivery_date, o.id"

    with get_conn() as conn:
        orders = [dict(r) for r in conn.execute(sql, args).fetchall()]
        for order in orders:
            order["items"] = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT oi.id, oi.quantity, oi.sale_price_paise, p.name AS product,
                           ps.label AS pack, ps.mrp_paise
                    FROM order_items oi
                    JOIN products p ON p.id = oi.product_id
                    JOIN pack_sizes ps ON ps.id = oi.pack_size_id
                    WHERE oi.order_id = ? ORDER BY oi.id
                    """,
                    (order["id"],),
                ).fetchall()
            ]
            order["total_paise"] = sum(
                i["quantity"] * i["sale_price_paise"] for i in order["items"]
            )
            order["labels"] = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT l.id, l.pdf_path, l.qr_url, l.approved_at FROM labels l
                    JOIN order_items oi ON oi.id = l.order_item_id WHERE oi.order_id = ?
                    """,
                    (order["id"],),
                ).fetchall()
            ]
    return orders


def _own(order_id: int, seller) -> None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM orders WHERE id = ? AND seller_id = ?", (order_id, seller["id"])
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Order not found.")


@router.get("/labels/{label_id}/pdf")
def download_label_pdf(label_id: int, seller: Seller) -> FileResponse:
    """Download the generated PDF for one label owned by the authenticated seller."""
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT l.id, l.pdf_path, o.seller_id
            FROM labels l
            JOIN order_items oi ON oi.id = l.order_item_id
            JOIN orders o ON o.id = oi.order_id
            WHERE l.id = ?
            """,
            (label_id,),
        ).fetchone()

    if row is None:
        raise HTTPException(404, "Label not found.")
    if row["seller_id"] != seller["id"]:
        raise HTTPException(403, "Access denied.")

    raw_path = row["pdf_path"]
    if not raw_path or not isinstance(raw_path, str):
        raise HTTPException(404, "Label file not found.")

    labels_root = label_mod.LABELS_DIR.resolve()
    try:
        pdf_path = Path(raw_path).resolve()
    except OSError as exc:
        raise HTTPException(404, "Label file not found.") from exc

    if (
        not pdf_path.is_relative_to(labels_root)
        or pdf_path == labels_root
        or pdf_path.suffix.lower() != ".pdf"
        or not pdf_path.is_file()
    ):
        raise HTTPException(404, "Label file not found.")

    return FileResponse(path=pdf_path, media_type="application/pdf", filename=pdf_path.name)
