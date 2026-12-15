from app.db import get_conn
from app.models import Allocation, Batch, ItemReserve, ReserveResult


def reserve(order_id: int) -> ReserveResult:
    """Reserve jars for every order item, oldest batch first, skip expired.

    Safe to call again for the same order: any earlier reservation is put
    back first, so jars are never taken twice.
    """

    release(order_id)

    with get_conn() as conn:
        order = conn.execute(
            "SELECT delivery_date FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()

        if order is None:
            raise ValueError("Order not found.")

        items = conn.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY id",
            (order_id,),
        ).fetchall()

        results = []

        for item in items:
            remaining = item["quantity"]
            allocations = []

            batches = conn.execute(
                """
                SELECT * FROM batches
                WHERE product_id = ?
                  AND pack_size_id = ?
                  AND qty_left > 0
                  AND best_before >= ?
                ORDER BY made_on, id
                """,
                (
                    item["product_id"],
                    item["pack_size_id"],
                    order["delivery_date"],
                ),
            ).fetchall()

            for batch in batches:
                if remaining == 0:
                    break

                taken = min(remaining, batch["qty_left"])

                conn.execute(
                    "UPDATE batches SET qty_left = qty_left - ? WHERE id = ?",
                    (taken, batch["id"]),
                )

                conn.execute(
                    """
                    INSERT INTO order_allocations (order_item_id, batch_id, qty)
                    VALUES (?, ?, ?)
                    """,
                    (item["id"], batch["id"], taken),
                )

                allocations.append(
                    Allocation(
                        batch_id=batch["id"],
                        batch_no=batch["batch_no"],
                        qty=taken,
                    )
                )

                remaining -= taken

            results.append(
                ItemReserve(
                    order_item_id=item["id"],
                    allocations=allocations,
                    short_qty=remaining,
                )
            )

        return ReserveResult(order_id=order_id, items=results)


def release(order_id: int) -> None:
    """Undo a reservation when an order is cancelled."""

    with get_conn() as conn:
        allocations = conn.execute(
            """
            SELECT oa.batch_id, oa.qty
            FROM order_allocations oa
            JOIN order_items oi ON oi.id = oa.order_item_id
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchall()

        for allocation in allocations:
            conn.execute(
                "UPDATE batches SET qty_left = qty_left + ? WHERE id = ?",
                (allocation["qty"], allocation["batch_id"]),
            )

        conn.execute(
            """
            DELETE FROM order_allocations
            WHERE order_item_id IN (
                SELECT id FROM order_items WHERE order_id = ?
            )
            """,
            (order_id,),
        )


def current_stock(seller_id: int) -> list[Batch]:
    """All batches with qty_left > 0, oldest first."""

    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT b.*
            FROM batches b
            JOIN products p ON p.id = b.product_id
            WHERE p.seller_id = ? AND b.qty_left > 0
            ORDER BY b.made_on, b.id
            """,
            (seller_id,),
        ).fetchall()

        return [Batch(**dict(row)) for row in rows]
