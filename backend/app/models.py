"""Shared data contracts for Ruchi-Setu.

TEAM LEAD ONLY edits this file. Everyone else imports from it.
Money is integer paise. Dates are ISO 'YYYY-MM-DD'. Phones are E.164 without '+'.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class FssaiType(StrEnum):
    basic_registration = "basic_registration"
    state_licence = "state_licence"
    central_licence = "central_licence"
    unknown = "unknown"


class OrderStatus(StrEnum):
    awaiting_buyer_phone = "awaiting_buyer_phone"
    awaiting_confirm = "awaiting_confirm"
    short = "short"
    label_pending = "label_pending"
    approved = "approved"
    delivered = "delivered"
    cancelled = "cancelled"


class InboundKind(StrEnum):
    text = "text"
    audio = "audio"
    image = "image"
    contacts = "contacts"
    button = "button"


class OutboundKind(StrEnum):
    text = "text"
    buttons = "buttons"
    document = "document"


class Channel(StrEnum):
    whatsapp = "whatsapp"
    web = "web"
    telegram = "telegram"


class IntakeIntent(StrEnum):
    new_order = "new_order"
    add_stock = "add_stock"
    not_an_order = "not_an_order"


# ---------------------------------------------------------------------------
# WhatsApp / web layer <-> orchestrator
# ---------------------------------------------------------------------------


class InboundMessage(BaseModel):
    """One message from a seller, already parsed."""

    phone: str
    channel: Channel = Channel.whatsapp
    kind: InboundKind
    message_id: str | None = None
    text: str | None = None
    media_id: str | None = None
    contact_name: str | None = None
    contact_phone: str | None = None
    button_payload: str | None = None
    button_title: str | None = None
    received_at: str


class Button(BaseModel):
    id: str
    title: str


class OutboundMessage(BaseModel):
    """One message we want to send."""

    to: str
    kind: OutboundKind
    text: str | None = None
    buttons: list[Button] = Field(default_factory=list)
    document_path: str | None = None
    caption: str | None = None
    is_business_initiated: bool = False


# ---------------------------------------------------------------------------
# AI agent outputs
# ---------------------------------------------------------------------------


class ProductRef(BaseModel):
    product_id: int
    name: str
    pack_sizes: list[str]


class IntakeItem(BaseModel):
    product_id: int | None = None
    product_name_raw: str | None = None
    pack_size_label: str | None = None
    quantity: int | None = None
    sale_price_paise: int | None = None


class StockIn(BaseModel):
    product_id: int | None = None
    product_name_raw: str | None = None
    pack_size_label: str | None = None
    quantity: int | None = None
    made_on: str | None = None


class IntakeResult(BaseModel):
    """What the intake agent extracts from a seller's message."""

    intent: IntakeIntent
    items: list[IntakeItem] = Field(default_factory=list)
    stock: StockIn | None = None
    buyer_name: str | None = None
    buyer_phone: str | None = None
    delivery_date: str | None = None
    notes: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class Ingredient(BaseModel):
    name: str
    qty_per_batch: float
    unit: str
    cost_per_unit_paise: int | None = None
    nutrition_key: str | None = None


class PackSizeIn(BaseModel):
    label: str
    net_qty_g: int
    mrp_paise: int | None = None
    units_per_batch: int | None = None


class SetupResult(BaseModel):
    """What the setup agent extracts from a recipe message."""

    name: str
    veg: bool
    ingredients: list[Ingredient]
    allergens: list[str] = Field(default_factory=list)
    pack_sizes: list[PackSizeIn]
    shelf_life_days: int | None = None
    storage_instructions: str | None = None
    batch_yield_g: int | None = None
    missing_fields: list[str] = Field(default_factory=list)


class CertificateRead(BaseModel):
    """What we read from a photo of the FSSAI certificate."""

    fssai_number: str | None = None
    business_name: str | None = None
    address: str | None = None
    fssai_type: FssaiType = FssaiType.unknown
    valid_until: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class StoryResult(BaseModel):
    product_id: int
    note: str = Field(max_length=400)
    language: str = "en"


# ---------------------------------------------------------------------------
# Database-shaped models (match backend/app/db/schema.sql)
# ---------------------------------------------------------------------------


class Seller(BaseModel):
    id: int
    name: str
    phone: str
    address: str
    annual_turnover_paise: int | None = None
    fssai_number: str | None = None
    fssai_type: FssaiType = FssaiType.unknown
    fssai_valid_until: str | None = None
    fssai_verified: bool = False
    customer_care: str | None = None


class PackSize(BaseModel):
    id: int
    product_id: int
    label: str
    net_qty_g: int
    mrp_paise: int | None = None
    units_per_batch: int | None = None


class NutritionPer100g(BaseModel):
    """FSSAI nutrition panel values per 100 g.

    None means unavailable or unverified, not zero.
    """

    energy_kcal: float | None = None
    protein_g: float | None = None
    carbohydrate_g: float | None = None
    total_sugars_g: float | None = None
    added_sugars_g: float | None = None
    total_fat_g: float | None = None
    saturated_fat_g: float | None = None
    trans_fat_g: float | None = None
    cholesterol_mg: float | None = None
    sodium_mg: float | None = None


class Product(BaseModel):
    id: int
    seller_id: int
    code: str
    name: str
    veg: bool
    ingredients: list[Ingredient]
    allergens: list[str] = Field(default_factory=list)
    allergens_confirmed: bool = False
    storage_instructions: str | None = None
    shelf_life_days: int | None = None
    batch_yield_g: int | None = None
    nutrition: NutritionPer100g | None = None
    nutrition_is_estimate: bool = True
    prices_confirmed: bool = False
    story: str | None = None
    pack_sizes: list[PackSize] = Field(default_factory=list)


class Batch(BaseModel):
    id: int
    batch_no: str
    product_id: int
    pack_size_id: int
    made_on: str
    best_before: str
    qty_made: int
    qty_left: int


class Buyer(BaseModel):
    id: int
    seller_id: int
    name: str
    phone: str


class OrderItem(BaseModel):
    id: int
    order_id: int
    product_id: int
    pack_size_id: int
    quantity: int
    sale_price_paise: int


class Order(BaseModel):
    id: int
    seller_id: int
    buyer_id: int
    channel: Channel
    delivery_date: str
    status: OrderStatus
    created_at: str
    items: list[OrderItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Tool outputs
# ---------------------------------------------------------------------------


class FssaiCheck(BaseModel):
    """Result of checking a seller's FSSAI status."""

    has_number: bool
    format_ok: bool
    type_held: FssaiType
    type_needed: FssaiType
    not_expired: bool
    expires_within_60_days: bool
    ok_to_label: bool
    missing: list[str] = Field(default_factory=list)
    guidance: str


class Allocation(BaseModel):
    batch_id: int
    batch_no: str
    qty: int


class ItemReserve(BaseModel):
    order_item_id: int
    allocations: list[Allocation]
    short_qty: int


class ReserveResult(BaseModel):
    order_id: int
    items: list[ItemReserve]

    @property
    def fully_covered(self) -> bool:
        return all(i.short_qty == 0 for i in self.items)


class IngredientNeed(BaseModel):
    name: str
    qty: float
    unit: str


class ShortfallLine(BaseModel):
    order_item_id: int
    product_name: str
    pack_size_label: str
    short_qty: int
    batches_needed: int


class ShortfallPlan(BaseModel):
    order_id: int
    lines: list[ShortfallLine]
    ingredients: list[IngredientNeed]
    ready_by: str
    delay_message_draft: str


class CostBreakdown(BaseModel):
    pack_size_id: int
    ingredients_paise: int
    packaging_paise: int
    fuel_paise: int
    labour_paise: int
    total_paise: int
    suggested_min_price_paise: int
    mrp_paise: int | None = None
    profit_at_mrp_paise: int | None = None


class LabelResult(BaseModel):
    order_item_id: int
    batch_id: int
    pdf_path: str
    qr_url: str


class FssaiNotVerified(Exception):
    """Raised by make_label when the seller is not ok_to_label."""
