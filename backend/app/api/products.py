"""Website API: products, cost per pack vs MRP, nutrition (SRS FR-39).

Costing and nutrition come from tools/ (the same code WhatsApp uses), never the browser.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agents import run_setup
from app.api.deps import Seller
from app.models import Ingredient, PackSizeIn, SetupResult
from app.orchestrator import store
from app.orchestrator.product_setup import add_story_and_nutrition
from app.tools import costing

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
    for pack in product["pack_sizes"]:
        pack["cost"] = _cost(pack["id"])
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


@router.post("/{product_id}/confirm")
def confirm_prices(product_id: int, seller: Seller) -> dict:
    """Seller accepts the prices and the suggested allergens (same as Price OK on WhatsApp)."""
    _own(product_id, seller)
    store.confirm_product(product_id)
    return product_json(product_id)


def _own(product_id: int, seller) -> None:
    product = store.product(product_id)
    if product is None or product["seller_id"] != seller["id"]:
        raise HTTPException(404, "Product not found.")
