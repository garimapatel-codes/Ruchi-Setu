"""Story writer tests. Lyzr is never called here: call_agent is replaced with a fake."""

from app.agents import story
from app.agents.lyzr_client import LyzrError
from app.models import Ingredient, Product

MANGO = Product(
    id=1,
    seller_id=1,
    code="MNG",
    name="Mango Pickle",
    veg=True,
    ingredients=[
        Ingredient(name="raw mango", qty_per_batch=5, unit="kg"),
        Ingredient(name="mustard oil", qty_per_batch=1.5, unit="l"),
        Ingredient(name="salt", qty_per_batch=0.5, unit="kg"),
    ],
    allergens=["mustard"],
    allergens_confirmed=True,
    storage_instructions="Store in a cool, dry place. Use a dry spoon.",
    shelf_life_days=180,
)

GOOD_NOTE = (
    "Lakshmi Home Foods makes this Mango Pickle in small batches in Hubballi, "
    "with raw mango, mustard oil and salt. Keep it cool and use a dry spoon."
)


def fake_lyzr(monkeypatch, reply: str = "", error: bool = False) -> list[str]:
    sent: list[str] = []

    def _fake(agent_id, message, session_id=None):
        sent.append(message)
        if error:
            raise LyzrError("offline")
        return reply

    monkeypatch.setattr(story, "call_agent", _fake)
    return sent


def test_ai_note_is_used(monkeypatch):
    fake_lyzr(monkeypatch, f'"{GOOD_NOTE}"')
    result = story.run_story(MANGO, "Lakshmi Home Foods", "Hubballi")
    assert result.product_id == 1
    assert result.note == GOOD_NOTE  # quotes stripped


def test_only_known_facts_are_sent(monkeypatch):
    sent = fake_lyzr(monkeypatch, GOOD_NOTE)
    story.run_story(MANGO, "Lakshmi Home Foods", "Hubballi")
    assert "PRODUCT: Mango Pickle" in sent[0]
    assert "INGREDIENTS (heaviest first): raw mango, mustard oil, salt" in sent[0]
    assert "CONTAINS: mustard" in sent[0]


def test_unconfirmed_allergens_are_not_sent(monkeypatch):
    sent = fake_lyzr(monkeypatch, GOOD_NOTE)
    story.run_story(MANGO.model_copy(update={"allergens_confirmed": False}))
    assert "CONTAINS" not in sent[0]


def test_health_claim_falls_back_to_template(monkeypatch):
    fake_lyzr(monkeypatch, "Our pickle boosts immunity and helps digestion!")
    note = story.run_story(MANGO, "Lakshmi Home Foods", "Hubballi").note
    assert "immunity" not in note
    assert note.startswith("Mango Pickle by Lakshmi Home Foods, made in small batches in Hubballi.")


def test_lyzr_down_falls_back_to_template(monkeypatch):
    fake_lyzr(monkeypatch, error=True)
    note = story.run_story(MANGO).note
    assert "Ingredients: raw mango, mustard oil, salt." in note


def test_long_note_is_cut_to_400_chars(monkeypatch):
    fake_lyzr(monkeypatch, "Made fresh at home in small batches. " * 30)
    note = story.run_story(MANGO).note
    assert len(note) <= 400
    assert note.endswith(".")
