"""Intake agent tests. No AI is called here: ask() is replaced with a fake."""

import json

import pytest

from app.agents import intake
from app.agents.llm import AIUnavailable
from app.agents.lyzr_client import LyzrError, call_agent
from app.models import IntakeIntent, ProductRef

PRODUCTS = [
    ProductRef(product_id=1, name="Mango Pickle", pack_sizes=["200 g jar", "500 g jar"]),
    ProductRef(product_id=2, name="Rice Chakli", pack_sizes=["250 g pack"]),
]
TODAY = "2026-12-09"

ORDER_REPLY = {
    "intent": "new_order",
    "items": [
        {
            "product_id": 1,
            "product_name_raw": "mango pickle",
            "pack_size_label": "200 g jar",
            "quantity": 24,
            "sale_price_paise": None,
        },
        {
            "product_id": 2,
            "product_name_raw": "chakli",
            "pack_size_label": "250 g pack",
            "quantity": 10,
            "sale_price_paise": None,
        },
    ],
    "stock": None,
    "buyer_name": "Ramesh Stores",
    "buyer_phone": "9900000002",
    "delivery_date": "2026-12-11",
    "notes": None,
    "missing_fields": [],
    "confidence": 0.9,
}


def fake_lyzr(monkeypatch, reply: str | None = None, error: bool = False) -> list[str]:
    """Replace the Lyzr call. Returns a list that collects the messages sent."""
    sent: list[str] = []

    def _fake(agent: str, message: str, json_mode: bool = True) -> str:
        sent.append(message)
        if error:
            raise AIUnavailable("offline")
        return reply or ""

    monkeypatch.setattr(intake, "ask", _fake)
    return sent


def test_order_with_two_items_is_read(monkeypatch):
    fake_lyzr(monkeypatch, json.dumps(ORDER_REPLY))
    result = intake.run_intake("Ramesh Stores 9900000002 wants ...", PRODUCTS, TODAY)
    assert result.intent == IntakeIntent.new_order
    assert [i.quantity for i in result.items] == [24, 10]
    assert result.delivery_date == "2026-12-11"


def test_ten_digit_phone_gets_91(monkeypatch):
    fake_lyzr(monkeypatch, json.dumps(ORDER_REPLY))
    result = intake.run_intake("...", PRODUCTS, TODAY)
    assert result.buyer_phone == "919900000002"


def test_bad_phone_is_dropped_and_asked_for(monkeypatch):
    fake_lyzr(monkeypatch, json.dumps({**ORDER_REPLY, "buyer_phone": "12345"}))
    result = intake.run_intake("...", PRODUCTS, TODAY)
    assert result.buyer_phone is None
    assert "buyer_phone" in result.missing_fields


def test_reply_inside_code_fences_still_parses(monkeypatch):
    fake_lyzr(monkeypatch, "```json\n" + json.dumps(ORDER_REPLY) + "\n```")
    result = intake.run_intake("...", PRODUCTS, TODAY)
    assert result.intent == IntakeIntent.new_order


def test_stock_in_is_read(monkeypatch):
    reply = {
        "intent": "add_stock",
        "items": [],
        "stock": {
            "product_id": 1,
            "product_name_raw": "mango",
            "pack_size_label": "200 g jar",
            "quantity": 30,
            "made_on": TODAY,
        },
        "missing_fields": [],
        "confidence": 0.95,
    }
    fake_lyzr(monkeypatch, json.dumps(reply))
    result = intake.run_intake("made 30 mango 200g today", PRODUCTS, TODAY)
    assert result.intent == IntakeIntent.add_stock
    assert result.stock.quantity == 30


def test_garbage_reply_becomes_unreadable(monkeypatch):
    fake_lyzr(monkeypatch, "Sorry, I can't help with that.")
    result = intake.run_intake("...", PRODUCTS, TODAY)
    assert result.intent == IntakeIntent.not_an_order
    assert result.missing_fields == ["unreadable"]


def test_lyzr_down_is_reported_not_crashed(monkeypatch):
    fake_lyzr(monkeypatch, error=True)
    result = intake.run_intake("...", PRODUCTS, TODAY)
    assert result.missing_fields == ["ai_unavailable"]


def test_message_sent_to_lyzr_has_today_products_and_text(monkeypatch):
    sent = fake_lyzr(monkeypatch, json.dumps(ORDER_REPLY))
    intake.run_intake("hello there", PRODUCTS, TODAY)
    assert sent[0].startswith("TODAY: 2026-12-09 (Wednesday)\nNEXT_7_DAYS: Thursday 2026-12-10, ")
    assert "Friday 2026-12-11" in sent[0]
    assert '"Mango Pickle"' in sent[0]
    assert sent[0].endswith("MESSAGE: hello there")


def test_call_agent_needs_api_key(monkeypatch):
    monkeypatch.delenv("LYZR_API_KEY", raising=False)
    with pytest.raises(LyzrError):
        call_agent("some-agent", "hi")
