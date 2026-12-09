"""Intake agent: turns a seller's WhatsApp message into an order or a stock-in.

One Lyzr call per message. Everything after the call is plain code.
"""

import json
import os
import re

from pydantic import ValidationError

from app.agents.lyzr_client import LyzrError, call_agent
from app.models import IntakeIntent, IntakeResult, ProductRef

_CODE_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$")


def build_message(text: str, products: list[ProductRef], today: str) -> str:
    """The exact text the Lyzr intake agent expects: TODAY, PRODUCTS, MESSAGE."""
    product_list = json.dumps([p.model_dump() for p in products], ensure_ascii=False)
    return f"TODAY: {today}\nPRODUCTS: {product_list}\nMESSAGE: {text}"


def _clean(raw: str) -> str:
    """Remove ``` fences and anything outside the outermost { ... }."""
    cleaned = _CODE_FENCE.sub("", raw.strip())
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    return cleaned


def parse_reply(raw: str) -> IntakeResult | None:
    """Read the agent's JSON. Tries as-is, then once more after cleaning."""
    for candidate in (raw, _clean(raw)):
        try:
            return IntakeResult.model_validate_json(candidate)
        except ValidationError:
            continue
    return None


def normalise_phone(phone: str | None) -> str | None:
    """Digits only; a 10-digit Indian number gets '91' in front. Anything else -> None."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        return "91" + digits
    if len(digits) == 12 and digits.startswith("91"):
        return digits
    return None


def _fix_phone(result: IntakeResult) -> IntakeResult:
    """Never trust the AI with phone formats: check it again in code."""
    if result.intent != IntakeIntent.new_order:
        return result
    phone = normalise_phone(result.buyer_phone)
    missing = list(result.missing_fields)
    if phone is None and "buyer_phone" not in missing:
        missing.append("buyer_phone")
    return result.model_copy(update={"buyer_phone": phone, "missing_fields": missing})


def _failed(reason: str) -> IntakeResult:
    return IntakeResult(intent=IntakeIntent.not_an_order, missing_fields=[reason], confidence=0.0)


def run_intake(text: str, products: list[ProductRef], today: str) -> IntakeResult:
    """Extract a structured order or stock-in from a seller's message (one AI call)."""
    agent_id = os.getenv("LYZR_INTAKE_AGENT_ID", "")
    try:
        raw = call_agent(agent_id, build_message(text, products, today))
    except LyzrError:
        return _failed("ai_unavailable")

    result = parse_reply(raw)
    if result is None:
        return _failed("unreadable")
    return _fix_phone(result)
