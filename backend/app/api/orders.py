"""Website API: orders and the bot chat (SRS FR-6, FR-41).

The website uses the SAME orchestrator as WhatsApp: a typed order or a button press on
the website is turned into the same message the seller would send on WhatsApp.
Replies meant for the seller come back as JSON; messages for buyers are sent on WhatsApp.
"""

import logging
from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator

from app.agents.intake import normalise_phone
from app.api.deps import Seller
from app.db import get_conn
from app.labels import label as label_mod
from app.models import FssaiNotVerified, InboundKind, InboundMessage, OrderStatus, OutboundMessage
from app.notify import deliver
from app.orchestrator import handle_message, store
from app.orchestrator.out import ask, nice_date, rupees
from app.orchestrator.replies import say
from app.tools import fssai, stock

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
            reply = out.model_dump()
            if out.document_path:  # let the website download the label PDF
                with get_conn() as conn:
                    row = conn.execute(
                        "SELECT id FROM labels WHERE pdf_path = ? ORDER BY id DESC LIMIT 1",
                        (out.document_path,),
                    ).fetchone()
                reply["label_id"] = row["id"] if row else None
            to_seller.append(reply)
        else:  # buyer messages go out on WhatsApp (or to the seller's Telegram to forward)
            try:
                deliver(out, seller_phone=seller["phone"])
            except Exception:  # noqa: BLE001 - no chat app may be set up on this laptop
                log.warning("Could not send a message to buyer %s", out.to)
    return to_seller


@router.post("/chat")
def chat(body: ChatIn, seller: Seller) -> list[dict]:
    """Talk to the bot from the website. Returns the bot's replies (text, buttons, PDFs)."""
    return chat_as_seller(seller, body.text, body.button)


@router.post("/chat/voice")
async def chat_voice(audio: UploadFile, seller: Seller) -> dict:
    """Voice note from the website: transcribe it, then handle it like typed text."""
    from app.whatsapp import voice

    data = await audio.read()
    try:
        text = voice.transcribe_bytes(
            data, audio.filename or "voice.webm", hint=voice.hint_for_phone(seller["phone"])
        )
    except voice.VoiceError as exc:
        raise HTTPException(422, f"Could not understand the voice note: {exc}") from exc
    return {"transcript": text, "replies": chat_as_seller(seller, text=text)}


class OrderLineIn(BaseModel):
    product_id: int
    pack_size_id: int
    quantity: int = Field(gt=0)
    sale_price_paise: int | None = Field(default=None, gt=0)


class OrderIn(BaseModel):
    text: str | None = None
    buyer_name: str | None = None
    buyer_phone: str | None = None
    delivery_date: str | None = None
    items: list[OrderLineIn] = Field(default_factory=list)


@router.post("/orders")
def create_order(body: OrderIn, seller: Seller) -> list[dict]:
    """Create an order from either structured form fields or free-text intake."""
    if body.text and body.text.strip() and not body.items:
        return chat_as_seller(seller, text=body.text.strip())

    buyer_name = (body.buyer_name or "").strip()
    if not buyer_name:
        raise HTTPException(422, detail="Customer name is required.")

    buyer_phone = normalise_phone(body.buyer_phone)
    if not buyer_phone:
        raise HTTPException(
            422, detail="A valid 10-digit or 12-digit WhatsApp phone number is required."
        )

    delivery_date = (body.delivery_date or "").strip()
    try:
        date.fromisoformat(delivery_date)
    except ValueError as exc:
        raise HTTPException(422, detail="A valid delivery date (YYYY-MM-DD) is required.") from exc

    if not body.items:
        raise HTTPException(422, detail="At least one product item is required.")

    lines: list[tuple[int, int, int, int]] = []
    summary_parts: list[str] = []
    total_paise = 0

    for item in body.items:
        prod = store.product(item.product_id)
        if prod is None or prod["seller_id"] != seller["id"]:
            raise HTTPException(404, detail=f"Product {item.product_id} not found.")
        with get_conn() as conn:
            pack = conn.execute(
                "SELECT * FROM pack_sizes WHERE id = ? AND product_id = ?",
                (item.pack_size_id, item.product_id),
            ).fetchone()
        if pack is None:
            raise HTTPException(
                404, detail=f"Pack size {item.pack_size_id} not found for {prod['name']}."
            )
        if pack["mrp_paise"] is None:
            raise HTTPException(
                422, detail=f"Set an MRP for {prod['name']} ({pack['label']}) first."
            )
        sale_price = (
            item.sale_price_paise if item.sale_price_paise is not None else pack["mrp_paise"]
        )
        if sale_price > pack["mrp_paise"]:
            raise HTTPException(
                422,
                detail=(
                    f"Selling price ({rupees(sale_price)}) cannot exceed MRP "
                    f"({rupees(pack['mrp_paise'])}) for {prod['name']} ({pack['label']})."
                ),
            )
        lines.append((prod["id"], pack["id"], item.quantity, sale_price))
        summary_parts.append(f"{item.quantity} × {prod['name']} {pack['label']}")
        total_paise += item.quantity * sale_price

    buyer_id = store.upsert_buyer(seller["id"], buyer_name, buyer_phone)
    order_id = store.create_order(
        seller["id"],
        buyer_id,
        delivery_date,
        lines,
        OrderStatus.awaiting_confirm,
        channel="web",
    )
    msg = ask(
        seller["phone"],
        say(
            "order_summary",
            lines=" + ".join(summary_parts),
            buyer=buyer_name,
            date=nice_date(delivery_date),
            total=rupees(total_paise),
        ),
        ("YES", order_id),
        ("NO", order_id),
    )
    return [msg.model_dump()]


@router.post("/orders/{order_id}/confirm")
def confirm_order(order_id: int, seller: Seller) -> list[dict]:
    """Same as tapping YES: reserves stock, then labels or a shortfall plan."""
    order_row = _own(order_id, seller)
    if order_row["status"] != OrderStatus.awaiting_confirm.value:
        raise HTTPException(409, f"Order cannot be confirmed from status '{order_row['status']}'.")
    return chat_as_seller(seller, button=f"YES:{order_id}")


@router.post("/orders/{order_id}/approve")
def approve_order(order_id: int, seller: Seller) -> list[dict]:
    """Same as tapping APPROVE: labels approved, buyer gets label + note."""
    order_row = _own(order_id, seller)
    if order_row["status"] != OrderStatus.label_pending.value:
        raise HTTPException(409, f"Order cannot be approved from status '{order_row['status']}'.")
    return chat_as_seller(seller, button=f"APPROVE:{order_id}")


@router.post("/orders/{order_id}/cancel")
def cancel_order(order_id: int, seller: Seller) -> list[dict]:
    """Same as tapping NO on the order summary: the order is cancelled."""
    order_row = _own(order_id, seller)
    if order_row["status"] != OrderStatus.awaiting_confirm.value:
        raise HTTPException(409, f"Order cannot be cancelled from status '{order_row['status']}'.")
    return chat_as_seller(seller, button=f"NO:{order_id}")


@router.post("/orders/{order_id}/deliver")
def deliver_order(order_id: int, seller: Seller) -> list[dict]:
    """Seller marks an approved order as handed over to the buyer."""
    order_row = _own(order_id, seller)
    if order_row["status"] != OrderStatus.approved.value:
        raise HTTPException(
            409, f"Only approved orders can be delivered (this one is '{order_row['status']}')."
        )
    with get_conn() as conn:
        conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (OrderStatus.delivered.value, order_id),
        )
    return [{"kind": "text", "text": f"Order #{order_id} marked as delivered."}]


@router.post("/orders/{order_id}/redo")
def redo_order(order_id: int, seller: Seller) -> list[dict]:
    """Same as tapping REDO: release stock and ask seller what to fix."""
    order_row = _own(order_id, seller)
    if order_row["status"] != OrderStatus.label_pending.value:
        raise HTTPException(409, f"Order cannot be redone from status '{order_row['status']}'.")
    return chat_as_seller(seller, button=f"REDO:{order_id}")


@router.post("/orders/{order_id}/labels")
def generate_order_labels(order_id: int, seller: Seller) -> dict:
    """Generate FSSAI PDF labels for every batch allocated to this order."""
    order_row = _own(order_id, seller)
    if order_row["status"] in (OrderStatus.approved.value, OrderStatus.cancelled.value):
        raise HTTPException(
            409, f"Cannot generate labels for an order in status '{order_row['status']}'."
        )

    check = fssai.check(seller["id"])
    if not check.ok_to_label:
        raise HTTPException(
            400,
            detail={
                "message": "; ".join(check.missing) or "FSSAI verification required.",
                "missing": check.missing,
                "guidance": check.guidance,
            },
        )

    with get_conn() as conn:
        allocs = conn.execute(
            """
            SELECT oa.order_item_id, oa.batch_id, oa.qty, b.batch_no
            FROM order_allocations oa
            JOIN order_items oi ON oi.id = oa.order_item_id
            JOIN batches b ON b.id = oa.batch_id
            WHERE oi.order_id = ?
            ORDER BY oa.order_item_id, oa.batch_id
            """,
            (order_id,),
        ).fetchall()

    if not allocs and order_row and order_row["status"] == OrderStatus.awaiting_confirm.value:
        reserve = stock.reserve(order_id)
        if not reserve.fully_covered:
            raise HTTPException(409, detail="Insufficient stock to cover all items in this order.")
        with get_conn() as conn:
            allocs = conn.execute(
                """
                SELECT oa.order_item_id, oa.batch_id, oa.qty, b.batch_no
                FROM order_allocations oa
                JOIN order_items oi ON oi.id = oa.order_item_id
                JOIN batches b ON b.id = oa.batch_id
                WHERE oi.order_id = ?
                ORDER BY oa.order_item_id, oa.batch_id
                """,
                (order_id,),
            ).fetchall()

    if not allocs:
        raise HTTPException(409, detail="No batch allocations found for this order.")

    try:
        for alloc in allocs:
            label_mod.make_label(alloc["order_item_id"], alloc["batch_id"])
    except FssaiNotVerified as exc:
        raise HTTPException(400, detail={"message": str(exc), "guidance": check.guidance}) from exc
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc

    if order_row and order_row["status"] == OrderStatus.awaiting_confirm.value:
        store.set_order_status(order_id, OrderStatus.label_pending)

    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT l.id, l.order_item_id, l.batch_id, b.batch_no, l.qr_url, l.approved_at
            FROM labels l
            JOIN order_items oi ON oi.id = l.order_item_id
            JOIN batches b ON b.id = l.batch_id
            WHERE oi.order_id = ?
            ORDER BY l.id
            """,
            (order_id,),
        ).fetchall()

    labels = [{**dict(r), "download_url": f"/api/labels/{r['id']}/pdf"} for r in rows]
    return {"order_id": order_id, "labels": labels}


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
            order["allocations"] = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT oa.order_item_id, oa.batch_id, b.batch_no, oa.qty
                    FROM order_allocations oa
                    JOIN order_items oi ON oi.id = oa.order_item_id
                    JOIN batches b ON b.id = oa.batch_id
                    WHERE oi.order_id = ?
                    ORDER BY oa.order_item_id, oa.batch_id
                    """,
                    (order["id"],),
                ).fetchall()
            ]
            order["labels"] = [
                {**dict(r), "download_url": f"/api/labels/{r['id']}/pdf"}
                for r in conn.execute(
                    """
                    SELECT l.id, l.order_item_id, l.batch_id, b.batch_no,
                           l.qr_url, l.approved_at
                    FROM labels l
                    JOIN order_items oi ON oi.id = l.order_item_id
                    JOIN batches b ON b.id = l.batch_id
                    WHERE oi.order_id = ?
                    ORDER BY l.id
                    """,
                    (order["id"],),
                ).fetchall()
            ]
    return orders


def _own(order_id: int, seller):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM orders WHERE id = ? AND seller_id = ?", (order_id, seller["id"])
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Order not found.")
    return row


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
