"""Website API: live stock, adding a batch, batch lookup (SRS FR-40, FR-42)."""

from datetime import date

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import Seller
from app.db import get_conn
from app.orchestrator import store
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
    return batch.model_dump()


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
