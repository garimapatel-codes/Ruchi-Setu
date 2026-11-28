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
    awaiting_buyer_phone = "awaiting_buyer_phone"  # we need the buyer's WhatsApp number
    awaiting_confirm = "awaiting_confirm"  # we asked "24 jars, Friday?"
    short = "short"  # not enough stock, shortfall plan + delay draft sent
    label_pending = "label_pending"  # labels made, waiting for APPROVE
    approved = "approved"  # seller approved, buyer notified
    delivered = "delivered"
    cancelled = "cancelled"


class InboundKind(StrEnum):
    text = "text"
    audio = "audio"  # phase 2 (voice)
    image = "image"  # FSSAI certificate photo
    contacts = "contacts"  # a forwarded WhatsApp contact card
    button = "button"


class OutboundKind(StrEnum):
    text = "text"
    buttons = "buttons"
    document = "document"


class Channel(StrEnum):
    whatsapp = "whatsapp"
    web = "web"


class IntakeIntent(StrEnum):
    new_order = "new_order"  # "Ramesh wants 24 mango 200g by Friday"
    add_stock = "add_stock"  # "made 30 jars mango 200g today"
    not_an_order = "not_an_order"


# ---------------------------------------------------------------------------
# WhatsApp / web layer  <->  orchestrator
# ---------------------------------------------------------------------------


class InboundMessage(BaseModel):
    """One message from a seller, already parsed (WhatsApp webhook or website form)."""

    phone: str
    channel: Channel = Channel.whatsapp
    kind: InboundKind
    text: str | None = None  # for audio (phase 2): the Whisper transcript
    media_id: str | None = None  # image / audio
    contact_name: str | None = None  # for kind=contacts
    contact_phone: str | None = None  # for kind=contacts
    button_payload: str | None = None  # "<ACTION>:<id>", e.g. "YES:42"
    received_at: str


class Button(BaseModel):
    id: str  # becomes button_payload when tapped
    title: str  # max 20 characters (WhatsApp limit)


class OutboundMessage(BaseModel):
    """One message we want to send. The WhatsApp layer turns this into an API call."""

    to: str
    kind: OutboundKind
    text: str | None = None
    buttons: list[Button] = Field(default_factory=list)  # max 3 (WhatsApp limit)
    document_path: str | None = None
    caption: str | None = None
    is_business_initiated: bool = False  # True for buyer messages (needs a template in prod)


# ---------------------------------------------------------------------------
# AI agent outputs
# ---------------------------------------------------------------------------


class ProductRef(BaseModel):
    """Small product summary passed to the intake agent so it can match names."""

    product_id: int
    name: str
    pack_sizes: list[str]  # labels, e.g. ["200 g jar", "500 g jar"]


class IntakeItem(BaseModel):
    product_id: int | None = None
    product_name_raw: str | None = None  # what the message actually said
    pack_size_label: str | None = None
    quantity: int | None = None
    sale_price_paise: int | None = None  # only if the message names a price


class StockIn(BaseModel):
    product_id: int | None = None
    product_name_raw: str | None = None
    pack_size_label: str | None = None
    quantity: int | None = None
    made_on: str | None = None  # ISO date; "today" resolved with `today`


class IntakeResult(BaseModel):
    """What the intake agent extracts from a seller's message."""

    intent: IntakeIntent
    items: list[IntakeItem] = Field(default_factory=list)  # new_order: one or more lines
    stock: StockIn | None = None  # add_stock
    buyer_name: str | None = None
    buyer_phone: str | None = None  # E.164 without '+', 91 prefix added if 10 digits
    delivery_date: str | None = None
    notes: str | None = None
    missing_fields: list[str] = Field(default_factory=list)
    confidence: float = 0.0


class Ingredient(BaseModel):
    name: str
    qty_per_batch: float
    unit: str  # "kg", "g", "l", "ml", "pcs"
    cost_per_unit_paise: int | None = None
    nutrition_key: str | None = None  # key in data/nutrition_reference.json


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
    allergens: list[str] = Field(default_factory=list)  # seller must confirm
    pack_sizes: list[PackSizeIn]
    shelf_life_days: int | None = None  # from the seller only, never guessed
    storage_instructions: str | None = None
    batch_yield_g: int | None = None  # finished weight of one batch, for nutrition
    missing_fields: list[str] = Field(default_factory=list)


class CertificateRead(BaseModel):
    """What we read from a photo of the FSSAI registration/licence certificate."""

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
    annual_turnover_paise: int | None = None  # decides which FSSAI type is needed
    fssai_number: str | None = None
    fssai_type: FssaiType = FssaiType.unknown
    fssai_valid_until: str | None = None
    fssai_verified: bool = False  # true after the check in CONTRACTS.md §5
    customer_care: str | None = None


class PackSize(BaseModel):
    id: int
    product_id: int
    label: str
    net_qty_g: int
    mrp_paise: int | None = None  # printed on the label; never changes per order
    units_per_batch: int | None = None


class NutritionPer100g(BaseModel):
    """FSSAI nutrition panel values per 100 g."""

    energy_kcal: float
    protein_g: float
    carbohydrate_g: float
    total_sugars_g: float
    added_sugars_g: float
    total_fat_g: float
    saturated_fat_g: float
    trans_fat_g: float
    cholesterol_mg: float
    sodium_mg: float


class Product(BaseModel):
    id: int
    seller_id: int
    code: str  # short code used in batch numbers, e.g. "MNG"
    name: str
    veg: bool
    ingredients: list[Ingredient]
    allergens: list[str] = Field(default_factory=list)
    allergens_confirmed: bool = False
    storage_instructions: str | None = None
    shelf_life_days: int | None = None
    batch_yield_g: int | None = None
    nutrition: NutritionPer100g | None = None
    nutrition_is_estimate: bool = True  # true until a lab report replaces it
    prices_confirmed: bool = False  # seller tapped OK on cost vs MRP
    story: str | None = None
    pack_sizes: list[PackSize] = Field(default_factory=list)


class Batch(BaseModel):
    id: int
    batch_no: str  # RS-{PRODUCT_CODE}-{YYMMDD}-{NN}, e.g. RS-MNG-261126-01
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
    phone: str  # required: we send the label + ingredient note here


class OrderItem(BaseModel):
    id: int
    order_id: int
    product_id: int
    pack_size_id: int
    quantity: int
    sale_price_paise: int  # what she bills; defaults to MRP, may be lower, never higher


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
    """Result of checking a seller's FSSAI status (setup step 00 on slide 6)."""

    has_number: bool
    format_ok: bool  # 14 digits
    type_held: FssaiType
    type_needed: FssaiType  # from annual turnover, rules in data/fssai_rules.json
    not_expired: bool
    expires_within_60_days: bool
    ok_to_label: bool  # all of the above are fine
    missing: list[str] = Field(default_factory=list)  # plain-language list for the seller
    guidance: str  # what to do next (FoSCoS link, PMFME helper)


class Allocation(BaseModel):
    batch_id: int
    batch_no: str
    qty: int


class ItemReserve(BaseModel):
    order_item_id: int
    allocations: list[Allocation]
    short_qty: int  # 0 means fully covered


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
    ingredients: list[IngredientNeed]  # totals across all lines
    ready_by: str  # ISO date
    delay_message_draft: str  # for the buyer; sent only after seller taps SEND


class CostBreakdown(BaseModel):
    pack_size_id: int
    ingredients_paise: int
    packaging_paise: int
    fuel_paise: int
    labour_paise: int
    total_paise: int
    suggested_min_price_paise: int  # total × (1 + margin)
    mrp_paise: int | None = None
    profit_at_mrp_paise: int | None = None  # MRP − total; negative = selling at a loss


class LabelResult(BaseModel):
    order_item_id: int
    batch_id: int
    pdf_path: str
    qr_url: str


class FssaiNotVerified(Exception):
    """Raised by make_label when the seller is not ok_to_label."""
