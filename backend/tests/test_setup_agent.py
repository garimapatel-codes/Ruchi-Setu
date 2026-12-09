"""Setup agent tests. Lyzr is never called here: call_agent is replaced with a fake."""

import json

from app.agents import setup
from app.agents.lyzr_client import LyzrError

LEMON = {
    "name": "Lemon Pickle",
    "veg": True,
    "ingredients": [
        {
            "name": "lemons",
            "qty_per_batch": 4,
            "unit": "kg",
            "cost_per_unit_paise": 8000,
            "nutrition_key": "lemon",
        },
        {
            "name": "salt",
            "qty_per_batch": 600,
            "unit": "g",
            "cost_per_unit_paise": None,
            "nutrition_key": "salt",
        },
    ],
    "allergens": [],
    "pack_sizes": [
        {"label": "200 g jar", "net_qty_g": 200, "mrp_paise": 11000, "units_per_batch": 25}
    ],
    "shelf_life_days": None,
    "storage_instructions": "Keep in a cool dry place.",
    "batch_yield_g": 5000,
    "missing_fields": ["shelf_life_days"],
}


def fake_lyzr(monkeypatch, reply: str = "", error: bool = False) -> list[str]:
    sent: list[str] = []

    def _fake(agent_id, message, session_id=None):
        sent.append(message)
        if error:
            raise LyzrError("offline")
        return reply

    monkeypatch.setattr(setup, "call_agent", _fake)
    return sent


def test_recipe_is_read_and_shelf_life_left_empty(monkeypatch):
    fake_lyzr(monkeypatch, json.dumps(LEMON))
    result = setup.run_setup("My lemon pickle: 4 kg lemons ...")
    assert result.name == "Lemon Pickle"
    assert result.pack_sizes[0].mrp_paise == 11000
    assert result.shelf_life_days is None
    assert "shelf_life_days" in result.missing_fields


def test_missing_ingredient_costs_are_flagged_in_code(monkeypatch):
    fake_lyzr(monkeypatch, json.dumps(LEMON))
    result = setup.run_setup("...")
    assert "ingredient_costs" in result.missing_fields  # salt has no price


def test_shelf_life_flagged_even_if_ai_forgets(monkeypatch):
    fake_lyzr(monkeypatch, json.dumps({**LEMON, "missing_fields": []}))
    result = setup.run_setup("...")
    assert "shelf_life_days" in result.missing_fields


def test_complete_recipe_has_no_gaps(monkeypatch):
    full = {
        **LEMON,
        "ingredients": [LEMON["ingredients"][0]],
        "shelf_life_days": 180,
        "missing_fields": [],
    }
    fake_lyzr(monkeypatch, json.dumps(full))
    assert setup.run_setup("...").missing_fields == []


def test_message_lists_nutrition_keys(monkeypatch):
    sent = fake_lyzr(monkeypatch, json.dumps(LEMON))
    setup.run_setup("my recipe")
    assert sent[0].startswith("NUTRITION_KEYS: [")
    assert '"raw_mango"' in sent[0] and "_note" not in sent[0]
    assert sent[0].endswith("MESSAGE: my recipe")


def test_not_a_product(monkeypatch):
    reply = {**LEMON, "name": "", "missing_fields": ["not_a_product"]}
    fake_lyzr(monkeypatch, json.dumps(reply))
    assert setup.run_setup("hello").missing_fields == ["not_a_product"]


def test_garbage_and_outage_do_not_crash(monkeypatch):
    fake_lyzr(monkeypatch, "sorry")
    assert setup.run_setup("...").missing_fields == ["unreadable"]
    fake_lyzr(monkeypatch, error=True)
    assert setup.run_setup("...").missing_fields == ["ai_unavailable"]
