"""The orchestrator: decides the next step for every message. Plain rules, no AI.

Flows (CONTRACTS.md §5): FSSAI certificate photo (§5a), orders (§5b), stock-in (§5c).
Sellers register on the website first; product setup by chat comes later.
"""

import os
from datetime import date
from pathlib import Path

from app.agents import read_certificate, run_intake
from app.agents.intake import normalise_phone
from app.labels import make_label
from app.models import (
    FssaiNotVerified,
    InboundKind,
    InboundMessage,
    IntakeIntent,
    OrderStatus,
    OutboundKind,
    OutboundMessage,
)
from app.orchestrator import drafts, low_stock, product_setup, store
from app.orchestrator.out import ask as _ask
from app.orchestrator.out import doc as _doc
from app.orchestrator.out import nice_date, rupees
from app.orchestrator.out import text as _text
from app.orchestrator.replies import say
from app.tools import batches, fssai, shortfall, stock
from app.whatsapp import download_media

# Conversation states (stored per phone in conversation_state)
IDLE = "idle"
AWAITING_BUYER_PHONE = "awaiting_buyer_phone"
AWAITING_CONFIRM = "awaiting_confirm"
AWAITING_APPROVE = "awaiting_approve"
AWAITING_DELAY_OK = "awaiting_delay_ok"
AWAITING_STOCK_OK = "awaiting_stock_ok"


# --- small helpers -----------------------------------------------------------


def _today(msg: InboundMessage) -> str:
    return (msg.received_at or "")[:10] or date.today().isoformat()


def _register_link() -> str:
    return os.getenv("DASHBOARD_URL", "http://localhost:5173") + "/register"


# --- entry point -------------------------------------------------------------


def handle_message(msg: InboundMessage) -> list[OutboundMessage]:
    """Decide what happens next for one inbound message. See CONTRACTS.md §5."""
    seller = store.seller_by_phone(msg.phone)
    if seller is None:
        return [_text(msg.phone, say("register_first", link=_register_link()))]

    state, ctx = store.get_state(msg.phone)

    if msg.kind == InboundKind.button and msg.button_payload:
        return _on_button(seller, msg, state, ctx)

    if state == AWAITING_BUYER_PHONE and msg.kind in (InboundKind.contacts, InboundKind.text):
        return _on_buyer_phone(seller, msg, ctx)

    # Stock questions work any time, even halfway through an order (the draft stays).
    if msg.kind in (InboundKind.text, InboundKind.audio) and msg.text:
        if low_stock.wants_level(msg.text):
            return _set_alert_level(seller, msg)
        if low_stock.wants_stock(msg.text):
            return _show_stock(seller, msg)

    if state in drafts.STATES and msg.kind in (
        InboundKind.text,
        InboundKind.audio,
        InboundKind.contacts,
    ):
        refs = store.product_refs(seller["id"])
        return drafts.on_answer(
            seller, msg, state, ctx, read_whole=lambda t: run_intake(t, refs, _today(msg))
        )

    if msg.kind == InboundKind.image and msg.media_id:
        return _on_certificate(seller, msg)

    if state in product_setup.STATES and msg.kind in (InboundKind.text, InboundKind.audio):
        return product_setup.on_text(seller, msg, state, ctx)

    if msg.kind in (InboundKind.text, InboundKind.audio) and msg.text:
        return _on_text(seller, msg)

    return [_text(msg.phone, say("help"))]


# --- stock -------------------------------------------------------------------------


def _show_stock(seller, msg: InboundMessage) -> list[OutboundMessage]:
    items = low_stock.summary(seller["id"], _today(msg))
    product = low_stock.product_in(msg.text, store.product_refs(seller["id"]))
    if product is not None:
        items = [i for i in items if i.product_id == product.product_id]
    return [_text(msg.phone, low_stock.stock_text(items, product.name if product else None))]


def _set_alert_level(seller, msg: InboundMessage) -> list[OutboundMessage]:
    parsed = low_stock.parse_level(msg.text, store.product_refs(seller["id"]))
    if parsed is None:
        return [_text(msg.phone, say("alert_level_unclear"))]
    product, packs, level = parsed
    for label in packs:
        pack = store.pack_size(product.product_id, label)
        low_stock.set_level(pack["id"], level)
    done = say("alert_level_set", product=product.name, packs=" and ".join(packs), level=level)
    out = [_text(msg.phone, done)]
    return _with_stock_alerts(seller, msg, out)


def _with_stock_alerts(seller, msg: InboundMessage, out: list) -> list[OutboundMessage]:
    """After stock changes: warn once about packs that just went below their level."""
    items = low_stock.new_alerts(seller["id"], _today(msg))
    if items:
        alert = _text(msg.phone, low_stock.alert_text(items))
        # Keep a question with buttons (Approve / Redo...) as the last message.
        if out and out[-1].kind == OutboundKind.buttons:
            out.insert(len(out) - 1, alert)
        else:
            out.append(alert)
    return out


# --- FSSAI certificate photo ----------------------------------------------------


def _on_certificate(seller, msg: InboundMessage) -> list[OutboundMessage]:
    try:
        image = download_media(msg.media_id)
    except NotImplementedError:
        return [_text(msg.phone, say("photos_not_ready"))]

    read = read_certificate(image)
    if "ai_unavailable" in read.missing_fields:
        return [_text(msg.phone, say("ai_down"))]
    if "not_a_certificate" in read.missing_fields:
        return [_text(msg.phone, say("not_a_certificate"))]
    if read.fssai_number is None:
        return [_text(msg.phone, say("cert_unreadable"))]

    store.save_certificate(seller["id"], read)
    check = fssai.check(seller["id"])
    store.set_fssai_verified(seller["id"], check.ok_to_label)
    if check.ok_to_label:
        until = nice_date(read.valid_until) + " " + read.valid_until[:4] if read.valid_until else ""
        return [_text(msg.phone, say("fssai_verified", number=read.fssai_number, until=until))]
    return [
        _text(
            msg.phone,
            say(
                "fssai_problems",
                missing="\n".join(f"• {m}" for m in check.missing),
                guidance=check.guidance,
            ),
        )
    ]


# --- free text: one intake call ----------------------------------------------


def _on_text(seller, msg: InboundMessage) -> list[OutboundMessage]:
    if product_setup.wants_to_start(msg.text):
        return product_setup.start(msg.phone)

    result = run_intake(msg.text, store.product_refs(seller["id"]), _today(msg))

    if result.intent == IntakeIntent.new_order:
        return drafts.start_order(seller, msg.phone, result, _today(msg))
    if result.intent == IntakeIntent.add_stock:
        return drafts.start_stock(seller, msg.phone, result, _today(msg))
    if "ai_unavailable" in result.missing_fields:
        return [_text(msg.phone, say("ai_down"))]
    return [_text(msg.phone, say("help"))]


def _on_buyer_phone(seller, msg: InboundMessage, ctx: dict) -> list[OutboundMessage]:
    order_id = ctx.get("order_id")
    phone = normalise_phone(msg.contact_phone or msg.text)
    if phone is None:
        return [_text(msg.phone, say("bad_phone"))]
    name = msg.contact_name or ctx.get("buyer_name") or "Buyer"
    buyer_id = store.upsert_buyer(seller["id"], name, phone)
    store.set_order_buyer(order_id, buyer_id)
    store.set_order_status(order_id, OrderStatus.awaiting_confirm)
    return _send_summary(msg.phone, order_id)


def _send_summary(seller_phone: str, order_id: int) -> list[OutboundMessage]:
    seller = store.seller_by_phone(seller_phone)
    order = store.order(order_id, seller["id"])
    lines = store.order_lines(order_id)
    buyer = store.buyer(order["buyer_id"])
    text = say(
        "order_summary",
        lines=" + ".join(
            f"{li['quantity']} × {li['product_name']} {li['pack_label']}" for li in lines
        ),
        buyer=buyer["name"],
        date=nice_date(order["delivery_date"]),
        total=rupees(sum(li["quantity"] * li["sale_price_paise"] for li in lines)),
    )
    store.set_state(seller_phone, AWAITING_CONFIRM, {"order_id": order_id})
    return [_ask(seller_phone, text, ("YES", order_id), ("NO", order_id))]


# --- stock-in ----------------------------------------------------------------


def _stock_confirm(seller, phone: str, d: dict) -> list[OutboundMessage]:
    """All of product, pack and quantity known: show the batch and ask to add it."""
    prod = store.product(d["product_id"])
    pack = store.pack_size(d["product_id"], d["pack"])
    if prod is None or pack is None or prod["seller_id"] != seller["id"]:
        store.set_state(phone, IDLE)
        return [_text(phone, say("unclear", what="that product"))]
    if not prod["shelf_life_days"]:
        store.set_state(phone, IDLE)
        return [_text(phone, say("no_shelf_life", product=prod["name"]))]

    made_on = d["made_on"]
    best = date.fromisoformat(made_on).toordinal() + prod["shelf_life_days"]
    draft = {"product_id": prod["id"], "pack_size_id": pack["id"], "qty": d["qty"]}
    draft["made_on"] = made_on
    store.set_state(phone, AWAITING_STOCK_OK, {"stock": draft})
    text = say(
        "stock_confirm",
        qty=d["qty"],
        product=prod["name"],
        pack=pack["label"],
        made=nice_date(made_on),
        best=nice_date(date.fromordinal(best).isoformat()),
    )
    return [_ask(phone, text, ("STOCK_OK", 0))]


# --- buttons -----------------------------------------------------------------


def _on_button(seller, msg: InboundMessage, state: str, ctx: dict) -> list[OutboundMessage]:
    action, _, raw_id = msg.button_payload.partition(":")
    phone = msg.phone

    if action == "STOCK_OK" and state == AWAITING_STOCK_OK and ctx.get("stock"):
        return _with_stock_alerts(seller, msg, _add_batch(seller, phone, ctx["stock"]))
    if action in ("PRICE_OK", "PRICE_EDIT") and raw_id.isdigit():
        return product_setup.on_button(seller, phone, action, int(raw_id))
    if action in drafts.PICK_ACTIONS:
        picked = drafts.on_pick(seller, phone, action, raw_id, state, ctx)
        return picked if picked is not None else [_text(phone, say("unknown_button"))]

    order = store.order(int(raw_id), seller["id"]) if raw_id.isdigit() else None
    if order is None:
        return [_text(phone, say("unknown_button"))]
    order_id = order["id"]

    if action == "YES" and order["status"] == OrderStatus.awaiting_confirm:
        return _with_stock_alerts(seller, msg, _confirm(seller, phone, order_id))
    if action == "NO" and order["status"] == OrderStatus.awaiting_confirm:
        stock.release(order_id)
        store.set_order_status(order_id, OrderStatus.cancelled)
        store.set_state(phone, IDLE)
        return _with_stock_alerts(seller, msg, [_text(phone, say("cancelled"))])
    if action == "APPROVE" and order["status"] == OrderStatus.label_pending:
        return _approve(seller, phone, order, ctx)
    if action == "REDO" and order["status"] == OrderStatus.label_pending:
        stock.release(order_id)
        store.set_order_status(order_id, OrderStatus.cancelled)
        store.set_state(phone, IDLE)
        return _with_stock_alerts(seller, msg, [_text(phone, say("ask_what_to_fix"))])
    if action in ("SEND", "SKIP") and state == AWAITING_DELAY_OK:
        store.set_state(phone, IDLE)
        if action == "SKIP":
            return [_text(phone, say("delay_skipped"))]
        buyer = store.buyer(order["buyer_id"])
        return [
            _text(buyer["phone"], ctx.get("draft", ""), buyer=True),
            _text(phone, say("delay_sent", buyer=buyer["name"])),
        ]
    return [_text(phone, say("unknown_button"))]


def _confirm(seller, phone: str, order_id: int) -> list[OutboundMessage]:
    check = fssai.check(seller["id"])
    if not check.ok_to_label:
        store.set_state(phone, IDLE)
        return [
            _text(
                phone,
                say(
                    "fssai_blocked",
                    missing="\n".join(f"• {m}" for m in check.missing),
                    guidance=check.guidance,
                ),
            )
        ]

    reserve = stock.reserve(order_id)
    if reserve.fully_covered:
        return _make_labels(phone, order_id, reserve)

    plan = shortfall.plan(order_id, reserve)
    store.set_order_status(order_id, OrderStatus.short)
    store.set_state(
        phone, AWAITING_DELAY_OK, {"order_id": order_id, "draft": plan.delay_message_draft}
    )
    buyer = store.buyer(store.order(order_id, seller["id"])["buyer_id"])
    text = say(
        "shortfall",
        lines="\n".join(
            f"• {ln.short_qty} × {ln.product_name} {ln.pack_size_label} short "
            f"({ln.batches_needed} batch{'es' if ln.batches_needed > 1 else ''})"
            for ln in plan.lines
        ),
        ingredients=", ".join(f"{i.qty:g} {i.unit} {i.name}" for i in plan.ingredients),
        ready=nice_date(plan.ready_by),
        buyer=buyer["name"],
        draft=plan.delay_message_draft,
    )
    return [_ask(phone, text, ("SEND", order_id), ("SKIP", order_id))]


def _make_labels(phone: str, order_id: int, reserve) -> list[OutboundMessage]:
    try:
        results = [
            make_label(item.order_item_id, a.batch_id)
            for item in reserve.items
            for a in item.allocations
        ]
    except (FssaiNotVerified, NotImplementedError):
        store.set_state(phone, IDLE)
        return [_text(phone, say("label_failed"))]

    store.set_order_status(order_id, OrderStatus.label_pending)
    store.set_state(
        phone, AWAITING_APPROVE, {"order_id": order_id, "pdfs": [r.pdf_path for r in results]}
    )
    docs = [
        _doc(phone, r.pdf_path, f"Label {n + 1} of {len(results)}") for n, r in enumerate(results)
    ]
    return [*docs, _ask(phone, say("labels_ready"), ("APPROVE", order_id), ("REDO", order_id))]


def _approve(seller, phone: str, order, ctx: dict) -> list[OutboundMessage]:
    order_id = order["id"]
    store.approve_labels(order_id)
    store.set_order_status(order_id, OrderStatus.approved)
    store.set_state(phone, IDLE)

    buyer = store.buyer(order["buyer_id"])
    stories = [li["story"] for li in store.order_lines(order_id) if li["story"]]
    note = say("buyer_note", buyer=buyer["name"], seller=seller["name"], story="\n".join(stories))
    db_labels = store.order_labels(order_id)
    if db_labels:
        pdfs = [
            row["pdf_path"]
            for row in db_labels
            if row["pdf_path"] and Path(row["pdf_path"]).is_file()
        ]
    else:
        pdfs = ctx.get("pdfs", []) if ctx.get("order_id") == order_id else []
    pdfs = list(dict.fromkeys(p for p in pdfs if p))
    return [
        _text(buyer["phone"], note.strip(), buyer=True),
        *[_doc(buyer["phone"], p, "Product label", buyer=True) for p in pdfs],
        _text(phone, say("approved_seller", buyer=buyer["name"])),
    ]


def _add_batch(seller, phone: str, draft: dict) -> list[OutboundMessage]:
    prod = store.product(draft["product_id"])
    pack = store.pack_size_by_id(draft["pack_size_id"])
    if (
        prod is None
        or pack is None
        or prod["seller_id"] != seller["id"]
        or pack["product_id"] != prod["id"]
    ):
        store.set_state(phone, IDLE)
        return [_text(phone, say("unclear", what="that product"))]
    batch = batches.create_batch(
        draft["product_id"], draft["pack_size_id"], draft["qty"], draft["made_on"]
    )
    store.set_state(phone, IDLE)
    out = [_text(phone, say("batch_added", batch_no=batch.batch_no))]

    # A new batch may now cover an order that was short: try them, oldest delivery first.
    for order in store.short_orders(seller["id"]):
        stock.release(order["id"])
        reserve = stock.reserve(order["id"])
        if reserve.fully_covered:
            buyer = store.buyer(order["buyer_id"])
            out.append(
                _text(phone, say("short_now_covered", order_id=order["id"], buyer=buyer["name"]))
            )
            out.extend(_make_labels(phone, order["id"], reserve))
            break  # one order at a time, so the APPROVE button stays clear
    return out
