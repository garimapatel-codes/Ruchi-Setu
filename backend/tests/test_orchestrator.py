"""Orchestrator tests: whole chat flows on a throwaway database.

The AI agent, stock tools, shortfall planner and label maker are replaced with fakes,
so these tests run without Lyzr credits and before every teammate's part is finished.
"""

import pytest

from app.db import conn as db_conn
from app.db.seed import seed
from app.models import (
    Allocation,
    Batch,
    CertificateRead,
    FssaiCheck,
    FssaiType,
    InboundKind,
    InboundMessage,
    IngredientNeed,
    IntakeIntent,
    IntakeItem,
    IntakeResult,
    ItemReserve,
    LabelResult,
    OutboundKind,
    ReserveResult,
    ShortfallLine,
    ShortfallPlan,
    StockIn,
)
from app.orchestrator import router, store

SELLER = "919900000001"  # Lakshmi Home Foods in seed.py
RAMESH = "919900000002"
TODAY = "2026-12-09"


# --- test setup --------------------------------------------------------------


@pytest.fixture
def fakes(tmp_path, monkeypatch):
    """Fresh demo database + fake tools. Returns a dict to steer the fakes per test."""
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "test.db"))
    seed()

    f = {"intake": None, "fssai_ok": True, "short": 0, "released": [], "batches": []}

    monkeypatch.setattr(router, "run_intake", lambda text, products, today: f["intake"])

    def fake_check(seller_id):
        ok = f["fssai_ok"]
        return FssaiCheck(
            has_number=True,
            format_ok=True,
            type_held=FssaiType.basic_registration,
            type_needed=FssaiType.basic_registration,
            not_expired=ok,
            expires_within_60_days=False,
            ok_to_label=ok,
            missing=[] if ok else ["Your registration expired on 31 Mar 2026"],
            guidance="" if ok else "Renew on https://foscos.fssai.gov.in",
        )

    def fake_reserve(order_id):
        items = store.order_lines(order_id)
        return ReserveResult(
            order_id=order_id,
            items=[
                ItemReserve(
                    order_item_id=li["id"],
                    allocations=[Allocation(batch_id=1, batch_no="RS-MNG-261001-01", qty=1)],
                    short_qty=f["short"] if n == 0 else 0,
                )
                for n, li in enumerate(items)
            ],
        )

    def fake_plan(order_id, reserve):
        return ShortfallPlan(
            order_id=order_id,
            lines=[
                ShortfallLine(
                    order_item_id=reserve.items[0].order_item_id,
                    product_name="Mango Pickle",
                    pack_size_label="200 g jar",
                    short_qty=f["short"],
                    batches_needed=1,
                )
            ],
            ingredients=[IngredientNeed(name="raw mango", qty=5, unit="kg")],
            ready_by="2026-12-10",
            delay_message_draft="Namaste Ramesh ji, your order will be ready by 10 Dec.",
        )

    def fake_label(order_item_id, batch_id):
        return LabelResult(
            order_item_id=order_item_id,
            batch_id=batch_id,
            pdf_path=f"data/labels/{order_item_id}-{batch_id}.pdf",
            qr_url="https://example.com/p/RS-MNG-261001-01",
        )

    def fake_create_batch(product_id, pack_size_id, qty, made_on):
        f["batches"].append((product_id, pack_size_id, qty, made_on))
        return Batch(
            id=99,
            batch_no="RS-MNG-261209-01",
            product_id=product_id,
            pack_size_id=pack_size_id,
            made_on=made_on,
            best_before="2027-06-07",
            qty_made=qty,
            qty_left=qty,
        )

    monkeypatch.setattr(router.fssai, "check", fake_check)
    monkeypatch.setattr(router.stock, "reserve", fake_reserve)
    monkeypatch.setattr(router.stock, "release", lambda order_id: f["released"].append(order_id))
    monkeypatch.setattr(router.shortfall, "plan", fake_plan)
    monkeypatch.setattr(router, "make_label", fake_label)
    monkeypatch.setattr(router.batches, "create_batch", fake_create_batch)
    return f


def text(body: str, phone: str = SELLER) -> InboundMessage:
    return InboundMessage(
        phone=phone, kind=InboundKind.text, text=body, received_at=f"{TODAY}T10:00:00"
    )


def tap(payload: str) -> InboundMessage:
    return InboundMessage(
        phone=SELLER,
        kind=InboundKind.button,
        button_payload=payload,
        received_at=f"{TODAY}T10:01:00",
    )


def order_intake(phone: str | None = "919900000002", price: int | None = None) -> IntakeResult:
    return IntakeResult(
        intent=IntakeIntent.new_order,
        items=[
            IntakeItem(
                product_id=1,
                product_name_raw="mango",
                pack_size_label="200 g jar",
                quantity=24,
                sale_price_paise=price,
            ),
            IntakeItem(
                product_id=2, product_name_raw="chakli", pack_size_label="250 g pack", quantity=10
            ),
        ],
        buyer_name="Ramesh Stores",
        buyer_phone=phone,
        delivery_date="2026-12-11",
        missing_fields=[] if phone else ["buyer_phone"],
        confidence=0.9,
    )


def place_order(fakes) -> int:
    """Send an order and return its id (read from the YES button)."""
    fakes["intake"] = order_intake()
    out = router.handle_message(text("Ramesh Stores 9900000002 wants ..."))
    return int(out[0].buttons[0].id.split(":")[1])


# --- tests -------------------------------------------------------------------


def test_unregistered_phone_is_sent_to_register(fakes):
    out = router.handle_message(text("hi", phone="919811111111"))
    assert "register" in out[0].text.lower()


def test_order_gets_summary_with_total_and_buttons(fakes):
    fakes["intake"] = order_intake()
    out = router.handle_message(text("Ramesh Stores 9900000002 wants ..."))
    msg = out[0]
    assert msg.kind == OutboundKind.buttons
    assert "24 × Mango Pickle 200 g jar + 10 × Rice Chakli 250 g pack" in msg.text
    assert "Ramesh Stores, Fri 11 Dec" in msg.text
    assert "₹3,780" in msg.text  # 24 × 120 + 10 × 90
    assert [b.title for b in msg.buttons] == ["Yes", "No"]


def test_yes_reserves_and_sends_labels_then_approve_reaches_buyer(fakes):
    order_id = place_order(fakes)

    out = router.handle_message(tap(f"YES:{order_id}"))
    docs = [m for m in out if m.kind == OutboundKind.document]
    assert len(docs) == 2  # one label per item + batch
    assert out[-1].buttons[0].id == f"APPROVE:{order_id}"

    out = router.handle_message(tap(f"APPROVE:{order_id}"))
    to_buyer = [m for m in out if m.to == RAMESH]
    assert to_buyer and all(m.is_business_initiated for m in to_buyer)
    assert sum(m.kind == OutboundKind.document for m in to_buyer) == 2
    assert out[-1].to == SELLER and "Sent to Ramesh Stores" in out[-1].text
    assert store.order(order_id, 1)["status"] == "approved"


def test_missing_buyer_phone_is_asked_then_contact_card_continues(fakes):
    fakes["intake"] = order_intake(phone=None).model_copy(update={"buyer_name": "Meena Stores"})
    out = router.handle_message(text("Meena Stores wants 24 mango by Friday"))
    assert "What's Meena Stores's phone number?" in out[0].text

    contact = InboundMessage(
        phone=SELLER,
        kind=InboundKind.contacts,
        contact_name="Meena Stores",
        contact_phone="+91 99000 00077",
        received_at=f"{TODAY}T10:02:00",
    )
    out = router.handle_message(contact)
    assert out[0].buttons[0].id.startswith("YES:")


def test_a_buyer_sold_to_before_is_remembered(fakes):
    """Ramesh Stores is in the demo data, so his number isn't asked again."""
    fakes["intake"] = order_intake(phone=None)
    out = router.handle_message(text("Ramesh wants 24 mango by Friday"))
    assert out[0].buttons[0].id.startswith("YES:")
    assert "for Ramesh Stores" in out[0].text


def test_no_cancels_and_gives_jars_back(fakes):
    order_id = place_order(fakes)
    out = router.handle_message(tap(f"NO:{order_id}"))
    assert "cancelled" in out[0].text.lower()
    assert fakes["released"] == [order_id]
    assert store.order(order_id, 1)["status"] == "cancelled"


def test_short_stock_sends_plan_and_delay_goes_only_after_send(fakes):
    fakes["short"] = 10
    order_id = place_order(fakes)

    out = router.handle_message(tap(f"YES:{order_id}"))
    assert all(m.to == SELLER for m in out)  # nothing to the buyer yet
    assert "Not enough stock" in out[-1].text  # a low-stock warning may come just before
    assert [b.id for b in out[-1].buttons] == [f"SEND:{order_id}", f"SKIP:{order_id}"]
    assert store.order(order_id, 1)["status"] == "short"

    out = router.handle_message(tap(f"SEND:{order_id}"))
    assert out[0].to == RAMESH and "ready by 10 Dec" in out[0].text


def test_expired_fssai_blocks_labels(fakes):
    fakes["fssai_ok"] = False
    order_id = place_order(fakes)
    out = router.handle_message(tap(f"YES:{order_id}"))
    assert "FSSAI" in out[0].text and "expired" in out[0].text
    assert not any(m.kind == OutboundKind.document for m in out)


def test_price_above_mrp_is_refused(fakes):
    fakes["intake"] = order_intake(price=15000)  # MRP is ₹120
    out = router.handle_message(text("... at 150 each"))
    assert "above the MRP" in out[0].text


def test_stock_in_confirm_then_batch_created(fakes):
    fakes["intake"] = IntakeResult(
        intent=IntakeIntent.add_stock,
        stock=StockIn(
            product_id=1,
            product_name_raw="mango",
            pack_size_label="200 g jar",
            quantity=30,
            made_on=TODAY,
        ),
        confidence=0.95,
    )
    out = router.handle_message(text("made 30 mango 200g today"))
    assert "30 × Mango Pickle 200 g jar" in out[0].text
    assert "best before Mon 7 Jun" in out[0].text  # 180 days shelf life

    out = router.handle_message(tap("STOCK_OK:0"))
    assert fakes["batches"] == [(1, 1, 30, TODAY)]
    assert "RS-MNG-261209-01" in out[0].text


def test_ai_down_gets_polite_retry_message(fakes):
    fakes["intake"] = IntakeResult(
        intent=IntakeIntent.not_an_order, missing_fields=["ai_unavailable"]
    )
    out = router.handle_message(text("Ramesh wants 24 mango"))
    assert "couldn't read" in out[0].text


def test_button_for_someone_elses_or_old_order_is_ignored(fakes):
    out = router.handle_message(tap("YES:9999"))
    assert "expired" in out[0].text


# --- FSSAI certificate photo -------------------------------------------------


def photo() -> InboundMessage:
    return InboundMessage(
        phone=SELLER, kind=InboundKind.image, media_id="m1", received_at=f"{TODAY}T09:00:00"
    )


def test_certificate_photo_is_read_saved_and_verified(fakes, monkeypatch):
    monkeypatch.setattr(router, "download_media", lambda media_id: b"jpeg-bytes")
    monkeypatch.setattr(
        router,
        "read_certificate",
        lambda image: CertificateRead(
            fssai_number="21224012000999",
            fssai_type=FssaiType.basic_registration,
            valid_until="2027-03-31",
            confidence=0.9,
        ),
    )
    out = router.handle_message(photo())
    assert "FSSAI verified" in out[0].text and "21224012000999" in out[0].text
    seller = store.seller_by_phone(SELLER)
    assert seller["fssai_number"] == "21224012000999"
    assert seller["fssai_valid_until"] == "2027-03-31"
    assert seller["fssai_verified"] == 1


def test_blurry_certificate_asks_for_a_sharper_photo(fakes, monkeypatch):
    monkeypatch.setattr(router, "download_media", lambda media_id: b"jpeg-bytes")
    monkeypatch.setattr(
        router,
        "read_certificate",
        lambda image: CertificateRead(missing_fields=["fssai_number"], confidence=0.3),
    )
    out = router.handle_message(photo())
    assert "sharper photo" in out[0].text


def test_photo_before_media_download_exists(fakes, monkeypatch):
    def not_ready(media_id):
        raise NotImplementedError

    monkeypatch.setattr(router, "download_media", not_ready)
    out = router.handle_message(photo())
    assert "website" in out[0].text


def test_approve_uses_persisted_labels_when_ctx_lacks_pdfs(fakes, tmp_path):
    order_id = place_order(fakes)
    router.handle_message(tap(f"YES:{order_id}"))

    # Clear pdfs from conversation_state context (simulating state reset or API approval)
    store.set_state(SELLER, router.AWAITING_APPROVE, {"order_id": order_id})

    pdf_file = tmp_path / "label.pdf"
    pdf_file.write_bytes(b"%PDF-1.4")

    with db_conn.get_conn() as conn:
        item_ids = [
            r["id"]
            for r in conn.execute(
                "SELECT id FROM order_items WHERE order_id = ? ORDER BY id", (order_id,)
            ).fetchall()
        ]
        # Insert two rows pointing to the same PDF to also verify deduplication
        conn.execute(
            "INSERT INTO labels (order_item_id, batch_id, pdf_path, qr_url, created_at) "
            "VALUES (?, 1, ?, 'http://localhost/p/1', '2026-12-10T10:00:00')",
            (item_ids[0], str(pdf_file)),
        )
        conn.execute(
            "INSERT INTO labels (order_item_id, batch_id, pdf_path, qr_url, created_at) "
            "VALUES (?, 4, ?, 'http://localhost/p/2', '2026-12-10T10:00:00')",
            (item_ids[1], str(pdf_file)),
        )

    out = router.handle_message(tap(f"APPROVE:{order_id}"))
    docs = [m for m in out if m.to == RAMESH and m.kind == OutboundKind.document]
    assert len(docs) == 1
    assert docs[0].document_path == str(pdf_file)
    assert store.order(order_id, 1)["status"] == "approved"


def test_approve_skips_missing_persisted_pdf_files_safely(fakes, tmp_path):
    order_id = place_order(fakes)
    router.handle_message(tap(f"YES:{order_id}"))

    missing_pdf = tmp_path / "deleted.pdf"
    with db_conn.get_conn() as conn:
        item_id = conn.execute(
            "SELECT id FROM order_items WHERE order_id = ? LIMIT 1", (order_id,)
        ).fetchone()["id"]
        conn.execute(
            "INSERT INTO labels (order_item_id, batch_id, pdf_path, qr_url, created_at) "
            "VALUES (?, 1, ?, 'http://localhost/p/1', '2026-12-10T10:00:00')",
            (item_id, str(missing_pdf)),
        )

    out = router.handle_message(tap(f"APPROVE:{order_id}"))
    buyer_msgs = [m for m in out if m.to == RAMESH]
    assert len(buyer_msgs) == 1
    assert buyer_msgs[0].kind == OutboundKind.text
    assert out[-1].to == SELLER and "Sent to Ramesh Stores" in out[-1].text
    assert store.order(order_id, 1)["status"] == "approved"


def test_approve_with_no_labels_still_notifies_buyer_and_seller(fakes):
    order_id = place_order(fakes)
    router.handle_message(tap(f"YES:{order_id}"))
    store.set_state(SELLER, router.AWAITING_APPROVE, {"order_id": order_id})

    out = router.handle_message(tap(f"APPROVE:{order_id}"))
    buyer_msgs = [m for m in out if m.to == RAMESH]
    assert len(buyer_msgs) == 1
    assert buyer_msgs[0].kind == OutboundKind.text
    assert out[-1].to == SELLER and "Sent to Ramesh Stores" in out[-1].text
    assert store.order(order_id, 1)["status"] == "approved"
