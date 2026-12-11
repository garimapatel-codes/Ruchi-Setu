import json
import math
from collections import defaultdict
from datetime import date, timedelta

from app.db import get_conn
from app.models import IngredientNeed, ReserveResult, ShortfallLine, ShortfallPlan


def plan(order_id: int, reserve: ReserveResult) -> ShortfallPlan:
    """Calculate batches, ingredient requirements and the buyer delay draft."""

    if reserve.order_id != order_id:
        raise ValueError("Reservation does not match the order.")

    lines = []
    ingredient_totals = defaultdict(float)
    ingredient_units = {}

    with get_conn() as conn:
        for item in reserve.items:
            if item.short_qty <= 0:
                continue

            row = conn.execute(
                """
                SELECT p.name, p.ingredients_json, ps.label,
                       ps.units_per_batch
                FROM order_items oi
                JOIN products p ON p.id = oi.product_id
                JOIN pack_sizes ps ON ps.id = oi.pack_size_id
                WHERE oi.id = ? AND oi.order_id = ?
                """,
                (item.order_item_id, order_id),
            ).fetchone()

            if row is None:
                raise ValueError("Order item not found.")

            units = row["units_per_batch"]

            if units is None or units <= 0:
                raise ValueError("Invalid units per batch.")

            batches = math.ceil(item.short_qty / units)

            lines.append(
                ShortfallLine(
                    order_item_id=item.order_item_id,
                    product_name=row["name"],
                    pack_size_label=row["label"],
                    short_qty=item.short_qty,
                    batches_needed=batches,
                )
            )

            ingredients = json.loads(row["ingredients_json"])

            for ingredient in ingredients:
                name = ingredient["name"]
                unit = ingredient["unit"]
                quantity = float(ingredient["qty_per_batch"]) * batches

                if name in ingredient_units and ingredient_units[name] != unit:
                    raise ValueError(f"Conflicting units for {name}.")

                ingredient_units[name] = unit
                ingredient_totals[name] += quantity

    if not lines:
        raise ValueError("No stock shortfall found for this order.")

    ingredient_needs = [
        IngredientNeed(
            name=name,
            qty=round(quantity, 3),
            unit=ingredient_units[name],
        )
        for name, quantity in ingredient_totals.items()
    ]

    ready_by = date.today() + timedelta(days=1)

    message = (
        f"Hello! We need a little extra time to prepare your order. "
        f"We expect it to be ready by {ready_by.strftime('%d %b %Y')}. "
        f"Thank you for your patience!"
    )

    return ShortfallPlan(
        order_id=order_id,
        lines=lines,
        ingredients=ingredient_needs,
        ready_by=ready_by.isoformat(),
        delay_message_draft=message,
    )
