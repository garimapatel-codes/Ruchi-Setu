"""Story writer: a short, warm note about one product for buyers.

One Lyzr call per product; the orchestrator saves the note and reuses it.
If the AI is down, or writes a health claim, we fall back to a plain template,
so a buyer always gets an honest note.
"""

import os
import re

from app.agents.lyzr_client import LyzrError, call_agent
from app.models import Product, StoryResult

MAX_CHARS = 400

# Words that would turn the note into a health claim (not allowed on food without approval).
HEALTH_CLAIMS = re.compile(
    r"\b(cure[sd]?|heal(s|ing)?|immunity|immune|digest(ion|ive)?|healthy|health|medicin\w*|"
    r"remed(y|ies)|boost\w*|detox\w*|weight[- ]loss|diabet\w*|cholesterol|nutritious|"
    r"superfood|good for (you|your))\b",
    re.IGNORECASE,
)


def build_message(product: Product, maker: str | None, place: str | None) -> str:
    """Only facts we hold about the product: the AI may not add anything else."""
    lines = [
        f"PRODUCT: {product.name}",
        f"MAKER: {maker or 'unknown'}",
        f"PLACE: {place or 'unknown'}",
        f"VEG: {'yes' if product.veg else 'no'}",
        "INGREDIENTS (heaviest first): " + ", ".join(i.name for i in product.ingredients),
        f"STORAGE: {product.storage_instructions or 'unknown'}",
    ]
    if product.allergens_confirmed and product.allergens:
        lines.append("CONTAINS: " + ", ".join(product.allergens))
    return "\n".join(lines)


def template_note(product: Product, maker: str | None, place: str | None) -> str:
    """Plain note with no AI, used when the AI fails or breaks the rules."""
    by = f" by {maker}" if maker else ""
    where = f" in {place}" if place else ""
    note = f"{product.name}{by}, made in small batches{where}. "
    note += "Ingredients: " + ", ".join(i.name for i in product.ingredients) + "."
    if product.storage_instructions:
        note += " " + product.storage_instructions
    return _fit(note)


def _fit(text: str) -> str:
    """Trim to MAX_CHARS, ending at a full sentence where possible."""
    text = " ".join(text.split()).strip().strip('"').strip()
    if len(text) <= MAX_CHARS:
        return text
    cut = text[:MAX_CHARS]
    end = cut.rfind(". ")
    return cut[: end + 1] if end > 100 else cut[: MAX_CHARS - 1].rstrip() + "…"


def run_story(product: Product, maker: str | None = None, place: str | None = None) -> StoryResult:
    """Write a short ingredient note for buyers (max 400 chars)."""
    agent_id = os.getenv("LYZR_STORY_AGENT_ID", "")
    try:
        note = _fit(call_agent(agent_id, build_message(product, maker, place)))
    except LyzrError:
        note = ""

    if not note or HEALTH_CLAIMS.search(note):
        note = template_note(product, maker, place)
    return StoryResult(product_id=product.id, note=note)
