
import json
from pathlib import Path

from app.db import get_conn
from app.models import NutritionPer100g

REFERENCE_FILE = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "nutrition_reference.json"
)


def estimate(product_id: int) -> NutritionPer100g:
    """Estimate nutrition per 100 g using verified reference values."""

    with get_conn() as conn:
        product = conn.execute(
            "SELECT ingredients_json, batch_yield_g FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()

    if product is None:
        raise ValueError("Product not found.")

    batch_yield = product["batch_yield_g"]

    if not batch_yield or batch_yield <= 0:
        raise ValueError("Product batch yield is missing or invalid.")

    ingredients = json.loads(product["ingredients_json"])

    with REFERENCE_FILE.open(encoding="utf-8") as file:
        reference = json.load(file)

    fields = reference["_fields"]
    totals = {field: 0.0 for field in fields}
    complete = {field: True for field in fields}

    for ingredient in ingredients:
        name = ingredient["name"]
        key = ingredient.get("nutrition_key")

        if not key or key not in reference:
            raise ValueError(f"Nutrition reference key missing for {name}.")

        values = reference[key]
        quantity = ingredient["qty_per_batch"]
        unit = ingredient["unit"].lower()

        if unit == "kg":
            grams = quantity * 1000
        elif unit == "g":
            grams = quantity
        else:
            grams = None

        for field in fields:
            value = values.get(field) if isinstance(values, dict) else None

            if value is None or grams is None:
                complete[field] = False
            else:
                totals[field] += grams * value / 100

    result = {}

    for field in fields:
        if complete[field]:
            result[field] = totals[field] * 100 / batch_yield
        else:
            result[field] = None

    return NutritionPer100g(**result)
