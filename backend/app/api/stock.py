"""Website API: live stock, adding a batch, batch lookup (SRS FR-40, FR-42)."""

from datetime import date, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import Seller
from app.db import get_conn
from app.models import OrderStatus
from app.orchestrator import low_stock, store
from app.tools import batches, stock

router = APIRouter(prefix="/api", tags=["stock"])


class BatchIn(BaseModel):
    product_id: int
    pack_size_id: int
    qty: int = Field(gt=0)
    made_on: str  # YYYY-MM-DD


@router.get("/stock")
def live_stock(seller: Seller) -> list[dict]:
    """Batches with jars left, oldest first. `days_left` < 15 should show in orange."""
    names = _names(seller["id"])
    today = date.today()
    rows = []
    for b in stock.current_stock(seller["id"]):
        product, pack = names.get(b.pack_size_id, ("?", "?"))
        days_left = (date.fromisoformat(b.best_before) - today).days
        rows.append({**b.model_dump(), "product": product, "pack": pack, "days_left": days_left})
    return rows


def _reevaluate_short_orders(seller_id: int, product_id: int) -> list[int]:
    """Re-check outstanding Stock Shortage orders for `product_id`, oldest delivery first.

    Fully covered orders return to ``awaiting_confirm`` (Waiting for confirm) with
    their stock reserved; they are never auto-confirmed or dispatched.
    """
    updated_ids: list[int] = []
    for order in store.short_orders(seller_id):
        lines = store.order_lines(order["id"])
        if not any(line["product_id"] == product_id for line in lines):
            continue
        reserve = stock.reserve(order["id"])
        if reserve.fully_covered:
            store.set_order_status(order["id"], OrderStatus.awaiting_confirm)
            updated_ids.append(order["id"])
    return updated_ids


@router.post("/batches", status_code=201)
def add_batch(body: BatchIn, seller: Seller) -> dict:
    """Log new stock (same as 'made 30 jars today' on WhatsApp)."""
    product = store.product(body.product_id)
    if product is None or product["seller_id"] != seller["id"]:
        raise HTTPException(404, "Product not found.")
    if not product["shelf_life_days"]:
        raise HTTPException(422, "Add the product's shelf life first: it is never guessed.")
    try:
        date.fromisoformat(body.made_on)
        batch = batches.create_batch(body.product_id, body.pack_size_id, body.qty, body.made_on)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    _reevaluate_short_orders(seller["id"], body.product_id)
    low_stock.new_alerts(seller["id"], date.today().isoformat())  # topped up: warn again later
    with get_conn() as conn:
        refreshed = conn.execute("SELECT * FROM batches WHERE id = ?", (batch.id,)).fetchone()
    return dict(refreshed) if refreshed is not None else batch.model_dump()


class BatchCorrection(BaseModel):
    qty_left: int = Field(ge=0)
    reason: str | None = None


@router.patch("/batches/{batch_id}")
def correct_batch(batch_id: int, body: BatchCorrection, seller: Seller) -> dict:
    """Fix the jars left in a batch after a physical count (spoilt, broken, miscounted)."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT b.* FROM batches b JOIN products p ON p.id = b.product_id"
            " WHERE b.id = ? AND p.seller_id = ?",
            (batch_id, seller["id"]),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Batch not found.")
        conn.execute(
            "UPDATE batches SET qty_left = ?, qty_made = MAX(qty_made, ?) WHERE id = ?",
            (body.qty_left, body.qty_left, batch_id),
        )
        conn.execute(
            "INSERT INTO stock_adjustments (batch_id, old_qty, new_qty, reason, created_at)"
            " VALUES (?, ?, ?, ?, ?)",
            (
                batch_id,
                row["qty_left"],
                body.qty_left,
                (body.reason or "").strip() or None,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
    if body.qty_left > row["qty_left"]:
        _reevaluate_short_orders(seller["id"], row["product_id"])
    with get_conn() as conn:
        updated_qty = conn.execute(
            "SELECT qty_left FROM batches WHERE id = ?", (batch_id,)
        ).fetchone()["qty_left"]
    alert = _low_stock_alert(seller)
    return {
        "id": batch_id,
        "batch_no": row["batch_no"],
        "qty_left": updated_qty,
        "low_stock_alert": alert,
    }


def _low_stock_alert(seller) -> str | None:
    """Warn once (on the website and by chat) about packs that just went below their level."""
    items = low_stock.new_alerts(seller["id"], date.today().isoformat())
    if not items:
        return None
    text = low_stock.alert_text(items)
    try:
        from app.models import OutboundKind, OutboundMessage
        from app.notify import deliver

        deliver(OutboundMessage(to=seller["phone"], kind=OutboundKind.text, text=text))
    except Exception:  # noqa: BLE001 - no chat app may be connected; the page still shows it
        pass
    return text


class AlertLevel(BaseModel):
    alert_below: int = Field(ge=0, le=100000)


@router.get("/stock/levels")
def stock_levels(seller: Seller) -> list[dict]:
    """Sellable jars per pack (not past best-before) and each pack's low-stock level."""
    return [
        {
            "pack_size_id": i.pack_size_id,
            "product_id": i.product_id,
            "product": i.product,
            "pack": i.pack,
            "sellable": i.sellable,
            "expired": i.expired,
            "alert_below": i.alert_below,
            "low": i.low,
        }
        for i in low_stock.summary(seller["id"], date.today().isoformat())
    ]


@router.put("/stock/levels/{pack_size_id}")
def set_stock_level(pack_size_id: int, body: AlertLevel, seller: Seller) -> dict:
    pack = store.pack_size_by_id(pack_size_id)
    product = store.product(pack["product_id"]) if pack else None
    if product is None or product["seller_id"] != seller["id"]:
        raise HTTPException(404, "Pack not found.")
    low_stock.set_level(pack_size_id, body.alert_below)
    return {
        "pack_size_id": pack_size_id,
        "alert_below": body.alert_below,
        "low_stock_alert": _low_stock_alert(seller),
    }


@router.get("/stock/history")
def stock_history(seller: Seller) -> list[dict]:
    """New batches and corrections, newest first (for the Stock page)."""
    with get_conn() as conn:
        added = conn.execute(
            "SELECT b.id AS batch_id, b.batch_no, p.name AS product, ps.label AS pack,"
            " 'added' AS kind, 0 AS old_qty, b.qty_made AS new_qty, NULL AS reason,"
            " b.made_on AS at"
            " FROM batches b JOIN products p ON p.id = b.product_id"
            " JOIN pack_sizes ps ON ps.id = b.pack_size_id WHERE p.seller_id = ?",
            (seller["id"],),
        ).fetchall()
        fixed = conn.execute(
            "SELECT a.batch_id, b.batch_no, p.name AS product, ps.label AS pack,"
            " 'corrected' AS kind, a.old_qty, a.new_qty, a.reason, a.created_at AS at"
            " FROM stock_adjustments a JOIN batches b ON b.id = a.batch_id"
            " JOIN products p ON p.id = b.product_id"
            " JOIN pack_sizes ps ON ps.id = b.pack_size_id WHERE p.seller_id = ?",
            (seller["id"],),
        ).fetchall()
    rows = [dict(r) for r in [*added, *fixed]]
    return sorted(rows, key=lambda r: r["at"], reverse=True)


@router.get("/batches/{batch_no}")
def batch_lookup(batch_no: str, seller: Seller) -> dict:
    """One batch and every order + buyer that received jars from it (traceability)."""
    with get_conn() as conn:
        batch = conn.execute(
            """
            SELECT b.*, p.name AS product, ps.label AS pack
            FROM batches b
            JOIN products p ON p.id = b.product_id
            JOIN pack_sizes ps ON ps.id = b.pack_size_id
            WHERE b.batch_no = ? AND p.seller_id = ?
            """,
            (batch_no, seller["id"]),
        ).fetchone()
        if batch is None:
            raise HTTPException(404, "Batch not found.")
        used_by = conn.execute(
            """
            SELECT o.id AS order_id, o.delivery_date, o.status, oa.qty,
                   bu.name AS buyer_name, bu.phone AS buyer_phone
            FROM order_allocations oa
            JOIN order_items oi ON oi.id = oa.order_item_id
            JOIN orders o ON o.id = oi.order_id
            LEFT JOIN buyers bu ON bu.id = o.buyer_id
            WHERE oa.batch_id = ?
            ORDER BY o.delivery_date
            """,
            (batch["id"],),
        ).fetchall()
    return {**dict(batch), "orders": [dict(r) for r in used_by]}


def _names(seller_id: int) -> dict[int, tuple[str, str]]:
    """pack_size_id -> (product name, pack label)."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT ps.id, p.name, ps.label FROM pack_sizes ps
            JOIN products p ON p.id = ps.product_id WHERE p.seller_id = ?
            """,
            (seller_id,),
        ).fetchall()
    return {r["id"]: (r["name"], r["label"]) for r in rows}
