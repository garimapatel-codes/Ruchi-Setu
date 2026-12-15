"""Fix up what the AI read, in plain code: spelling of product names and pack sizes.

The AI sometimes leaves product_id or pack_size_label empty when the seller
misspells a product ("mangoe pickels") or writes the pack loosely ("500g",
"500 gm", "half kg"). This matches them against the seller's own products.
"""

import difflib
import re

from app.models import IntakeIntent, IntakeResult, ProductRef

_HALF_KG = re.compile(r"half\s*(a\s*)?(kg|kilo)", re.I)
_KG = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|kilo)", re.I)
_NUMBER = re.compile(r"\d+")
_FILLER = {"jar", "jars", "pack", "packs", "packet", "packets", "pouch", "pouches", "of", "the"}


def _words(text: str) -> str:
    return re.sub(r"[^a-z ]", " ", (text or "").lower()).strip()


def match_product(raw: str | None, products: list[ProductRef]) -> ProductRef | None:
    """The seller's product closest to what was written, or None if nothing is close."""
    if not raw or not products:
        return None
    wanted = _words(raw)
    if not wanted:
        return None
    by_name = {_words(p.name): p for p in products}
    if wanted in by_name:
        return by_name[wanted]
    close = difflib.get_close_matches(wanted, list(by_name), n=1, cutoff=0.8)
    if close:
        return by_name[close[0]]
    # Word by word ("mangoe" ~ "mango", "chaklis" ~ "chakli"). Every word written must
    # match a word of the product name, and only one product may fit: a wrong product
    # on an order is worse than asking again ("lemon pickle" must not become Mango Pickle).
    wanted_words = [w for w in wanted.split() if w not in _FILLER]
    if not wanted_words:
        return None
    fits = [
        product
        for name, product in by_name.items()
        if all(difflib.get_close_matches(w, name.split(), n=1, cutoff=0.75) for w in wanted_words)
    ]
    return fits[0] if len(fits) == 1 else None


def _grams(text: str) -> int | None:
    text = text or ""
    if _HALF_KG.search(text):
        return 500
    kg = _KG.search(text)
    if kg:
        return int(float(kg.group(1)) * 1000)
    number = _NUMBER.search(text)
    return int(number.group()) if number else None


def match_pack(raw: str | None, product: ProductRef) -> str | None:
    """The pack label that fits, or None. A product with one pack needs no pack in the message."""
    packs = product.pack_sizes
    if raw in packs:
        return raw
    if not raw:
        return packs[0] if len(packs) == 1 else None
    grams = _grams(raw)
    if grams is not None:
        same = [p for p in packs if _grams(p) == grams]
        if len(same) == 1:
            return same[0]
    lowered = raw.lower().strip()
    same = [p for p in packs if p.lower().startswith(lowered) or lowered in p.lower()]
    return same[0] if len(same) == 1 else None


def repair(result: IntakeResult, products: list[ProductRef]) -> IntakeResult:
    """Fill product ids and pack labels the AI left empty; drop field codes now filled."""
    by_id = {p.product_id: p for p in products}
    missing = set(result.missing_fields)

    def fix(item):
        product = by_id.get(item.product_id) or match_product(item.product_name_raw, products)
        if product is None:
            return item.model_copy(update={"product_id": None})
        pack = match_pack(item.pack_size_label, product)
        return item.model_copy(update={"product_id": product.product_id, "pack_size_label": pack})

    update: dict = {}
    if result.intent == IntakeIntent.new_order:
        items = [fix(i) for i in result.items]
        update["items"] = items
        if items and all(i.product_id for i in items):
            missing -= {"product", "products", "product_name", "product_id", "items"}
        if items and all(i.pack_size_label for i in items):
            missing -= {"pack_size", "pack_sizes", "pack_size_label", "pack"}
        if items and all(i.quantity for i in items):
            missing -= {"quantity", "quantities", "qty"}
    elif result.intent == IntakeIntent.add_stock and result.stock is not None:
        stock = fix(result.stock)
        update["stock"] = stock
        if stock.product_id:
            missing -= {"product", "product_name", "product_id"}
        if stock.pack_size_label:
            missing -= {"pack_size", "pack_size_label", "pack"}
    if result.buyer_name:
        missing -= {"buyer_name", "buyer"}
    if result.delivery_date:
        missing -= {"delivery_date", "date"}
    update["missing_fields"] = [f for f in result.missing_fields if f in missing]
    return result.model_copy(update=update)
