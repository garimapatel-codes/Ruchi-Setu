"""Setup agent: turns a seller's recipe message into product data.

One Lyzr call per product. Never guesses shelf life: if she didn't say it, it stays empty
and the orchestrator asks her.
"""

import json
import os
from pathlib import Path

from pydantic import ValidationError

from app.agents.intake import _clean
from app.agents.lyzr_client import LyzrError, call_agent
from app.models import SetupResult

NUTRITION_FILE = Path(__file__).resolve().parents[3] / "data" / "nutrition_reference.json"


def nutrition_keys() -> list[str]:
    """Ingredient keys we have nutrition data for (skips '_note', '_fields')."""
    data = json.loads(NUTRITION_FILE.read_text(encoding="utf-8"))
    return [k for k in data if not k.startswith("_")]


def build_message(text: str) -> str:
    """The exact text the Lyzr setup agent expects: NUTRITION_KEYS, MESSAGE."""
    return f"NUTRITION_KEYS: {json.dumps(nutrition_keys())}\nMESSAGE: {text}"


def parse_reply(raw: str) -> SetupResult | None:
    for candidate in (raw, _clean(raw)):
        try:
            return SetupResult.model_validate_json(candidate)
        except ValidationError:
            continue
    return None


def _check_gaps(result: SetupResult) -> SetupResult:
    """Double-check in code what the seller still has to tell us."""
    missing = list(result.missing_fields)

    def need(field: str) -> None:
        if field not in missing:
            missing.append(field)

    if not result.shelf_life_days:
        need("shelf_life_days")
    if not result.pack_sizes:
        need("pack_sizes")
    if any(p.mrp_paise is None for p in result.pack_sizes):
        need("mrp")
    if any(p.units_per_batch is None for p in result.pack_sizes):
        need("units_per_batch")
    if any(i.cost_per_unit_paise is None for i in result.ingredients):
        need("ingredient_costs")
    return result.model_copy(update={"missing_fields": missing})


def _failed(reason: str) -> SetupResult:
    return SetupResult(name="", veg=True, ingredients=[], pack_sizes=[], missing_fields=[reason])


def run_setup(text: str) -> SetupResult:
    """Turn a spoken/typed recipe into product data. Never guess shelf life."""
    agent_id = os.getenv("LYZR_SETUP_AGENT_ID", "")
    try:
        raw = call_agent(agent_id, build_message(text))
    except LyzrError:
        return _failed("ai_unavailable")

    result = parse_reply(raw)
    if result is None:
        return _failed("unreadable")
    if not result.name or "not_a_product" in result.missing_fields:
        return _failed("not_a_product")
    return _check_gaps(result)
