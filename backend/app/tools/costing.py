import json
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal

from app.db import get_conn
from app.models import CostBreakdown


def money(value: Decimal) -> int:
    """Round money to the nearest paise."""
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def cost_per_pack(pack_size_id: int) -> CostBreakdown:
    """Calculate the cost and suggested minimum price of one pack."""

    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT
                p.ingredients_json,
                ps.units_per_batch,
                ps.mrp_paise,
                cs.packaging_paise,
                cs.fuel_paise,
                cs.labour_paise,
                cs.margin_percent
            FROM pack_sizes ps
            JOIN products p ON p.id = ps.product_id
            JOIN cost_settings cs ON cs.pack_size_id = ps.id
            WHERE ps.id = ?
            """,
            (pack_size_id,),
        ).fetchone()

        if row is None:
            raise ValueError("Pack size or cost settings not found.")

        units = row["units_per_batch"]

        if units <= 0:
            raise ValueError("Units per batch must be greater than zero.")

        ingredients = json.loads(row["ingredients_json"])
        batch_cost = Decimal("0")

        for ingredient in ingredients:
            cost = ingredient["cost_per_unit_paise"]

            if cost is None:
                raise ValueError(f"Cost missing for ingredient: {ingredient['name']}")

            quantity = Decimal(str(ingredient["qty_per_batch"]))
            batch_cost += quantity * Decimal(str(cost))

        ingredients_paise = money(batch_cost / Decimal(str(units)))

        packaging = row["packaging_paise"]
        fuel = row["fuel_paise"]
        labour = row["labour_paise"]

        total = ingredients_paise + packaging + fuel + labour

        margin = Decimal(str(row["margin_percent"]))
        # Suggested minimum price, rounded UP to the next whole rupee (SRS FR-16)
        raw = Decimal(total) * (1 + margin / Decimal("100"))
        suggested = int((raw / 100).to_integral_value(rounding=ROUND_CEILING)) * 100

        mrp = row["mrp_paise"]
        profit = mrp - total if mrp is not None else None

        return CostBreakdown(
            pack_size_id=pack_size_id,
            ingredients_paise=ingredients_paise,
            packaging_paise=packaging,
            fuel_paise=fuel,
            labour_paise=labour,
            total_paise=total,
            suggested_min_price_paise=suggested,
            mrp_paise=mrp,
            profit_at_mrp_paise=profit,
        )
