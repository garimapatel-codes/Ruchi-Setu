import json
from pathlib import Path

from app.db import get_conn
from app.models import NutritionPer100g

REFERENCE_FILE = Path(__file__).resolve().parents[3] / "data" / "nutrition_reference.json"


OIL_DENSITY_G_PER_ML = 0.91  # cooking oils weigh about 0.91 g per ml


def to_grams(quantity, unit, key, values=None):
    """Turn a recipe amount into grams. Returns None if we can't (e.g. 'pcs')."""
    if unit == "kg":
        return quantity * 1000
    if unit == "g":
        return quantity
    if unit in ("l", "ml"):
        density = (values or {}).get("density_g_per_ml")
        if density is None:
            density = OIL_DENSITY_G_PER_ML if "oil" in key else 1.0
        ml = quantity * 1000 if unit == "l" else quantity
        return ml * density
    return None


def resolve_key(name: str, key: str | None = None) -> str | None:
    """Find the IFCT reference entry for an ingredient, or None if there is none.

    Tries the given key, then the name itself ("ragi flour" -> "ragi_flour"),
    then the everyday names in the file's "_aliases" ("atta" -> "wheat_flour").
    Never guesses beyond that: an unknown ingredient leaves nutrition unknown.
    """
    with REFERENCE_FILE.open(encoding="utf-8") as file:
        reference = json.load(file)
    aliases = reference.get("_aliases", {})
    plain = " ".join((name or "").lower().replace("_", " ").split())
    candidates = [key, plain.replace(" ", "_"), aliases.get(plain)]
    if plain.endswith("s"):  # "lemons", "almonds"
        candidates += [plain[:-1].replace(" ", "_"), aliases.get(plain[:-1])]
    for candidate in candidates:
        if candidate and not candidate.startswith("_") and candidate in reference:
            return candidate
    return None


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

        grams = to_grams(quantity, unit, key, values)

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
