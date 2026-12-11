"""Database reads and writes the orchestrator needs. Private to orchestrator/.

Stock, batches and labels are NOT written here: those go through tools/ and labels/.
"""

import json
from datetime import datetime

from app.db import get_conn
from app.models import CertificateRead, FssaiType, OrderStatus, ProductRef

# --- conversation state ------------------------------------------------------


def get_state(phone: str) -> tuple[str, dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT state, context FROM conversation_state WHERE phone = ?", (phone,)
        ).fetchone()
    if row is None:
        return "idle", {}
    return row["state"], json.loads(row["context"] or "{}")


def set_state(phone: str, state: str, context: dict | None = None) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO conversation_state (phone, state, context, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(phone) DO UPDATE SET
                state = excluded.state, context = excluded.context,
                updated_at = excluded.updated_at
            """,
            (phone, state, json.dumps(context or {}), datetime.now().isoformat(timespec="seconds")),
        )


# --- sellers and products ----------------------------------------------------


def seller_by_phone(phone: str):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM sellers WHERE phone = ?", (phone,)).fetchone()


def product_refs(seller_id: int) -> list[ProductRef]:
    with get_conn() as conn:
        products = conn.execute(
            "SELECT id, name FROM products WHERE seller_id = ? ORDER BY id", (seller_id,)
        ).fetchall()
        refs = []
        for p in products:
            labels = conn.execute(
                "SELECT label FROM pack_sizes WHERE product_id = ? ORDER BY id", (p["id"],)
            ).fetchall()
            refs.append(
                ProductRef(product_id=p["id"], name=p["name"], pack_sizes=[r[0] for r in labels])
            )
    return refs


def product(product_id: int):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()


def pack_size(product_id: int, label: str):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM pack_sizes WHERE product_id = ? AND label = ?", (product_id, label)
        ).fetchone()


def save_certificate(seller_id: int, read: CertificateRead) -> None:
    """Save what was read from the certificate photo (only fields that were read)."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE sellers SET fssai_number = ? WHERE id = ?", (read.fssai_number, seller_id)
        )
        if read.fssai_type != FssaiType.unknown:
            conn.execute(
                "UPDATE sellers SET fssai_type = ? WHERE id = ?",
                (read.fssai_type.value, seller_id),
            )
        if read.valid_until:
            conn.execute(
                "UPDATE sellers SET fssai_valid_until = ? WHERE id = ?",
                (read.valid_until, seller_id),
            )


def set_fssai_verified(seller_id: int, ok: bool) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE sellers SET fssai_verified = ? WHERE id = ?", (int(ok), seller_id))


# --- buyers and orders -------------------------------------------------------


def upsert_buyer(seller_id: int, name: str, phone: str) -> int:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM buyers WHERE seller_id = ? AND phone = ?", (seller_id, phone)
        ).fetchone()
        if row:
            conn.execute("UPDATE buyers SET name = ? WHERE id = ?", (name, row["id"]))
            return row["id"]
        return conn.execute(
            "INSERT INTO buyers (seller_id, name, phone) VALUES (?, ?, ?)",
            (seller_id, name, phone),
        ).lastrowid


def create_order(
    seller_id: int,
    buyer_id: int | None,
    delivery_date: str,
    lines: list[tuple[int, int, int, int]],
    status: OrderStatus,
    channel: str = "whatsapp",
) -> int:
    """lines = [(product_id, pack_size_id, quantity, sale_price_paise), ...]"""
    with get_conn() as conn:
        order_id = conn.execute(
            """
            INSERT INTO orders (seller_id, buyer_id, channel, delivery_date, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                seller_id,
                buyer_id,
                channel,
                delivery_date,
                status.value,
                datetime.now().isoformat(timespec="seconds"),
            ),
        ).lastrowid
        conn.executemany(
            """
            INSERT INTO order_items (order_id, product_id, pack_size_id, quantity, sale_price_paise)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(order_id, *line) for line in lines],
        )
    return order_id


def order(order_id: int, seller_id: int):
    """The order, only if it belongs to this seller."""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM orders WHERE id = ? AND seller_id = ?", (order_id, seller_id)
        ).fetchone()


def order_lines(order_id: int) -> list:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT oi.*, p.name AS product_name, p.story, ps.label AS pack_label
            FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            JOIN pack_sizes ps ON ps.id = oi.pack_size_id
            WHERE oi.order_id = ? ORDER BY oi.id
            """,
            (order_id,),
        ).fetchall()


def buyer(buyer_id: int):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM buyers WHERE id = ?", (buyer_id,)).fetchone()


def set_order_buyer(order_id: int, buyer_id: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE orders SET buyer_id = ? WHERE id = ?", (buyer_id, order_id))


def set_order_status(order_id: int, status: OrderStatus) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status.value, order_id))


def short_orders(seller_id: int) -> list:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM orders WHERE seller_id = ? AND status = ? ORDER BY delivery_date, id",
            (seller_id, OrderStatus.short.value),
        ).fetchall()


def order_labels(order_id: int) -> list:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT l.* FROM labels l
            JOIN order_items oi ON oi.id = l.order_item_id
            WHERE oi.order_id = ? ORDER BY l.id
            """,
            (order_id,),
        ).fetchall()


def approve_labels(order_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE labels SET approved_at = ?
            WHERE order_item_id IN (SELECT id FROM order_items WHERE order_id = ?)
            """,
            (datetime.now().isoformat(timespec="seconds"), order_id),
        )
