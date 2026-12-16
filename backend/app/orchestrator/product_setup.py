"""Product setup by chat (CONTRACTS.md §5a, steps 3-5).

"add product" -> recipe (text or voice) -> one setup-agent call -> ask ONLY what is missing,
one question at a time -> save -> cost per pack vs MRP -> [Price OK] [Change MRP].

Answers to the follow-up questions are plain numbers, read in code (no extra AI calls).
Shelf life is always asked, never guessed.
"""

import math
import re

from app.agents import run_setup, run_story
from app.models import InboundMessage, OutboundMessage, SetupResult
from app.orchestrator import store
from app.orchestrator.out import ask, rupees, text
from app.orchestrator.replies import say
from app.tools import costing, nutrition

AWAITING_RECIPE = "awaiting_recipe"
AWAITING_SETUP_ANSWER = "awaiting_setup_answer"
AWAITING_PRICE_OK = "awaiting_price_ok"
AWAITING_NEW_MRP = "awaiting_new_mrp"
STATES = {AWAITING_RECIPE, AWAITING_SETUP_ANSWER, AWAITING_PRICE_OK, AWAITING_NEW_MRP}

START_WORDS = ("add product", "new product", "add a product")
CANCEL_WORDS = ("cancel", "stop")

_DAYS_PER = {"day": 1, "din": 1, "week": 7, "month": 30, "mahina": 30, "year": 365, "saal": 365}


# --- reading plain answers ---------------------------------------------------


def parse_days(answer: str) -> int | None:
    """'6 months' -> 180, '3 weeks' -> 21, '90' -> 90, '1 year' -> 365."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*([a-z]*)", answer.lower())
    if not m:
        return None
    number, unit = float(m.group(1)), m.group(2)
    if not unit:
        return round(number) or None  # a bare number means days
    for word, days in _DAYS_PER.items():
        if unit.startswith(word[:3]) or (word == "year" and unit.startswith("yr")):
            return round(number * days) or None
    return None


def parse_rupees(answer: str) -> int | None:
    """'Rs 120', '120.50', '₹ 1,200' -> paise. Zero is allowed (e.g. home-grown lemons)."""
    m = re.search(r"\d[\d,]*(?:\.\d+)?", answer)
    return round(float(m.group().replace(",", "")) * 100) if m else None


def parse_count(answer: str) -> int | None:
    m = re.search(r"\d+", answer)
    return int(m.group()) if m and int(m.group()) > 0 else None


def parse_overheads(answer: str) -> list[int] | None:
    """'15 3 8' or 'jar 15, gas 3, time 8' -> [1500, 300, 800] paise."""
    numbers = re.findall(r"\d+(?:\.\d+)?", answer)
    if len(numbers) != 3:
        return None
    return [round(float(n) * 100) for n in numbers]


# --- what to ask next --------------------------------------------------------


def next_question(draft: SetupResult, ctx: dict) -> dict | None:
    """The first thing still missing, in a fixed order. None when the product is complete."""
    if not draft.pack_sizes:
        return {"field": "pack_sizes"}
    if not draft.shelf_life_days:
        return {"field": "shelf_life_days"}
    for i, pack in enumerate(draft.pack_sizes):
        if pack.mrp_paise is None:
            return {"field": "mrp", "index": i}
    for i, pack in enumerate(draft.pack_sizes):
        if not pack.units_per_batch:
            return {"field": "units_per_batch", "index": i}
    for i, ing in enumerate(draft.ingredients):
        if ing.cost_per_unit_paise is None:
            return {"field": "ingredient_cost", "index": i}
    if "overheads" not in ctx:
        return {"field": "overheads"}
    return None


def question_text(draft: SetupResult, q: dict) -> str:
    field, i = q["field"], q.get("index", 0)
    if field == "pack_sizes":
        return say("ask_pack_sizes")
    if field == "shelf_life_days":
        return say("ask_shelf_life", product=draft.name)
    if field == "mrp":
        return say("ask_mrp", pack=draft.pack_sizes[i].label)
    if field == "units_per_batch":
        return say("ask_units_per_batch", pack=draft.pack_sizes[i].label)
    if field == "ingredient_cost":
        ing = draft.ingredients[i]
        return say("ask_ingredient_cost", ingredient=ing.name, unit=ing.unit)
    return say("ask_overheads")


def apply_answer(draft: SetupResult, q: dict, answer: str, ctx: dict) -> SetupResult | None:
    """Put the answer into the draft. None if the answer could not be read."""
    field, i = q["field"], q.get("index", 0)
    if field == "pack_sizes":
        # Free text again: ask the setup agent with the recipe plus this answer.
        redo = run_setup(ctx["recipe"] + "\n" + answer)
        if not redo.pack_sizes:
            return None
        ctx["recipe"] += "\n" + answer
        return redo.model_copy(
            update={"shelf_life_days": redo.shelf_life_days or draft.shelf_life_days}
        )
    if field == "shelf_life_days":
        days = parse_days(answer)
        return draft.model_copy(update={"shelf_life_days": days}) if days else None
    if field in ("mrp", "units_per_batch"):
        value = parse_rupees(answer) if field == "mrp" else parse_count(answer)
        if not value:
            return None
        packs = [p.model_copy() for p in draft.pack_sizes]
        key = "mrp_paise" if field == "mrp" else "units_per_batch"
        packs[i] = packs[i].model_copy(update={key: value})
        return draft.model_copy(update={"pack_sizes": packs})
    if field == "ingredient_cost":
        value = parse_rupees(answer)
        if value is None:
            return None
        ings = [x.model_copy() for x in draft.ingredients]
        ings[i] = ings[i].model_copy(update={"cost_per_unit_paise": value})
        return draft.model_copy(update={"ingredients": ings})
    overheads = parse_overheads(answer)
    if overheads is None:
        return None
    ctx["overheads"] = overheads
    return draft


# --- the flow ----------------------------------------------------------------


def wants_to_start(message: str) -> bool:
    return message.strip().lower().startswith(START_WORDS)


def start(phone: str) -> list[OutboundMessage]:
    store.set_state(phone, AWAITING_RECIPE)
    return [text(phone, say("ask_recipe"))]


def on_text(seller, msg: InboundMessage, state: str, ctx: dict) -> list[OutboundMessage]:
    phone, answer = msg.phone, (msg.text or "").strip()
    if answer.lower() in CANCEL_WORDS:
        store.set_state(phone, "idle")
        return [text(phone, say("setup_cancelled"))]

    if state == AWAITING_RECIPE:
        return _on_recipe(seller, phone, answer)
    if state == AWAITING_SETUP_ANSWER:
        draft = SetupResult.model_validate(ctx["draft"])
        updated = apply_answer(draft, ctx["asking"], answer, ctx)
        if updated is None:
            return [text(phone, say("not_understood") + "\n" + question_text(draft, ctx["asking"]))]
        return _continue(seller, phone, updated, ctx)
    if state == AWAITING_NEW_MRP:
        return _on_new_mrp(seller, phone, answer, ctx)
    # AWAITING_PRICE_OK but she typed instead of tapping
    return [text(phone, say("tap_price_button"))]


def _on_recipe(seller, phone: str, recipe: str) -> list[OutboundMessage]:
    draft = run_setup(recipe)
    problems = set(draft.missing_fields)
    if "ai_unavailable" in problems:
        return [text(phone, say("ai_down"))]
    if problems & {"not_a_product", "unreadable"}:
        return [text(phone, say("recipe_unclear"))]
    return _continue(seller, phone, draft, {"recipe": recipe})


def _continue(seller, phone: str, draft: SetupResult, ctx: dict) -> list[OutboundMessage]:
    q = next_question(draft, ctx)
    if q is not None:
        ctx.update(draft=draft.model_dump(), asking=q)
        store.set_state(phone, AWAITING_SETUP_ANSWER, ctx)
        return [text(phone, question_text(draft, q))]

    product_id = store.save_product(seller["id"], draft, ctx["overheads"])
    add_story_and_nutrition(seller, product_id)
    return price_check(phone, product_id)


def add_story_and_nutrition(seller, product_id: int) -> None:
    product = store.product_model(product_id)
    address = [part.strip() for part in (seller["address"] or "").split(",") if part.strip()]
    place = ", ".join(address[-2:]) if address else None
    maker = seller["business_name"] or seller["name"]
    story = run_story(product, maker=maker, place=place).note
    try:
        values = nutrition.estimate(product_id)
    except ValueError:
        values = None
    store.set_product_extras(product_id, story, values)


def price_check(phone: str, product_id: int) -> list[OutboundMessage]:
    """Cost per pack vs MRP for every pack size, then [Price OK] [Change MRP]."""
    product = store.product_model(product_id)
    lines = []
    for pack in product.pack_sizes:
        c = costing.cost_per_pack(pack.id)
        suggested = math.ceil(c.suggested_min_price_paise / 100) * 100  # up to the next rupee
        line = say(
            "price_line",
            pack=pack.label,
            cost=rupees(c.total_paise),
            suggested=rupees(suggested),
            mrp=rupees(c.mrp_paise),
            profit=rupees(abs(c.profit_at_mrp_paise)),
        )
        if c.profit_at_mrp_paise < 0:
            line += "\n" + say("price_loss_warning")
        lines.append(line)

    extras = []
    if product.allergens:
        extras.append(say("allergens_to_confirm", allergens=", ".join(product.allergens)))
    values = product.nutrition.model_dump().values() if product.nutrition else []
    filled, total = sum(v is not None for v in values), len(values)
    if filled and filled == total:
        extras.append(say("nutrition_ok"))
    elif filled:
        extras.append(say("nutrition_partial", filled=filled, total=total))
    else:
        extras.append(say("nutrition_missing"))

    store.set_state(phone, AWAITING_PRICE_OK, {"product_id": product_id})
    body = say(
        "price_check", product=product.name, lines="\n".join(lines), extras="\n".join(extras)
    )
    return [ask(phone, body, ("PRICE_OK", product_id), ("PRICE_EDIT", product_id))]


def on_button(seller, phone: str, action: str, product_id: int) -> list[OutboundMessage]:
    product = store.product(product_id)
    if product is None or product["seller_id"] != seller["id"]:
        return [text(phone, say("unknown_button"))]

    if action == "PRICE_OK":
        store.confirm_product(product_id)
        store.set_state(phone, "idle")
        return [text(phone, say("product_ready", product=product["name"]))]

    # PRICE_EDIT: ask for a new MRP, one pack size at a time
    packs = store.product_model(product_id).pack_sizes
    ctx = {"product_id": product_id, "pack_ids": [p.id for p in packs], "i": 0}
    store.set_state(phone, AWAITING_NEW_MRP, ctx)
    return [text(phone, say("ask_new_mrp", pack=packs[0].label))]


def _on_new_mrp(seller, phone: str, answer: str, ctx: dict) -> list[OutboundMessage]:
    product = store.product(ctx["product_id"])
    if product is None or product["seller_id"] != seller["id"]:
        store.set_state(phone, "idle")
        return [text(phone, say("unclear", what="that product"))]
    packs = store.product_model(ctx["product_id"]).pack_sizes
    if ctx["i"] >= len(packs):
        store.set_state(phone, "idle")
        return [text(phone, say("unclear", what="that product"))]
    value = parse_rupees(answer)
    if not value:
        return [
            text(
                phone, say("not_understood") + "\n" + say("ask_new_mrp", pack=packs[ctx["i"]].label)
            )
        ]
    store.set_mrp(ctx["pack_ids"][ctx["i"]], value)
    ctx["i"] += 1
    if ctx["i"] < len(ctx["pack_ids"]):
        store.set_state(phone, AWAITING_NEW_MRP, ctx)
        return [text(phone, say("ask_new_mrp", pack=packs[ctx["i"]].label))]
    return price_check(phone, ctx["product_id"])
