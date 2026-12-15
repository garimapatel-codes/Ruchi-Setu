"""Database reads and writes the orchestrator needs. Private to orchestrator/.

Stock, batches and labels are NOT written here: those go through tools/ and labels/.
"""

import json
from datetime import datetime

from app.db import get_conn
from app.models import (
    CertificateRead,
    FssaiType,
    NutritionPer100g,
    OrderStatus,
    Product,
    ProductRef,
    SetupResult,
)

# --- conversation state ------------------------------------------------------


def get_state(phone: str) -> tuple[str, dict]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT state, context FROM conversation_state WHERE phone = ?", (phone,)
        ).fetchone()
    if row is None:
        return "idle", {}
    return row["state"], json.loads(row["context"] or "{}")


def set_state(phone: str, state: str, context: dict | None = None) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO conversation_state (phone, state, context, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(phone) DO UPDATE SET
                state = excluded.state, context = excluded.context,
                updated_at = excluded.updated_at
            """,
            (phone, state, json.dumps(context or {}), datetime.now().isoformat(timespec="seconds")),
        )


# --- sellers and products ----------------------------------------------------


def seller_by_phone(phone: str):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM sellers WHERE phone = ?", (phone,)).fetchone()


def product_refs(seller_id: int) -> list[ProductRef]:
    with get_conn() as conn:
        products = conn.execute(
            "SELECT id, name FROM products WHERE seller_id = ? ORDER BY id", (seller_id,)
        ).fetchall()
        refs = []
        for p in products:
            labels = conn.execute(
                "SELECT label FROM pack_sizes WHERE product_id = ? ORDER BY id", (p["id"],)
            ).fetchall()
            refs.append(
                ProductRef(product_id=p["id"], name=p["name"], pack_sizes=[r[0] for r in labels])
            )
    return refs


def product(product_id: int):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()


def pack_size(product_id: int, label: str):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM pack_sizes WHERE product_id = ? AND label = ?", (product_id, label)
        ).fetchone()


def save_certificate(seller_id: int, read: CertificateRead) -> None:
    """Save what was read from the certificate photo (only fields that were read)."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE sellers SET fssai_number = ? WHERE id = ?", (read.fssai_number, seller_id)
        )
        if read.fssai_type != FssaiType.unknown:
            conn.execute(
                "UPDATE sellers SET fssai_type = ? WHERE id = ?",
                (read.fssai_type.value, seller_id),
            )
        if read.valid_until:
            conn.execute(
                "UPDATE sellers SET fssai_valid_until = ? WHERE id = ?",
                (read.valid_until, seller_id),
            )


def set_fssai_verified(seller_id: int, ok: bool) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE sellers SET fssai_verified = ? WHERE id = ?", (int(ok), seller_id))


# --- buyers and orders -------------------------------------------------------


def upsert_buyer(seller_id: int, name: str, phone: str) -> int:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM buyers WHERE seller_id = ? AND phone = ?", (seller_id, phone)
        ).fetchone()
        if row:
            conn.execute("UPDATE buyers SET name = ? WHERE id = ?", (name, row["id"]))
            return row["id"]
        return conn.execute(
            "INSERT INTO buyers (seller_id, name, phone) VALUES (?, ?, ?)",
            (seller_id, name, phone),
        ).lastrowid


def create_order(
    seller_id: int,
    buyer_id: int | None,
    delivery_date: str,
    lines: list[tuple[int, int, int, int]],
    status: OrderStatus,
    channel: str = "whatsapp",
) -> int:
    """lines = [(product_id, pack_size_id, quantity, sale_price_paise), ...]"""
    with get_conn() as conn:
        order_id = conn.execute(
            """
            INSERT INTO orders (seller_id, buyer_id, channel, delivery_date, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                seller_id,
                buyer_id,
                channel,
                delivery_date,
                status.value,
                datetime.now().isoformat(timespec="seconds"),
            ),
        ).lastrowid
        conn.executemany(
            """
            INSERT INTO order_items (order_id, product_id, pack_size_id, quantity, sale_price_paise)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(order_id, *line) for line in lines],
        )
    return order_id


def order(order_id: int, seller_id: int):
    """The order, only if it belongs to this seller."""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM orders WHERE id = ? AND seller_id = ?", (order_id, seller_id)
        ).fetchone()


def order_lines(order_id: int) -> list:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT oi.*, p.name AS product_name, p.story, ps.label AS pack_label
            FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            JOIN pack_sizes ps ON ps.id = oi.pack_size_id
            WHERE oi.order_id = ? ORDER BY oi.id
            """,
            (order_id,),
        ).fetchall()


def buyer(buyer_id: int):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM buyers WHERE id = ?", (buyer_id,)).fetchone()


def set_order_buyer(order_id: int, buyer_id: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE orders SET buyer_id = ? WHERE id = ?", (buyer_id, order_id))


def set_order_status(order_id: int, status: OrderStatus) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status.value, order_id))


def short_orders(seller_id: int) -> list:
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM orders WHERE seller_id = ? AND status = ? ORDER BY delivery_date, id",
            (seller_id, OrderStatus.short.value),
        ).fetchall()


def order_labels(order_id: int) -> list:
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT l.* FROM labels l
            JOIN order_items oi ON oi.id = l.order_item_id
            WHERE oi.order_id = ? ORDER BY l.id
            """,
            (order_id,),
        ).fetchall()


def approve_labels(order_id: int) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE labels SET approved_at = ?
            WHERE order_item_id IN (SELECT id FROM order_items WHERE order_id = ?)
            """,
            (datetime.now().isoformat(timespec="seconds"), order_id),
        )


# --- products (setup by chat) ------------------------------------------------


def _product_code(conn, seller_id: int, name: str) -> str:
    """3-letter code for batch numbers: 'Lemon Pickle' -> 'LMN'. Made unique per seller."""
    letters = [c for c in name.upper() if c.isalpha()]
    consonants = [c for c in letters if c not in "AEIOU"]
    base = "".join((consonants if len(consonants) >= 3 else letters)[:3]).ljust(3, "X")
    code, n = base, 1
    while conn.execute(
        "SELECT 1 FROM products WHERE seller_id = ? AND code = ?", (seller_id, code)
    ).fetchone():
        n += 1
        code = f"{base[:2]}{n}"
    return code


def _with_ifct_key(ingredient) -> dict:
    """Ingredient as stored, with its IFCT reference key matched (or None)."""
    from app.tools.nutrition import resolve_key

    data = ingredient.model_dump()
    data["nutrition_key"] = resolve_key(data["name"], data.get("nutrition_key"))
    return data


def save_product(seller_id: int, draft: SetupResult, overheads: list[int]) -> int:
    """Save a finished setup draft: product, its pack sizes and cost settings.

    overheads = [packaging_paise, fuel_paise, labour_paise] per pack (same for every pack size).
    """
    yield_g = draft.batch_yield_g
    if not yield_g and draft.pack_sizes and draft.pack_sizes[0].units_per_batch:
        yield_g = draft.pack_sizes[0].net_qty_g * draft.pack_sizes[0].units_per_batch
    with get_conn() as conn:
        product_id = conn.execute(
            """
            INSERT INTO products (seller_id, code, name, veg, ingredients_json, allergens_json,
                                  storage_instructions, shelf_life_days, batch_yield_g)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                seller_id,
                _product_code(conn, seller_id, draft.name),
                draft.name,
                int(draft.veg),
                json.dumps([_with_ifct_key(i) for i in draft.ingredients]),
                json.dumps(draft.allergens),
                draft.storage_instructions,
                draft.shelf_life_days,
                yield_g,
            ),
        ).lastrowid
        for pack in draft.pack_sizes:
            pack_id = conn.execute(
                """
                INSERT INTO pack_sizes (product_id, label, net_qty_g, mrp_paise, units_per_batch)
                VALUES (?, ?, ?, ?, ?)
                """,
                (product_id, pack.label, pack.net_qty_g, pack.mrp_paise, pack.units_per_batch),
            ).lastrowid
            conn.execute(
                """
                INSERT INTO cost_settings (pack_size_id, packaging_paise, fuel_paise, labour_paise)
                VALUES (?, ?, ?, ?)
                """,
                (pack_id, *overheads),
            )
    return product_id


def product_model(product_id: int) -> Product:
    with get_conn() as conn:
        p = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        packs = conn.execute(
            "SELECT * FROM pack_sizes WHERE product_id = ? ORDER BY id", (product_id,)
        ).fetchall()
    return Product(
        id=p["id"],
        seller_id=p["seller_id"],
        code=p["code"],
        name=p["name"],
        veg=bool(p["veg"]),
        ingredients=json.loads(p["ingredients_json"]),
        allergens=json.loads(p["allergens_json"] or "[]"),
        allergens_confirmed=bool(p["allergens_confirmed"]),
        storage_instructions=p["storage_instructions"],
        shelf_life_days=p["shelf_life_days"],
        batch_yield_g=p["batch_yield_g"],
        prices_confirmed=bool(p["prices_confirmed"]),
        story=p["story"],
        nutrition=json.loads(p["nutrition_json"]) if p["nutrition_json"] else None,
        pack_sizes=[dict(r) for r in packs],
    )


def set_product_extras(
    product_id: int, story: str | None, nutrition: NutritionPer100g | None
) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE products SET story = ?, nutrition_json = ? WHERE id = ?",
            (story, nutrition.model_dump_json() if nutrition else None, product_id),
        )


def confirm_product(product_id: int) -> None:
    """Seller tapped Price OK: prices and the suggested allergens are now confirmed."""
    with get_conn() as conn:
        conn.execute(
            "UPDATE products SET prices_confirmed = 1, allergens_confirmed = 1 WHERE id = ?",
            (product_id,),
        )


def set_mrp(pack_size_id: int, mrp_paise: int) -> None:
    with get_conn() as conn:
        conn.execute("UPDATE pack_sizes SET mrp_paise = ? WHERE id = ?", (mrp_paise, pack_size_id))


def packs_for(product_id: int):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM pack_sizes WHERE product_id = ? ORDER BY id", (product_id,)
        ).fetchall()


def pack_size_by_id(pack_size_id: int):
    with get_conn() as conn:
        return conn.execute("SELECT * FROM pack_sizes WHERE id = ?", (pack_size_id,)).fetchone()


def find_buyer_by_name(seller_id: int, name: str):
    """A buyer this seller has sold to before, by name (ignoring case and spaces)."""
    wanted = " ".join((name or "").lower().split())
    if not wanted:
        return None
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM buyers WHERE seller_id = ? ORDER BY id DESC", (seller_id,)
        ).fetchall()
    same = [r for r in rows if " ".join(r["name"].lower().split()) == wanted]
    return same[0] if len(same) == 1 else None


def find_buyer_by_phone(seller_id: int, phone: str):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM buyers WHERE seller_id = ? AND phone = ?", (seller_id, phone)
        ).fetchone()
