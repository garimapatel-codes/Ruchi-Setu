"""Showing stock in the chat, low-stock levels and warnings (chat and website)."""

import pytest
from fastapi.testclient import TestClient

from app.agents.matching import repair
from app.db import conn as db_conn
from app.db import get_conn
from app.db.seed import demo_seller_phone, seed
from app.models import InboundKind, InboundMessage, IntakeIntent, IntakeItem, IntakeResult
from app.orchestrator import low_stock, router, store

TODAY = "2026-12-16"


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-characters")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "test.db"))
    seed()
    queue: list[IntakeResult] = []
    monkeypatch.setattr(
        router,
        "run_intake",
        lambda text, products, today: repair(
            queue.pop(0) if queue else IntakeResult(intent=IntakeIntent.not_an_order), products
        ),
    )
    return queue


def say(text):
    msg = InboundMessage(
        phone=demo_seller_phone(), kind=InboundKind.text, text=text, received_at=f"{TODAY}T10:00"
    )
    return router.handle_message(msg)


def tap(button):
    msg = InboundMessage(
        phone=demo_seller_phone(),
        kind=InboundKind.button,
        button_payload=button,
        received_at=f"{TODAY}T10:01",
    )
    return router.handle_message(msg)


def sellable(pack_size_id):
    return next(i for i in low_stock.summary(1, TODAY) if i.pack_size_id == pack_size_id).sellable


# --- reading the seller's words -------------------------------------------------------


@pytest.mark.parametrize(
    "text", ["stock", "Stock?", "show my stock", "mango stock?", "kitna stock hai", "how many left"]
)
def test_stock_questions_are_recognised(text):
    assert low_stock.wants_stock(text)


@pytest.mark.parametrize("text", ["made 30 mango 200g, add to stock", "stock 5", "hello", None])
def test_other_messages_are_not_stock_questions(text):
    assert not low_stock.wants_stock(text)


def test_alert_level_sentences(db):
    refs = store.product_refs(1)
    product, packs, level = low_stock.parse_level(
        "alert me when mango pickle 200g is below 5", refs
    )
    assert (product.name, packs, level) == ("Mango Pickle", ["200 g jar"], 5)
    product, packs, level = low_stock.parse_level("notify me if chakli goes below 20", refs)
    assert (product.name, packs, level) == ("Rice Chakli", ["250 g pack"], 20)
    product, packs, _ = low_stock.parse_level("warn me when mango drops below 3", refs)
    assert packs == ["200 g jar", "500 g jar"]  # no pack given: every pack of it
    assert low_stock.parse_level("alert me when caviar is below 3", refs) is None


# --- counting -------------------------------------------------------------------------


def test_expired_jars_are_not_counted_as_sellable(db):
    before = sellable(1)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO batches (batch_no, product_id, pack_size_id, made_on, best_before,"
            " qty_made, qty_left) VALUES ('RS-OLD', 1, 1, '2026-01-01', '2026-06-01', 9, 9)"
        )
    item = next(i for i in low_stock.summary(1, TODAY) if i.pack_size_id == 1)
    assert item.sellable == before and item.expired == 9


# --- in the chat ----------------------------------------------------------------------


def test_stock_shows_every_pack_and_flags_low_ones(db):
    [reply] = say("stock")
    assert reply.text.startswith("📦 Your stock (packs you can sell)")
    assert "• Mango Pickle 200 g jar: 14" in reply.text
    assert "• Rice Chakli 250 g pack: 0  ⚠️ low" in reply.text
    assert "2 packs below the alert level." in reply.text


def test_stock_of_one_product(db):
    [reply] = say("mango stock?")
    assert reply.text.startswith("📦 Stock of Mango Pickle")
    assert "Rice Chakli" not in reply.text


def test_setting_a_level_by_chat(db):
    reply, *warnings = say("alert me when mango pickle 200g is below 5")
    assert reply.text == "Done. I'll warn you when Mango Pickle 200 g jar goes below 5."
    assert warnings and "Rice Chakli" in warnings[0].text  # demo chakli is already at 0
    item = next(i for i in low_stock.summary(1, TODAY) if i.pack_size_id == 1)
    assert item.alert_below == 5


def test_unclear_level_gets_an_example(db):
    [reply] = say("alert me when something is below 5")
    assert "e.g." in reply.text


def test_stock_question_mid_order_keeps_the_draft(db):
    item = IntakeItem(product_name_raw="mango pickle", quantity=2)
    db.append(IntakeResult(intent=IntakeIntent.new_order, items=[item]))
    say("2 mango pickle")
    assert store.get_state(demo_seller_phone())[0] == "filling_order"
    [reply] = say("stock")
    assert reply.text.startswith("📦")
    assert store.get_state(demo_seller_phone())[0] == "filling_order"


def test_confirming_an_order_that_drops_stock_low_warns_once(db):
    low_stock.set_level(1, 13)  # 14 x 200 g jars left; an order of 2 takes it to 12
    for i in low_stock.summary(1, TODAY):  # demo chakli/peanut are already low: warned before
        if i.low:
            low_stock.new_alerts(1, TODAY)
            break
    db.append(
        IntakeResult(
            intent=IntakeIntent.new_order,
            items=[IntakeItem(product_name_raw="mango pickle", pack_size_label="200g", quantity=2)],
            buyer_name="Ramesh Stores",
            delivery_date="2026-12-20",
        )
    )
    [summary] = say("Ramesh 2 mango pickle 200g sunday")
    out = tap(summary.buttons[0].id)
    warnings = [m for m in out if m.text and m.text.startswith("⚠️ Low stock")]
    assert len(warnings) == 1
    assert "Mango Pickle 200 g jar: 12 left (alert below 13)" in warnings[0].text
    assert out[-1].buttons[0].id.startswith("APPROVE:")  # the question stays last

    assert low_stock.new_alerts(1, TODAY) == []  # not again until stock is topped up


def test_a_new_batch_resets_the_warning(db):
    low_stock.set_level(1, 20)
    assert [i.pack_size_id for i in low_stock.new_alerts(1, TODAY)] == [1, 3, 4]
    with get_conn() as conn:
        conn.execute("UPDATE batches SET qty_left = qty_left + 30 WHERE pack_size_id = 1")
    low_stock.new_alerts(1, TODAY)  # back above: flag cleared
    with get_conn() as conn:
        conn.execute("UPDATE batches SET qty_left = 0 WHERE pack_size_id = 1")
    assert [i.pack_size_id for i in low_stock.new_alerts(1, TODAY)] == [1]


# --- on the website -------------------------------------------------------------------


@pytest.fixture
def api(db):
    from app.main import app

    client = TestClient(app)
    token = client.post(
        "/api/auth/login", json={"email": "lakshmi@example.com", "password": "demo1234"}
    ).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


def test_levels_api_lists_packs_with_levels(api):
    rows = api.get("/api/stock/levels").json()
    mango = next(r for r in rows if r["pack_size_id"] == 1)
    assert mango == {
        "pack_size_id": 1,
        "product_id": 1,
        "product": "Mango Pickle",
        "pack": "200 g jar",
        "sellable": 14,
        "expired": 0,
        "alert_below": 10,
        "low": False,
    }


def test_levels_api_sets_a_level_and_warns(api, monkeypatch):
    monkeypatch.setattr("app.notify.deliver", lambda out, seller_phone=None: "telegram")
    response = api.put("/api/stock/levels/1", json={"alert_below": 20})
    assert response.status_code == 200
    assert "Mango Pickle 200 g jar: 14 left (alert below 20)" in response.json()["low_stock_alert"]
    assert api.put("/api/stock/levels/999", json={"alert_below": 5}).status_code == 404
    assert api.put("/api/stock/levels/1", json={"alert_below": -1}).status_code == 422


def test_website_correction_that_drops_stock_low_warns(api, monkeypatch):
    sent = []
    monkeypatch.setattr("app.notify.deliver", lambda out, seller_phone=None: sent.append(out))
    low_stock.new_alerts(1, TODAY)  # demo packs already low were warned about before
    batch = api.get("/api/stock").json()[0]
    response = api.patch(f"/api/batches/{batch['id']}", json={"qty_left": 1, "reason": "broken"})
    assert "⚠️ Low stock" in response.json()["low_stock_alert"]
    assert sent and sent[0].to == demo_seller_phone()


def test_levels_api_needs_a_login(db):
    from app.main import app

    assert TestClient(app).get("/api/stock/levels").status_code == 401
