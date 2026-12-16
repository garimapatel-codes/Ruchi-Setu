"""Orders and new stock built up over a few messages.

A seller rarely sends everything at once ("Aarav 2 jars mango pickle by monday"
has no pack size and no phone number). Instead of asking her to send it all
again, the bot keeps what it understood as a draft, asks for the one missing
piece, offers buttons where there is a choice, and remembers buyers it has met.

Order of questions: product, pack, quantity (for each item), buyer name,
buyer phone (skipped for a buyer she has sold to before), delivery date.
"""

import re
from datetime import date, timedelta

from app.agents.intake import normalise_phone
from app.agents.matching import match_pack, match_product
from app.models import (
    Button,
    InboundKind,
    IntakeIntent,
    IntakeResult,
    OutboundKind,
    OutboundMessage,
)
from app.orchestrator import store
from app.orchestrator.dates import parse_date, parse_quantity
from app.orchestrator.out import text as _text
from app.orchestrator.replies import say

FILLING_ORDER = "filling_order"
FILLING_STOCK = "filling_stock"
STATES = {FILLING_ORDER, FILLING_STOCK}
PICK_ACTIONS = {"PRODUCT", "PACK", "DATE"}

_CANCEL = {"cancel", "stop", "no", "nevermind", "never mind", "leave it", "drop it", "chhodo"}
_PHONE = re.compile(r"(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b")
_MAX_BUTTON = 20  # WhatsApp's limit for a button title
# Words that show a reply is a sentence about the order, not a buyer's name.
_NOT_NAME_WORDS = {
    "to", "on", "by", "for", "deliver", "delivery", "please", "wants", "want", "jar", "jars",
    "pack", "packs", "today", "tomorrow", "monday", "tuesday", "wednesday", "thursday",
    "friday", "saturday", "sunday", "order", "pickle", "made",
}  # fmt: skip


# --- small helpers ------------------------------------------------------------------


def _title(text: str) -> str:
    return text if len(text) <= _MAX_BUTTON else text[: _MAX_BUTTON - 1] + "…"


def _with_buttons(phone: str, text: str, buttons: list[tuple[str, str]]) -> OutboundMessage:
    """A question with up to 3 tap buttons (WhatsApp's limit); more choices go in the text."""
    if not buttons or len(buttons) > 3:
        return _text(phone, text)
    return OutboundMessage(
        to=phone,
        kind=OutboundKind.buttons,
        text=text,
        buttons=[Button(id=bid, title=_title(title)) for bid, title in buttons],
    )


def _refs(seller) -> dict[int, object]:
    return {p.product_id: p for p in store.product_refs(seller["id"])}


def _is_cancel(text: str | None) -> bool:
    return " ".join((text or "").lower().replace(".", " ").split()) in _CANCEL


def _phone_in(text: str | None) -> str | None:
    found = _PHONE.search(text or "")
    return normalise_phone(found.group()) if found else None


def _name_from(text: str | None) -> str | None:
    """A buyer name: the words left after removing a phone number. Long sentences aren't names."""
    name = _PHONE.sub(" ", text or "")
    name = re.sub(r"[^\w\s.&'-]", " ", name)
    words = name.split()
    if not words or len(words) > 5 or any(w.isdigit() for w in words):
        return None
    if any(w.lower() in _NOT_NAME_WORDS for w in words):
        return None
    return " ".join(w if w.isupper() else w[:1].upper() + w[1:] for w in words)


def _item(raw, product, pack, qty, price=None) -> dict:
    return {
        "raw": raw,
        "product_id": product.product_id if product else None,
        "pack": pack,
        "qty": qty,
        "price": price,
    }


def _from_ai(it, refs: dict) -> dict:
    product = refs.get(it.product_id) or match_product(it.product_name_raw, list(refs.values()))
    pack = match_pack(it.pack_size_label, product) if product else None
    return _item(
        it.product_name_raw, product, pack, it.quantity, getattr(it, "sale_price_paise", None)
    )


def _future_date(iso: str | None, today: str) -> str | None:
    try:
        return iso if iso and date.fromisoformat(iso) >= date.fromisoformat(today) else None
    except ValueError:
        return None


# --- orders -----------------------------------------------------------------------


def start_order(seller, phone: str, r: IntakeResult, today: str) -> list[OutboundMessage]:
    refs = _refs(seller)
    items = [_from_ai(it, refs) for it in r.items] or [_item(None, None, None, None)]
    draft = {
        "items": items,
        "buyer_name": _name_from(r.buyer_name) or (r.buyer_name or None),
        "buyer_phone": normalise_phone(r.buyer_phone),
        "date": _future_date(r.delivery_date, today),
        "today": today,
    }
    return _continue_order(seller, phone, draft, first=True)


def _remember_buyer(seller, draft: dict) -> None:
    """Fill the phone for a buyer met before (or the name for a known number)."""
    if draft["buyer_name"] and not draft["buyer_phone"]:
        known = store.find_buyer_by_name(seller["id"], draft["buyer_name"])
        if known:
            draft["buyer_phone"], draft["buyer_name"] = known["phone"], known["name"]
    if draft["buyer_phone"] and not draft["buyer_name"]:
        known = store.find_buyer_by_phone(seller["id"], draft["buyer_phone"])
        if known:
            draft["buyer_name"] = known["name"]


def _next_order_question(draft: dict) -> tuple[str, int] | None:
    for i, it in enumerate(draft["items"]):
        if not it["product_id"]:
            return "product", i
        if not it["pack"]:
            return "pack", i
        if not it["qty"]:
            return "qty", i
    for field in ("buyer_name", "buyer_phone", "date"):
        if not draft[field]:
            return field, 0
    return None


def _continue_order(seller, phone, draft, first=False, sorry=False) -> list[OutboundMessage]:
    _remember_buyer(seller, draft)
    question = _next_order_question(draft)
    if question is None:
        return _finish_order(seller, phone, draft)
    field, i = question
    store.set_state(phone, FILLING_ORDER, {"draft": draft, "asking": field, "item": i})
    out = _ask(seller, phone, draft, field, i, what="order")
    if sorry:
        out.text = say("didnt_catch") + "\n" + out.text
    if first:
        out.text += "\n\n" + say("cancel_hint")
    return [out]


def _ask(seller, phone, draft, field, i, what) -> OutboundMessage:
    """The question for one missing piece, with buttons where there is a choice."""
    refs = _refs(seller)
    it = draft["items"][i] if what == "order" else draft
    product = refs.get(it.get("product_id"))

    if field == "product":
        names = ", ".join(p.name for p in refs.values())
        key = "ask_product_unknown" if it.get("raw") else f"ask_product_{what}"
        text = say(key, raw=it.get("raw") or "", names=names)
        return _with_buttons(
            phone, text, [(f"PRODUCT:{p.product_id}", p.name) for p in refs.values()]
        )
    if field == "pack":
        if product is None:
            store.set_state(phone, "idle")
            return _text(phone, say("unclear", what="that product"))
        packs = store.packs_for(product.product_id)
        text = say("ask_pack", product=product.name, packs=" or ".join(p["label"] for p in packs))
        return _with_buttons(phone, text, [(f"PACK:{p['id']}", p["label"]) for p in packs])
    if field == "qty":
        if product is None:
            store.set_state(phone, "idle")
            return _text(phone, say("unclear", what="that product"))
        key = "ask_qty_stock" if what == "stock" else "ask_qty"
        return _text(phone, say(key, product=product.name, pack=it["pack"]))
    if field == "buyer_name":
        return _text(phone, say("ask_buyer_name"))
    if field == "buyer_phone":
        return _text(phone, say("ask_buyer_phone_named", buyer=draft["buyer_name"]))
    # delivery date: tomorrow and the two days after as buttons
    start = date.fromisoformat(draft["today"])
    days = [start + timedelta(days=n) for n in (1, 2, 3)]
    buttons = [
        (f"DATE:{d:%Y%m%d}", "Tomorrow" if n == 0 else f"{d:%a} {d.day} {d:%b}")
        for n, d in enumerate(days)
    ]
    return _with_buttons(phone, say("ask_date", buyer=draft["buyer_name"]), buttons)


def _fill_order(seller, draft: dict, field: str, i: int, msg) -> bool:
    """Put the seller's answer into the draft. False if it didn't answer the question."""
    text = (msg.text or "").strip()
    refs = _refs(seller)
    it = draft["items"][i]
    if field == "product":
        product = match_product(text, list(refs.values()))
        if product is None:
            return False
        it.update(product_id=product.product_id, pack=match_pack(_grams_only(text), product))
        it["qty"] = it["qty"] or None
        return True
    if field == "pack":
        product = refs.get(it["product_id"])
        pack = match_pack(text, product) if product else None
        if pack is None:
            return False
        it["pack"] = pack
        return True
    if field == "qty":
        qty = parse_quantity(text)
        if qty is None:
            return False
        it["qty"] = qty
        return True
    if field == "buyer_name":
        if msg.contact_name or msg.contact_phone:
            draft["buyer_name"] = msg.contact_name or draft["buyer_name"]
            draft["buyer_phone"] = normalise_phone(msg.contact_phone) or draft["buyer_phone"]
            return bool(draft["buyer_name"] or draft["buyer_phone"])
        name, phone = _name_from(text), _phone_in(text)
        if not (name or phone):
            return False
        draft["buyer_name"] = name or draft["buyer_name"]
        draft["buyer_phone"] = phone or draft["buyer_phone"]
        return True
    if field == "buyer_phone":
        phone = normalise_phone(msg.contact_phone) if msg.contact_phone else _phone_in(text)
        if phone is None:
            return False
        draft["buyer_phone"] = phone
        return True
    if field == "date":
        when = parse_date(text, draft["today"])
        if when is None:
            return False
        draft["date"] = when
        return True
    return False


def _grams_only(text: str) -> str | None:
    """'mango pickle 500g' -> '500g', so a pack written with the product is used too."""
    found = re.search(r"(\d+(?:\.\d+)?\s*(?:g|gm|gms|gram|grams|kg|kilo)\b|half\s*kg)", text, re.I)
    return found.group() if found else None


def _finish_order(seller, phone: str, draft: dict) -> list[OutboundMessage]:
    from app.models import OrderStatus
    from app.orchestrator.router import _send_summary

    lines = []
    for it in draft["items"]:
        prod = store.product(it["product_id"])
        pack = store.pack_size(it["product_id"], it["pack"])
        if prod is None or pack is None or prod["seller_id"] != seller["id"]:
            store.set_state(phone, "idle")
            return [_text(phone, say("unclear", what="that product"))]
        if pack["mrp_paise"] is None:
            store.set_state(phone, "idle")
            return [_text(phone, say("no_mrp", product=prod["name"], pack=pack["label"]))]
        price = it.get("price") or pack["mrp_paise"]
        if price > pack["mrp_paise"]:
            store.set_state(phone, "idle")
            return [
                _text(
                    phone,
                    say(
                        "above_mrp",
                        product=prod["name"],
                        pack=pack["label"],
                        price=price // 100,
                        mrp=pack["mrp_paise"] // 100,
                    ),
                )
            ]
        lines.append((prod["id"], pack["id"], it["qty"], price))

    buyer_id = store.upsert_buyer(seller["id"], draft["buyer_name"], draft["buyer_phone"])
    order_id = store.create_order(
        seller["id"], buyer_id, draft["date"], lines, OrderStatus.awaiting_confirm
    )
    return _send_summary(phone, order_id)


# --- new stock --------------------------------------------------------------------


def start_stock(seller, phone: str, r: IntakeResult, today: str) -> list[OutboundMessage]:
    refs = _refs(seller)
    s = r.stock
    if s is None:
        draft = {"product_id": None, "raw": None, "pack": None, "qty": None}
    else:
        draft = _from_ai(s, refs)
    draft["made_on"] = (s.made_on if s else None) or today
    draft["today"] = today
    return _continue_stock(seller, phone, draft, first=True)


def _next_stock_question(draft: dict) -> str | None:
    for field in ("product_id", "pack", "qty"):
        if not draft[field]:
            return "product" if field == "product_id" else field
    return None


def _continue_stock(seller, phone, draft, first=False, sorry=False) -> list[OutboundMessage]:
    from app.orchestrator.router import _stock_confirm

    field = _next_stock_question(draft)
    if field is None:
        return _stock_confirm(seller, phone, draft)
    store.set_state(phone, FILLING_STOCK, {"draft": draft, "asking": field})
    out = _ask(seller, phone, draft, field, 0, what="stock")
    if sorry:
        out.text = say("didnt_catch") + "\n" + out.text
    if first:
        out.text += "\n\n" + say("cancel_hint")
    return [out]


def _fill_stock(seller, draft: dict, field: str, msg) -> bool:
    text = (msg.text or "").strip()
    refs = _refs(seller)
    if field == "product":
        product = match_product(text, list(refs.values()))
        if product is None:
            return False
        draft.update(product_id=product.product_id, pack=match_pack(_grams_only(text), product))
        return True
    if field == "pack":
        product = refs.get(draft["product_id"])
        pack = match_pack(text, product) if product else None
        if pack is None:
            return False
        draft["pack"] = pack
        return True
    if field == "qty":
        qty = parse_quantity(text)
        if qty is None:
            return False
        draft["qty"] = qty
        return True
    return False


# --- answers and buttons ----------------------------------------------------------


def _has_deleted_product(refs: dict, state: str, draft: dict) -> bool:
    if state == FILLING_ORDER:
        return any(
            it.get("product_id") and it["product_id"] not in refs for it in draft.get("items", [])
        )
    return bool(draft.get("product_id") and draft["product_id"] not in refs)


def on_answer(seller, msg, state: str, ctx: dict, read_whole) -> list[OutboundMessage]:
    """The seller replied while a draft was open.

    `read_whole(text)` runs the AI on the reply, for answers that hold more than
    the one thing asked (or a brand-new order).
    """
    phone = msg.phone
    if _is_cancel(msg.text):
        store.set_state(phone, "idle")
        return [_text(phone, say("draft_dropped"))]

    draft, field = ctx["draft"], ctx["asking"]
    if _has_deleted_product(_refs(seller), state, draft):
        store.set_state(phone, "idle")
        return [_text(phone, say("unclear", what="that product"))]

    def fill() -> bool:
        if state == FILLING_ORDER:
            return _fill_order(seller, draft, field, ctx.get("item", 0), msg)
        return _fill_stock(seller, draft, field, msg)

    def go_on(sorry=False):
        if state == FILLING_ORDER:
            return _continue_order(seller, phone, draft, sorry=sorry)
        return _continue_stock(seller, phone, draft, sorry=sorry)

    # A short reply ("500g", "two", "Aarav 98765 43210") answers the question asked.
    # A longer one may be a whole new order or several details: the AI reads it first.
    short = len((msg.text or "").split()) <= 4 or msg.kind == InboundKind.contacts
    if short and fill():
        return go_on()

    r = read_whole(msg.text) if msg.text else None
    if r is not None and r.intent == IntakeIntent.new_order and r.items:
        return start_order(seller, phone, r, draft["today"])
    if r is not None and r.intent == IntakeIntent.add_stock and r.stock:
        return start_stock(seller, phone, r, draft["today"])
    if state == FILLING_ORDER and r is not None:
        merged = False
        for key, value in (
            ("buyer_name", _name_from(r.buyer_name) if r.buyer_name else None),
            ("buyer_phone", normalise_phone(r.buyer_phone)),
            ("date", _future_date(r.delivery_date, draft["today"])),
        ):
            if value and not draft[key]:
                draft[key], merged = value, True
        if merged:
            return go_on()
    if not short and fill():
        return go_on()
    return go_on(sorry=True)


def on_pick(seller, phone: str, action: str, raw_id: str, state: str, ctx: dict):
    """A tapped PRODUCT / PACK / DATE button. Returns None if it doesn't fit the draft."""
    if state not in STATES or not raw_id.isdigit():
        return None
    draft, field = ctx["draft"], ctx["asking"]
    target = draft["items"][ctx.get("item", 0)] if state == FILLING_ORDER else draft
    refs = _refs(seller)
    if _has_deleted_product(refs, state, draft):
        store.set_state(phone, "idle")
        return [_text(phone, say("unclear", what="that product"))]

    if action == "PRODUCT" and field == "product" and int(raw_id) in refs:
        product = refs[int(raw_id)]
        target.update(product_id=product.product_id, pack=match_pack(None, product))
    elif action == "PACK" and field == "pack":
        pack = store.pack_size_by_id(int(raw_id))
        if pack is None or pack["product_id"] != target["product_id"]:
            return None
        target["pack"] = pack["label"]
    elif action == "DATE" and field == "date" and state == FILLING_ORDER:
        try:
            when = date(int(raw_id[:4]), int(raw_id[4:6]), int(raw_id[6:8]))
        except ValueError:
            return None
        draft["date"] = when.isoformat()
    else:
        return None

    if state == FILLING_ORDER:
        return _continue_order(seller, phone, draft)
    return _continue_stock(seller, phone, draft)
