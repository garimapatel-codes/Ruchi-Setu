"""Orders and batches built over a few messages: the bot asks only for what's missing.

Each test is a short chat. `say(text)` sends a message, `tap(id)` taps a button;
both return the bot's replies. The AI's reading of each typed message is scripted.
"""

import pytest

from app.agents.matching import repair
from app.db import conn as db_conn
from app.db.seed import demo_seller_phone, seed
from app.models import (
    InboundKind,
    InboundMessage,
    IntakeIntent,
    IntakeItem,
    IntakeResult,
    OutboundKind,
    StockIn,
)
from app.orchestrator import router, store

TODAY = "2026-12-15"  # a Tuesday


class Chat:
    def __init__(self):
        self.ai: list[IntakeResult] = []  # what the AI reads, one per typed message
        self.phone = demo_seller_phone()

    def _send(self, **kw):
        msg = InboundMessage(phone=self.phone, received_at=f"{TODAY}T10:00:00", **kw)
        return router.handle_message(msg)

    def say(self, text):
        return self._send(kind=InboundKind.text, text=text)

    def tap(self, button_id):
        return self._send(kind=InboundKind.button, button_payload=button_id)

    def contact(self, name, phone):
        return self._send(kind=InboundKind.contacts, contact_name=name, contact_phone=phone)

    def state(self):
        return store.get_state(self.phone)[0]


@pytest.fixture
def chat(tmp_path, monkeypatch):
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "test.db"))
    seed()
    c = Chat()

    def fake_intake(text, products, today):
        ai = c.ai.pop(0) if c.ai else IntakeResult(intent=IntakeIntent.not_an_order)
        return repair(ai, products)

    monkeypatch.setattr(router, "run_intake", fake_intake)
    return c


def order(items, buyer=None, phone=None, when=None):
    return IntakeResult(
        intent=IntakeIntent.new_order,
        items=[IntakeItem(**i) for i in items],
        buyer_name=buyer,
        buyer_phone=phone,
        delivery_date=when,
    )


def pack_id(label):
    return next(p["id"] for p in store.packs_for(1) if p["label"] == label)


def ids(reply):
    return [b.id for b in reply.buttons]


def titles(reply):
    return [b.title for b in reply.buttons]


# --- the message from the demo ------------------------------------------------------


def test_demo_message_asks_for_the_pack_then_the_phone_then_confirms(chat):
    chat.ai = [order([{"product_name_raw": "mangoe pickels", "quantity": 2}], "Aarav kumar",
                     when="2026-12-21")]  # fmt: skip
    [reply] = chat.say("Aarav kumar\n\n2 jars mangoe pickels by monday")
    assert reply.text.startswith("Which pack of Mango Pickle? (200 g jar or 500 g jar)")
    assert 'Send "cancel" anytime to stop.' in reply.text
    assert titles(reply) == ["200 g jar", "500 g jar"]

    [reply] = chat.tap(f"PACK:{pack_id('500 g jar')}")
    assert reply.text.startswith("What's Aarav Kumar's phone number?")

    [reply] = chat.say("98765 43210")
    assert reply.kind == OutboundKind.buttons
    assert "2 × Mango Pickle 500 g jar for Aarav Kumar, Mon 21 Dec. Total ₹520?" == reply.text
    assert titles(reply) == ["Yes", "No"]


def test_answers_can_be_typed_instead_of_tapped(chat):
    chat.ai = [order([{"product_name_raw": "mango pickle", "quantity": 2}], "Aarav")]
    chat.say("Aarav 2 mango pickle")
    [reply] = chat.say("500g")
    assert "phone number" in reply.text
    [reply] = chat.say("9876543210")
    assert reply.text.startswith("When should Aarav get it?")
    assert titles(reply) == ["Tomorrow", "Thu 17 Dec", "Fri 18 Dec"]
    [reply] = chat.say("by monday")
    assert "Mon 21 Dec" in reply.text and ids(reply)[0].startswith("YES:")


# --- building a whole order from very little ------------------------------------------


def test_just_a_product_name_is_enough_to_start(chat):
    chat.ai = [order([{"product_name_raw": "mango pickle"}])]
    [reply] = chat.say("mango pickle")
    assert reply.text.startswith("Which pack of Mango Pickle?")

    [reply] = chat.say("200 gm")
    assert reply.text.startswith("How many Mango Pickle (200 g jar)?")

    [reply] = chat.say("a dozen")
    assert reply.text.startswith("Who is this order for?")

    [reply] = chat.say("Kavya Stores 9876500077")  # name and number in one go
    assert reply.text.startswith("When should Kavya Stores get it?")

    [reply] = chat.tap("DATE:20261216")
    assert reply.text == "12 × Mango Pickle 200 g jar for Kavya Stores, Wed 16 Dec. Total ₹1,440?"


def test_unknown_product_offers_the_sellers_products_as_buttons(chat):
    chat.ai = [order([{"product_name_raw": "lemon pickle", "quantity": 3}], "Aarav", "9876543210",
                     "2026-12-18")]  # fmt: skip
    [reply] = chat.say("Aarav 9876543210 3 lemon pickle friday")
    assert reply.text.startswith('I don\'t have "lemon pickle" in your products. Which one is it?')
    assert titles(reply) == ["Mango Pickle", "Rice Chakli", "Spiced Peanut Mix"]

    [reply] = chat.tap("PRODUCT:2")  # Rice Chakli has one pack, so no pack question
    assert reply.text.startswith("3 × Rice Chakli 250 g pack for Aarav, Fri 18 Dec.")


def test_a_contact_card_answers_the_buyer_question(chat):
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 4}], when="2026-12-18")]
    [reply] = chat.say("4 chakli friday")
    assert reply.text.startswith("Who is this order for?")
    [reply] = chat.contact("Meena Aunty", "+91 99000 00099")
    assert reply.text.startswith("4 × Rice Chakli 250 g pack for Meena Aunty")


def test_a_buyer_sold_to_before_needs_no_phone(chat):
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 4}], "ramesh stores",
                     when="2026-12-18")]  # fmt: skip
    [reply] = chat.say("ramesh stores 4 chakli friday")
    assert reply.text.startswith("4 × Rice Chakli 250 g pack for Ramesh Stores, Fri 18 Dec.")


def test_the_new_buyer_is_remembered_for_next_time(chat):
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 1}], "Aarav", "9876543210",
                     "2026-12-18")]  # fmt: skip
    chat.say("Aarav 9876543210 1 chakli friday")
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 2}], "aarav", when="2026-12-19")]
    [reply] = chat.say("aarav 2 chakli saturday")
    assert reply.text.startswith("2 × Rice Chakli 250 g pack for Aarav, Sat 19 Dec.")


# --- when an answer isn't understood --------------------------------------------------


def test_a_reply_that_isnt_an_answer_gets_the_question_again(chat):
    chat.ai = [order([{"product_name_raw": "chakli"}], "Aarav", "9876543210", "2026-12-18")]
    chat.say("chakli for Aarav")
    [reply] = chat.say("hmm let me check")
    assert reply.text.startswith("Sorry, I didn't catch that.\nHow many Rice Chakli (250 g pack)?")
    assert chat.state() == "filling_order"


def test_an_answer_with_more_details_is_read_by_the_ai_and_merged(chat):
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 2}])]
    chat.say("2 chakli")
    chat.ai = [IntakeResult(intent=IntakeIntent.not_an_order, buyer_name="Aarav",
                            delivery_date="2026-12-18")]  # fmt: skip
    [reply] = chat.say("deliver to Aarav on friday")
    assert reply.text.startswith("What's Aarav's phone number?")
    [reply] = chat.say("9876543210")
    assert "for Aarav, Fri 18 Dec" in reply.text


def test_a_brand_new_order_mid_way_replaces_the_draft(chat):
    chat.ai = [order([{"product_name_raw": "chakli"}])]
    chat.say("chakli")
    chat.ai = [order([{"product_name_raw": "mango pickle", "pack_size_label": "200g",
                       "quantity": 5}], "Ramesh Stores", when="2026-12-18")]  # fmt: skip
    [reply] = chat.say("Ramesh Stores wants 5 mango pickle 200g by friday")
    assert reply.text.startswith("5 × Mango Pickle 200 g jar for Ramesh Stores")


def test_cancel_drops_the_draft(chat):
    chat.ai = [order([{"product_name_raw": "chakli"}])]
    chat.say("chakli")
    [reply] = chat.say("Cancel")
    assert reply.text.startswith("Okay, I've dropped that.")
    assert chat.state() == "idle"


def test_a_past_date_is_asked_again(chat):
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 1}], "Aarav", "9876543210",
                     "2026-12-01")]  # fmt: skip
    [reply] = chat.say("...")
    assert reply.text.startswith("When should Aarav get it?")


def test_buttons_from_an_old_draft_do_nothing(chat):
    [reply] = chat.tap(f"PACK:{pack_id('200 g jar')}")
    assert "expired" in reply.text


def test_a_pack_of_another_product_is_refused(chat):
    chat.ai = [order([{"product_name_raw": "chakli", "quantity": 1}])]
    chat.say("1 chakli")  # now asking for the buyer
    [reply] = chat.tap(f"PACK:{pack_id('200 g jar')}")
    assert "expired" in reply.text
    assert chat.state() == "filling_order"


# --- new stock ------------------------------------------------------------------------


def test_stock_without_a_pack_asks_which_pack(chat):
    stock = StockIn(product_name_raw="mango pickle", quantity=6)
    chat.ai = [IntakeResult(intent=IntakeIntent.add_stock, stock=stock)]
    [reply] = chat.say("made 6 jars mango pickle today")
    assert reply.text.startswith("Which pack of Mango Pickle?")
    [reply] = chat.tap(f"PACK:{pack_id('200 g jar')}")
    assert "6 × Mango Pickle 200 g jar" in reply.text
    assert ids(reply) == ["STOCK_OK:0"]


def test_stock_without_a_quantity_asks_how_many(chat):
    chat.ai = [IntakeResult(intent=IntakeIntent.add_stock,
                            stock=StockIn(product_name_raw="chaklis"))]  # fmt: skip
    [reply] = chat.say("made chaklis today")
    assert reply.text.startswith("How many Rice Chakli (250 g pack) did you make?")
    [reply] = chat.say("20")
    assert "20 × Rice Chakli 250 g pack" in reply.text


# --- what the buttons look like -------------------------------------------------------


def test_buttons_fit_whatsapp_limits(chat):
    chat.ai = [order([{"product_name_raw": "something else", "quantity": 1}])]
    [reply] = chat.say("1 something else")
    assert len(reply.buttons) <= 3
    assert all(len(b.title) <= 20 for b in reply.buttons)
