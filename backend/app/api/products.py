"""Website API: products, cost per pack vs MRP, nutrition (SRS FR-39).

Costing and nutrition come from tools/ (the same code WhatsApp uses), never the browser.
"""

import json
import sqlite3
from contextlib import closing
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path
from pydantic import BaseModel, Field

from app.agents import run_setup
from app.api.deps import Seller
from app.db import get_conn
from app.models import Ingredient, NutritionPer100g, PackSizeIn, SetupResult
from app.orchestrator import store
from app.orchestrator.product_setup import add_story_and_nutrition
from app.tools import costing, nutrition

router = APIRouter(prefix="/api/products", tags=["products"])


class ProductIn(BaseModel):
    """The website's add-product form. Money in paise, quantities in kg / l / pcs."""

    name: str
    veg: bool = True
    ingredients: list[Ingredient]
    allergens: list[str] = Field(default_factory=list)
    pack_sizes: list[PackSizeIn]
    shelf_life_days: int = Field(gt=0)  # required: never guessed
    storage_instructions: str | None = None
    batch_yield_g: int | None = None
    packaging_paise: int = 0  # jar/packet + label, per pack
    fuel_paise: int = 0  # gas, per pack
    labour_paise: int = 0  # her time, per pack


class RecipeIn(BaseModel):
    text: str


def _cost(pack_size_id: int) -> dict:
    try:
        return costing.cost_per_pack(pack_size_id).model_dump()
    except ValueError as exc:  # e.g. an ingredient without a price
        return {"error": str(exc)}


def product_json(product_id: int) -> dict:
    product = store.product_model(product_id).model_dump()
    with get_conn() as conn:
        row = conn.execute(
            "SELECT nutrition_is_estimate, prices_confirmed FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        settings = {
            r["pack_size_id"]: dict(r)
            for r in conn.execute(
                "SELECT cs.* FROM cost_settings cs JOIN pack_sizes ps"
                " ON ps.id = cs.pack_size_id WHERE ps.product_id = ?",
                (product_id,),
            )
        }
    product["nutrition_is_estimate"] = bool(row["nutrition_is_estimate"])
    product["prices_confirmed"] = bool(row["prices_confirmed"])
    for pack in product["pack_sizes"]:
        pack["cost"] = _cost(pack["id"])
        s = settings.get(pack["id"], {})
        pack["packaging_paise"] = s.get("packaging_paise", 0)
        pack["fuel_paise"] = s.get("fuel_paise", 0)
        pack["labour_paise"] = s.get("labour_paise", 0)
        pack["margin_percent"] = s.get("margin_percent", 20)
    return product


@router.get("")
def list_products(seller: Seller) -> list[dict]:
    """All of the seller's products, each pack size with its cost breakdown."""
    return [product_json(ref.product_id) for ref in store.product_refs(seller["id"])]


@router.get("/{product_id}")
def get_product(product_id: int, seller: Seller) -> dict:
    _own(product_id, seller)
    return product_json(product_id)


@router.post("/read-recipe")
def read_recipe(body: RecipeIn, seller: Seller) -> SetupResult:
    """Free-text recipe -> form fields to pre-fill (1 AI call). Nothing is saved.

    `missing_fields` says what the seller still has to type in.
    """
    return run_setup(body.text)


@router.post("", status_code=201)
def add_product(body: ProductIn, seller: Seller) -> dict:
    """Save a product from the form, then add the buyer note + nutrition estimate."""
    missing = [p.label for p in body.pack_sizes if not p.mrp_paise or not p.units_per_batch]
    if not body.pack_sizes or missing:
        raise HTTPException(422, f"Each pack size needs an MRP and packs per batch: {missing}")
    draft = SetupResult(
        **body.model_dump(exclude={"packaging_paise", "fuel_paise", "labour_paise"})
    )
    product_id = store.save_product(
        seller["id"], draft, [body.packaging_paise, body.fuel_paise, body.labour_paise]
    )
    add_story_and_nutrition(seller, product_id)
    return product_json(product_id)


class IngredientPrice(BaseModel):
    index: int = Field(ge=0)  # position in the recipe list
    cost_per_unit_paise: int = Field(ge=0)  # price per kg, per litre or per piece


class PackUpdate(BaseModel):
    id: int
    mrp_paise: int | None = Field(default=None, gt=0)
    packaging_paise: int | None = Field(default=None, ge=0)
    fuel_paise: int | None = Field(default=None, ge=0)
    labour_paise: int | None = Field(default=None, ge=0)
    margin_percent: int | None = Field(default=None, ge=0, le=500)


class ProductUpdate(BaseModel):
    """Edits from the website. Only the fields sent are changed."""

    ingredient_prices: list[IngredientPrice] = Field(default_factory=list)
    packs: list[PackUpdate] = Field(default_factory=list)
    allergens: list[str] | None = None
    allergens_confirmed: bool | None = None
    # Values from the seller's own lab report. Replaces the IFCT estimate.
    lab_nutrition: NutritionPer100g | None = None
    # True: throw away lab values and go back to the IFCT estimate.
    use_ifct_estimate: bool = False


@router.patch("/{product_id}")
def update_product(product_id: int, body: ProductUpdate, seller: Seller) -> dict:
    """Change ingredient prices, pack costs/MRP, allergens or nutrition."""
    _own(product_id, seller)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT ingredients_json FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        ingredients = json.loads(row["ingredients_json"])
        for price in body.ingredient_prices:
            if price.index >= len(ingredients):
                raise HTTPException(422, f"No ingredient number {price.index + 1}.")
            ingredient = ingredients[price.index]
            # Prices are per kg / l / piece. Store g and ml amounts as kg and l so the
            # price per kg is not rounded away (1 g of a Rs 125/kg item = 12.5 paise).
            if ingredient["unit"] in ("g", "ml"):
                ingredient["qty_per_batch"] = ingredient["qty_per_batch"] / 1000
                ingredient["unit"] = "kg" if ingredient["unit"] == "g" else "l"
            ingredient["cost_per_unit_paise"] = price.cost_per_unit_paise
        if body.ingredient_prices:
            conn.execute(
                "UPDATE products SET ingredients_json = ? WHERE id = ?",
                (json.dumps(ingredients), product_id),
            )

        pack_ids = {
            r["id"]
            for r in conn.execute("SELECT id FROM pack_sizes WHERE product_id = ?", (product_id,))
        }
        for pack in body.packs:
            if pack.id not in pack_ids:
                raise HTTPException(404, "Pack size not found.")
            if pack.mrp_paise is not None:
                conn.execute(
                    "UPDATE pack_sizes SET mrp_paise = ? WHERE id = ?", (pack.mrp_paise, pack.id)
                )
            conn.execute(
                "INSERT OR IGNORE INTO cost_settings (pack_size_id) VALUES (?)", (pack.id,)
            )
            for field in ("packaging_paise", "fuel_paise", "labour_paise", "margin_percent"):
                value = getattr(pack, field)
                if value is not None:
                    conn.execute(
                        f"UPDATE cost_settings SET {field} = ? WHERE pack_size_id = ?",
                        (value, pack.id),
                    )

        if body.allergens is not None:
            allergens = [a.strip().lower() for a in body.allergens if a.strip()]
            conn.execute(
                "UPDATE products SET allergens_json = ?, allergens_confirmed = 0 WHERE id = ?",
                (json.dumps(allergens), product_id),
            )
        if body.allergens_confirmed is not None:
            conn.execute(
                "UPDATE products SET allergens_confirmed = ? WHERE id = ?",
                (int(body.allergens_confirmed), product_id),
            )

        if body.lab_nutrition is not None:
            conn.execute(
                "UPDATE products SET nutrition_json = ?, nutrition_is_estimate = 0 WHERE id = ?",
                (body.lab_nutrition.model_dump_json(), product_id),
            )

    if body.use_ifct_estimate:
        try:
            values = nutrition.estimate(product_id).model_dump_json()
        except ValueError:
            values = None
        with get_conn() as conn:
            conn.execute(
                "UPDATE products SET nutrition_json = ?, nutrition_is_estimate = 1 WHERE id = ?",
                (values, product_id),
            )
    return product_json(product_id)


@router.post("/{product_id}/confirm")
def confirm_prices(product_id: int, seller: Seller) -> dict:
    """Seller accepts the prices and the suggested allergens (same as Price OK on WhatsApp)."""
    _own(product_id, seller)
    store.confirm_product(product_id)
    return product_json(product_id)


_PRODUCT_IN_USE_MESSAGE = (
    "This product cannot be deleted because it is currently being used in one or more "
    "batches, orders, stock records or other records. Please ensure that the product is "
    "no longer in use before attempting to delete it."
)


def _product_has_dependencies(conn: sqlite3.Connection, product_id: int) -> bool:
    """Check if any batch, stock, order, label or QR record references this product."""
    checks = (
        (
            "SELECT 1 FROM batches "
            "WHERE product_id = ? "
            "OR pack_size_id IN (SELECT id FROM pack_sizes WHERE product_id = ?) "
            "LIMIT 1",
            (product_id, product_id),
        ),
        (
            "SELECT 1 FROM order_items "
            "WHERE product_id = ? "
            "OR pack_size_id IN (SELECT id FROM pack_sizes WHERE product_id = ?) "
            "LIMIT 1",
            (product_id, product_id),
        ),
        (
            "SELECT 1 FROM order_allocations oa "
            "LEFT JOIN order_items oi ON oi.id = oa.order_item_id "
            "LEFT JOIN batches b ON b.id = oa.batch_id "
            "WHERE oi.product_id = ? OR b.product_id = ? "
            "LIMIT 1",
            (product_id, product_id),
        ),
        (
            "SELECT 1 FROM labels l "
            "LEFT JOIN order_items oi ON oi.id = l.order_item_id "
            "LEFT JOIN batches b ON b.id = l.batch_id "
            "WHERE oi.product_id = ? OR b.product_id = ? "
            "LIMIT 1",
            (product_id, product_id),
        ),
        (
            "SELECT 1 FROM stock_adjustments sa "
            "JOIN batches b ON b.id = sa.batch_id "
            "WHERE b.product_id = ? "
            "LIMIT 1",
            (product_id,),
        ),
    )
    return any(conn.execute(sql, params).fetchone() is not None for sql, params in checks)


@router.delete("/{product_id}")
def delete_product(product_id: Annotated[int, Path(gt=0)], seller: Seller) -> dict:
    """Permanently delete an unused product and its pack/cost configuration."""
    with closing(get_conn()) as conn:
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT id, name, seller_id FROM products WHERE id = ?",
                (product_id,),
            ).fetchone()
            if row is None or row["seller_id"] != seller["id"]:
                conn.rollback()
                raise HTTPException(404, "Product not found.")

            if _product_has_dependencies(conn, product_id):
                conn.rollback()
                raise HTTPException(409, detail=_PRODUCT_IN_USE_MESSAGE)

            conn.execute(
                "DELETE FROM stock_alert_levels "
                "WHERE pack_size_id IN (SELECT id FROM pack_sizes WHERE product_id = ?)",
                (product_id,),
            )
            conn.execute(
                "DELETE FROM cost_settings "
                "WHERE pack_size_id IN (SELECT id FROM pack_sizes WHERE product_id = ?)",
                (product_id,),
            )
            conn.execute("DELETE FROM pack_sizes WHERE product_id = ?", (product_id,))
            deleted = conn.execute(
                "DELETE FROM products WHERE id = ? AND seller_id = ?",
                (product_id, seller["id"]),
            )
            if deleted.rowcount != 1:
                conn.rollback()
                raise HTTPException(404, "Product not found.")
            conn.commit()
        except HTTPException:
            raise
        except sqlite3.IntegrityError as exc:
            conn.rollback()
            raise HTTPException(409, detail=_PRODUCT_IN_USE_MESSAGE) from exc
        except Exception:
            conn.rollback()
            raise

    return {
        "deleted": True,
        "id": product_id,
        "name": row["name"],
        "message": f"Product '{row['name']}' permanently deleted.",
    }


def _own(product_id: int, seller) -> None:
    product = store.product(product_id)
    if product is None or product["seller_id"] != seller["id"]:
        raise HTTPException(404, "Product not found.")
