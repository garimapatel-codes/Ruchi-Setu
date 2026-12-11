"""Product setup by chat: recipe -> missing questions -> save -> price check -> Price OK.

The setup agent and story writer are faked (no AI calls). Costing and nutrition are the real
tools, on a throwaway database.
"""

import pytest

from app.db import conn as db_conn
from app.db import get_conn
from app.db.seed import seed
from app.models import (
    InboundKind,
    InboundMessage,
    Ingredient,
    OutboundKind,
    PackSizeIn,
    SetupResult,
    StoryResult,
)
from app.orchestrator import product_setup, router, store
from app.orchestrator.product_setup import parse_days, parse_overheads, parse_rupees

SELLER = "919900000001"

LEMON = SetupResult(
    name="Lemon Pickle",
    veg=True,
    ingredients=[
        Ingredient(
            name="lemons",
            qty_per_batch=4,
            unit="kg",
            cost_per_unit_paise=8000,
            nutrition_key="lemon",
        ),
        Ingredient(name="salt", qty_per_batch=0.6, unit="kg", nutrition_key="salt"),
        Ingredient(name="turmeric", qty_per_batch=0.05, unit="kg", nutrition_key="turmeric"),
    ],
    allergens=[],
    pack_sizes=[PackSizeIn(label="200 g jar", net_qty_g=200, mrp_paise=11000, units_per_batch=25)],
    shelf_life_days=None,
    storage_instructions="Keep in a cool dry place.",
    batch_yield_g=5000,
    missing_fields=["shelf_life_days", "ingredient_costs"],
)


@pytest.fixture
def chat(tmp_path, monkeypatch):
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "test.db"))
    seed()
    f = {"setup": LEMON, "recipes": []}

    def fake_setup(recipe):
        f["recipes"].append(recipe)
        return f["setup"]

    monkeypatch.setattr(product_setup, "run_setup", fake_setup)
    monkeypatch.setattr(
        product_setup,
        "run_story",
        lambda product, maker=None, place=None: StoryResult(
            product_id=product.id, note=f"{product.name} by {maker} in {place}."
        ),
    )

    def send(body: str = "", button: str | None = None):
        msg = InboundMessage(
            phone=SELLER,
            kind=InboundKind.button if button else InboundKind.text,
            text=None if button else body,
            button_payload=button,
            received_at="2026-12-11T10:00:00",
        )
        return router.handle_message(msg)

    f["send"] = send
    return f


def lemon_row():
    with get_conn() as conn:
        return conn.execute("SELECT * FROM products WHERE name = 'Lemon Pickle'").fetchone()


# --- the full happy path -----------------------------------------------------


def test_add_product_asks_only_what_is_missing_then_price_check(chat):
    send = chat["send"]
    assert "Tell me about your product" in send("add product")[0].text

    out = send("My lemon pickle: 4 kg lemons at 80 a kg, 600 g salt ...")
    assert "How long does Lemon Pickle stay good" in out[0].text  # shelf life first, never guessed

    assert "salt, per kg" in send("6 months")[0].text
    assert "turmeric, per kg" in send("20")[0].text
    assert "3 numbers" in send("300")[0].text

    out = send("15 3 8")
    msg = out[0]
    assert msg.kind == OutboundKind.buttons
    # 4 kg x ₹80 + 0.6 kg x ₹20 + 0.05 kg x ₹300 = ₹347 per batch / 25 jars = ₹13.88
    # + ₹15 jar + ₹3 gas + ₹8 time = ₹39.88; suggested ₹39.88 x 1.2 = ₹47.86 -> ₹48
    assert "cost ₹39.88" in msg.text
    assert "suggested min ₹48" in msg.text
    assert "MRP ₹110" in msg.text and "profit ₹70.12" in msg.text
    assert [b.title for b in msg.buttons] == ["Price OK", "Change MRP"]
    assert "Nutrition" in msg.text and "✓" in msg.text  # IFCT values now filled for demo items

    row = lemon_row()
    assert row["shelf_life_days"] == 180
    assert row["code"] == "LMN"
    assert row["prices_confirmed"] == 0
    assert "Lakshmi" in row["story"] and "Hubballi" in row["story"]

    product_id = row["id"]
    out = send(button=f"PRICE_OK:{product_id}")
    assert "Lemon Pickle is ready" in out[0].text
    assert lemon_row()["prices_confirmed"] == 1
    assert store.get_state(SELLER)[0] == "idle"


def test_new_product_can_be_ordered_right_away(chat):
    send = chat["send"]
    for answer in ("add product", "recipe", "6 months", "20", "300", "15 3 8"):
        send(answer)
    names = [p.name for p in store.product_refs(1)]
    assert "Lemon Pickle" in names


# --- edits, mistakes and stops -----------------------------------------------


def test_unreadable_answer_repeats_the_question(chat):
    send = chat["send"]
    send("add product")
    send("recipe")
    out = send("it lasts quite long")
    assert out[0].text.startswith("Sorry, I couldn't read that.")
    assert "How long does Lemon Pickle stay good" in out[0].text


def test_change_mrp_then_price_check_again(chat):
    send = chat["send"]
    for answer in ("add product", "recipe", "6 months", "20", "300", "15 3 8"):
        send(answer)
    product_id = lemon_row()["id"]

    assert "New MRP for the 200 g jar" in send(button=f"PRICE_EDIT:{product_id}")[0].text
    out = send("130")
    assert "MRP ₹130" in out[0].text and "profit ₹90.12" in out[0].text


def test_mrp_below_cost_is_warned(chat):
    send = chat["send"]
    cheap = LEMON.model_copy(
        update={"pack_sizes": [LEMON.pack_sizes[0].model_copy(update={"mrp_paise": 3000})]}
    )
    chat["setup"] = cheap
    for answer in ("add product", "recipe", "6 months", "20", "300"):
        send(answer)
    out = send("15 3 8")
    assert "below your cost" in out[0].text


def test_missing_pack_sizes_reasks_the_agent_with_the_extra_answer(chat):
    send = chat["send"]
    chat["setup"] = LEMON.model_copy(update={"pack_sizes": []})
    send("add product")
    assert "What pack sizes" in send("lemon pickle recipe")[0].text

    chat["setup"] = LEMON
    out = send("200 g jar at 110, 25 per batch")
    assert "How long does Lemon Pickle stay good" in out[0].text
    assert chat["recipes"][-1] == "lemon pickle recipe\n200 g jar at 110, 25 per batch"


def test_cancel_stops_setup(chat):
    send = chat["send"]
    send("add product")
    send("recipe")
    assert "stopped" in send("cancel")[0].text
    assert lemon_row() is None


def test_not_a_product(chat):
    chat["setup"] = SetupResult(
        name="", veg=True, ingredients=[], pack_sizes=[], missing_fields=["not_a_product"]
    )
    chat["send"]("add product")
    assert "couldn't read a product" in chat["send"]("hello")[0].text


# --- the small number readers ------------------------------------------------


@pytest.mark.parametrize(
    ("answer", "days"),
    [
        ("6 months", 180),
        ("3 weeks", 21),
        ("90", 90),
        ("90 days", 90),
        ("1 year", 365),
        ("2 yrs", 730),
        ("forever", None),
    ],
)
def test_parse_days(answer, days):
    assert parse_days(answer) == days


def test_parse_money_and_overheads():
    assert parse_rupees("Rs 120") == 12000
    assert parse_rupees("₹ 1,200.50") == 120050
    assert parse_rupees("0") == 0
    assert parse_rupees("no idea") is None
    assert parse_overheads("jar 15, gas 3, time 8") == [1500, 300, 800]
    assert parse_overheads("15 3") is None
