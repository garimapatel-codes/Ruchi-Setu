from datetime import date, timedelta

from app.db import get_conn
from app.models import Batch


def make_batch_no(product_code: str, made_on: str, seq: int) -> str:
    """Build a batch number: RS-{CODE}-{YYMMDD}-{NN}."""
    yy, mm, dd = made_on[2:4], made_on[5:7], made_on[8:10]
    return f"RS-{product_code.upper()}-{yy}{mm}{dd}-{seq:02d}"


def create_batch(product_id: int, pack_size_id: int, qty: int, made_on: str) -> Batch:
    """Create a batch; best_before = made_on + shelf_life_days. Refuse if shelf life unknown."""

    if qty <= 0:
        raise ValueError("Quantity must be greater than zero.")

    try:
        made_date = date.fromisoformat(made_on)
    except ValueError:
        raise ValueError("Manufacturing date must be in YYYY-MM-DD format.") from None

    with get_conn() as conn:
        product = conn.execute(
            "SELECT code, shelf_life_days FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()

        if product is None:
            raise ValueError("Product not found.")

        shelf_life = product["shelf_life_days"]

        if shelf_life is None or shelf_life <= 0:
            raise ValueError("Shelf life is missing or invalid.")

        pack = conn.execute(
            "SELECT id FROM pack_sizes WHERE id = ? AND product_id = ?",
            (pack_size_id, product_id),
        ).fetchone()

        if pack is None:
            raise ValueError("Pack size does not belong to this product.")

        best_before = (made_date + timedelta(days=shelf_life)).isoformat()

        prefix = f"RS-{product['code'].upper()}-{made_on[2:4]}{made_on[5:7]}{made_on[8:10]}-"

        existing = conn.execute(
            "SELECT batch_no FROM batches WHERE batch_no LIKE ?",
            (prefix + "%",),
        ).fetchall()

        seq = (
            max(
                (int(row["batch_no"].split("-")[-1]) for row in existing),
                default=0,
            )
            + 1
        )

        batch_no = make_batch_no(product["code"], made_on, seq)

        cursor = conn.execute(
            """
            INSERT INTO batches (
                batch_no, product_id, pack_size_id,
                made_on, best_before, qty_made, qty_left
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (batch_no, product_id, pack_size_id, made_on, best_before, qty, qty),
        )

        row = conn.execute(
            "SELECT * FROM batches WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()

        return Batch(**dict(row))
