"""Stock left per pack, and warnings when a pack runs low.

"Sellable" jars are those in batches that haven't passed their best-before
date: expired jars can't be sold, so they don't count.
"""

import re
from dataclasses import dataclass

from app.agents.matching import match_pack
from app.db import get_conn

DEFAULT_ALERT_BELOW = 10


@dataclass
class PackStock:
    pack_size_id: int
    product_id: int
    product: str
    pack: str
    sellable: int
    expired: int
    alert_below: int
    alerted: bool

    @property
    def low(self) -> bool:
        return self.sellable < self.alert_below


def summary(seller_id: int, today: str) -> list[PackStock]:
    """Every pack of every product of this seller, with jars left (zero included)."""
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT ps.id AS pack_size_id, p.id AS product_id, p.name AS product, ps.label AS pack,
                   COALESCE(SUM(CASE WHEN b.best_before >= ? THEN b.qty_left END), 0) AS sellable,
                   COALESCE(SUM(CASE WHEN b.best_before < ? THEN b.qty_left END), 0) AS expired,
                   COALESCE(a.alert_below, ?) AS alert_below,
                   COALESCE(a.alerted, 0) AS alerted
            FROM products p
            JOIN pack_sizes ps ON ps.product_id = p.id
            LEFT JOIN batches b ON b.pack_size_id = ps.id
            LEFT JOIN stock_alert_levels a ON a.pack_size_id = ps.id
            WHERE p.seller_id = ?
            GROUP BY ps.id
            ORDER BY p.name, ps.net_qty_g, ps.id
            """,
            (today, today, DEFAULT_ALERT_BELOW, seller_id),
        ).fetchall()
    return [
        PackStock(
            pack_size_id=r["pack_size_id"],
            product_id=r["product_id"],
            product=r["product"],
            pack=r["pack"],
            sellable=r["sellable"],
            expired=r["expired"],
            alert_below=r["alert_below"],
            alerted=bool(r["alerted"]),
        )
        for r in rows
    ]


def set_level(pack_size_id: int, alert_below: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO stock_alert_levels (pack_size_id, alert_below, alerted) VALUES (?, ?, 0)
            ON CONFLICT(pack_size_id) DO UPDATE SET alert_below = excluded.alert_below, alerted = 0
            """,
            (pack_size_id, alert_below),
        )


def _mark(pack_size_id: int, alert_below: int, alerted: bool) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO stock_alert_levels (pack_size_id, alert_below, alerted) VALUES (?, ?, ?)
            ON CONFLICT(pack_size_id) DO UPDATE SET alerted = excluded.alerted
            """,
            (pack_size_id, alert_below, int(alerted)),
        )


def new_alerts(seller_id: int, today: str) -> list[PackStock]:
    """Packs that just went below their level (each warned about once until topped up).

    Packs back at or above their level are reset, so the next drop warns again.
    """
    fresh = []
    for item in summary(seller_id, today):
        if item.low and not item.alerted:
            _mark(item.pack_size_id, item.alert_below, True)
            fresh.append(item)
        elif not item.low and item.alerted:
            _mark(item.pack_size_id, item.alert_below, False)
    return fresh


def alert_text(items: list[PackStock]) -> str:
    lines = "\n".join(
        f"• {i.product} {i.pack}: {i.sellable} left (alert below {i.alert_below})" for i in items
    )
    return f"⚠️ Low stock\n{lines}\nMake a new batch soon, then send it to me to add it."


def stock_text(items: list[PackStock], product_name: str | None = None) -> str:
    if not items:
        return 'You have no products yet. Send "add product" to add one.'
    title = f"📦 Stock of {product_name}" if product_name else "📦 Your stock (packs you can sell)"
    lines = []
    for i in items:
        mark = "  ⚠️ low" if i.low else ""
        extra = f" (+{i.expired} past best-before)" if i.expired else ""
        lines.append(f"• {i.product} {i.pack}: {i.sellable}{extra}{mark}")
    low = [i for i in items if i.low]
    foot = (
        f"\n\n{len(low)} pack{'s' if len(low) != 1 else ''} below the alert level."
        if low
        else "\n\nEverything is above its alert level."
    )
    hint = '\nChange a level: "alert me when mango pickle 200g is below 5".'
    return title + "\n" + "\n".join(lines) + foot + hint


# --- reading the seller's words ------------------------------------------------------

_STOCK_WORDS = re.compile(r"\b(stock|stocks|inventory|kitna|how many left|jars left)\b", re.I)
_LEVEL = re.compile(
    r"\b(?:below|under|less than|lower than|falls? below|goes? below|drops? below|<)\s*(\d{1,5})\b",
    re.I,
)
_ALERT_WORDS = re.compile(r"\b(alert|warn|remind|notify|tell me)\b", re.I)


def wants_level(text: str | None) -> bool:
    return bool(text and _ALERT_WORDS.search(text) and _LEVEL.search(text))


def wants_stock(text: str | None) -> bool:
    """'stock', 'show stock', 'mango stock?', 'kitna stock hai'. Not 'made 30 jars...'."""
    if not text or not _STOCK_WORDS.search(text):
        return False
    return not re.search(r"\d", text) and not re.search(r"\b(made|add|added|bana)\b", text, re.I)


def product_in(text: str, products: list) -> object | None:
    """The one product whose name words appear in the sentence (fuzzy), else None."""
    import difflib

    words = re.findall(r"[a-z]+", text.lower())
    fits = []
    for p in products:
        name_words = re.findall(r"[a-z]+", p.name.lower())
        hits = sum(1 for w in name_words if difflib.get_close_matches(w, words, n=1, cutoff=0.8))
        if hits:
            fits.append((hits / len(name_words), p))
    if not fits:
        return None
    fits.sort(key=lambda f: f[0], reverse=True)
    if len(fits) > 1 and fits[0][0] == fits[1][0]:
        return None
    return fits[0][1]


def parse_level(text: str, products: list) -> tuple[object, list[str], int] | None:
    """'alert me when mango pickle 200g is below 5' -> (product, ['200 g jar'], 5)."""
    level = _LEVEL.search(text)
    product = product_in(_LEVEL.sub(" ", text), products)
    if not level or product is None:
        return None
    grams = re.search(r"(\d+(?:\.\d+)?\s*(?:g|gm|gms|gram|grams|kg)\b|half\s*kg)", text, re.I)
    if grams:
        pack = match_pack(grams.group(), product)
        packs = [pack] if pack else []
    else:
        packs = list(product.pack_sizes)
    if not packs:
        return None
    return product, packs, int(level.group(1))
