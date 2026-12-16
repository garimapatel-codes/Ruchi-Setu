"""Load demo data so everyone can work without the other parts.
Run: python -m app.db.seed
"""

import json
import os

from app.db import get_conn, init_db
from app.security import hash_password
from app.tools.stock import reserve

# Demo login: lakshmi@example.com / demo1234
DEMO_PASSWORD = "demo1234"


# Lakshmi's WhatsApp number. Set DEMO_SELLER_PHONE (91 + 10 digits, no +) to
# your own number so the WhatsApp bot knows you as Lakshmi, even after a reseed.
def demo_seller_phone() -> str:
    return os.getenv("DEMO_SELLER_PHONE", "").strip().lstrip("+") or "919900000001"


ING_MANGO = [
    {
        "name": "raw mango",
        "qty_per_batch": 5,
        "unit": "kg",
        "cost_per_unit_paise": 6000,
        "nutrition_key": "raw_mango",
    },
    {
        "name": "mustard oil",
        "qty_per_batch": 1.5,
        "unit": "l",
        "cost_per_unit_paise": 18000,
        "nutrition_key": "mustard_oil",
    },
    {
        "name": "salt",
        "qty_per_batch": 0.5,
        "unit": "kg",
        "cost_per_unit_paise": 2500,
        "nutrition_key": "salt",
    },
    {
        "name": "red chilli powder",
        "qty_per_batch": 0.25,
        "unit": "kg",
        "cost_per_unit_paise": 40000,
        "nutrition_key": "red_chilli_powder",
    },
    {
        "name": "mustard seeds",
        "qty_per_batch": 0.25,
        "unit": "kg",
        "cost_per_unit_paise": 12000,
        "nutrition_key": "mustard_seeds",
    },
]

ING_CHAKLI = [
    {
        "name": "rice flour",
        "qty_per_batch": 2,
        "unit": "kg",
        "cost_per_unit_paise": 6000,
        "nutrition_key": "rice_flour",
    },
    {
        "name": "urad dal flour",
        "qty_per_batch": 0.5,
        "unit": "kg",
        "cost_per_unit_paise": 14000,
        "nutrition_key": "urad_dal_flour",
    },
    {
        "name": "groundnut oil",
        "qty_per_batch": 0.7,
        "unit": "l",
        "cost_per_unit_paise": 20000,
        "nutrition_key": "groundnut_oil",
    },
    {
        "name": "sesame seeds",
        "qty_per_batch": 0.1,
        "unit": "kg",
        "cost_per_unit_paise": 30000,
        "nutrition_key": "sesame_seeds",
    },
    {
        "name": "salt",
        "qty_per_batch": 0.04,
        "unit": "kg",
        "cost_per_unit_paise": 2000,
        "nutrition_key": "salt",
    },
]

ING_PEANUT_MIX = [
    {
        "name": "peanuts",
        # 2.3 kg so the ingredients add up to the 2.5 kg batch (25 x 100 g).
        "qty_per_batch": 2.3,
        "unit": "kg",
        "cost_per_unit_paise": 12000,
        "nutrition_key": "peanuts",
    },
    {
        "name": "red chilli powder",
        "qty_per_batch": 0.1,
        "unit": "kg",
        "cost_per_unit_paise": 40000,
        "nutrition_key": "red_chilli_powder",
    },
    {
        "name": "salt",
        "qty_per_batch": 0.05,
        "unit": "kg",
        "cost_per_unit_paise": 2500,
        "nutrition_key": "salt",
    },
    {
        "name": "turmeric",
        "qty_per_batch": 0.05,
        "unit": "kg",
        "cost_per_unit_paise": 20000,
        "nutrition_key": "turmeric",
    },
]


def seed() -> None:
    """Wipe and insert demo sellers, products, batches, buyers and orders."""
    init_db()

    with get_conn() as c:
        # Demo-only reset. Never run this against real seller data.
        for t in [
            "stock_adjustments",
            "password_resets",
            "messages",
            "conversation_state",
            "labels",
            "order_allocations",
            "order_items",
            "orders",
            "buyers",
            "batches",
            "cost_settings",
            "stock_alert_levels",
            "pack_sizes",
            "products",
            "sellers",
        ]:
            c.execute(f"DELETE FROM {t}")

        # Seller 1: valid FSSAI registration.
        c.execute(
            """
            INSERT INTO sellers (
                id, name, phone, address, email, password_hash,
                business_name, annual_turnover_paise, fssai_number,
                fssai_type, fssai_valid_until, fssai_verified,
                certificate_path, customer_care
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                1,
                "Lakshmi Home Foods",
                demo_seller_phone(),
                "12 Gandhi Road, Vidya Nagar, Hubballi, Karnataka - 580021",
                "lakshmi@example.com",
                hash_password(DEMO_PASSWORD),
                "Lakshmi Home Foods",
                80000000,
                "21225017000421",
                "basic_registration",
                "2027-03-31",
                1,
                None,
                "919900000001",
            ),
        )

        # Seller 2: expired FSSAI registration for the demo check.
        c.execute(
            """
            INSERT INTO sellers (
                id, name, phone, address, email, password_hash,
                business_name, annual_turnover_paise, fssai_number,
                fssai_type, fssai_valid_until, fssai_verified,
                certificate_path, customer_care
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                2,
                "Annapurna Home Kitchen",
                "919900000004",
                "5 Market Road, Hubballi, Karnataka - 580020",
                "annapurna@example.com",
                hash_password(DEMO_PASSWORD),
                "Annapurna Home Kitchen",
                50000000,
                "11226017000429",
                "basic_registration",
                "2026-03-31",
                1,
                None,
                "919900000004",
            ),
        )

        # Product 1: Mango Pickle.
        c.execute(
            """
            INSERT INTO products VALUES (
                1, 1, 'MNG', 'Mango Pickle', 1, ?, ?, 1,
                'Store in a cool, dry place. Use a dry spoon.',
                180, 7000, NULL, 1, 1, NULL
            )
            """,
            (json.dumps(ING_MANGO), json.dumps(["mustard"])),
        )

        # Product 2: Rice Chakli.
        c.execute(
            """
            INSERT INTO products VALUES (
                2, 1, 'CHK', 'Rice Chakli', 1, ?, ?, 1,
                'Keep in an airtight container.',
                45, 3000, NULL, 1, 1, NULL
            )
            """,
            (json.dumps(ING_CHAKLI), json.dumps(["sesame"])),
        )

        # Product 3: Spiced Peanut Mix.
        c.execute(
            """
            INSERT INTO products VALUES (
                3, 1, 'PNM', 'Spiced Peanut Mix', 1, ?, ?, 1,
                'Store in an airtight container in a cool, dry place.',
                90, 2500, NULL, 1, 1, NULL
            )
            """,
            (json.dumps(ING_PEANUT_MIX), json.dumps(["peanuts"])),
        )

        # Pack sizes.
        c.executemany(
            "INSERT INTO pack_sizes VALUES (?,?,?,?,?,?)",
            [
                (1, 1, "200 g jar", 200, 12000, 30),
                (2, 1, "500 g jar", 500, 26000, 12),
                (3, 2, "250 g pack", 250, 9000, 12),
                (4, 3, "100 g pouch", 100, 5000, 25),
            ],
        )

        # Cost settings: product/pack IDs 1–4.
        c.executemany(
            "INSERT INTO cost_settings VALUES (?,?,?,?,20)",
            [
                (1, 1500, 300, 800),
                (2, 2200, 600, 1500),
                (3, 600, 400, 1000),
                (4, 500, 200, 300),
            ],
        )

        # Existing four batches retained.
        c.executemany(
            "INSERT INTO batches VALUES (?,?,?,?,?,?,?,?)",
            [
                (1, "RS-MNG-261001-01", 1, 1, "2026-10-01", "2027-03-30", 30, 8),
                (2, "RS-MNG-261110-01", 1, 1, "2026-11-10", "2027-05-09", 30, 30),
                (3, "RS-MNG-261110-02", 1, 2, "2026-11-10", "2027-05-09", 12, 12),
                (4, "RS-CHK-261120-01", 2, 3, "2026-11-20", "2027-01-04", 10, 6),
            ],
        )

        # Buyers.
        c.executemany(
            "INSERT INTO buyers VALUES (?,?,?,?)",
            [
                (1, 1, "Ramesh Stores", "919900000002"),
                (2, 1, "Kirana Mart", "919900000003"),
            ],
        )

        # Orders.
        c.executemany(
            "INSERT INTO orders VALUES (?,?,?,?,?,?,?)",
            [
                (1, 1, 1, "whatsapp", "2026-11-27", "awaiting_confirm", "2026-11-26T10:00:00"),
                (2, 1, 2, "web", "2026-11-29", "awaiting_confirm", "2026-11-26T11:30:00"),
            ],
        )

        # Order items.
        c.executemany(
            "INSERT INTO order_items VALUES (?,?,?,?,?,?)",
            [
                (1, 1, 1, 1, 24, 12000),
                (2, 1, 2, 3, 10, 8500),
                (3, 2, 2, 3, 15, 9000),
            ],
        )

    # Reserve stock through the existing FIFO tool.
    # Order 1: 24 Mango Pickle and up to 6 Rice Chakli.
    # Order 2: Rice Chakli has no remaining stock.
    reserve(1)
    reserve(2)

    # Work out nutrition (IFCT values x recipe) so labels show a filled table.
    from app.tools import nutrition

    with get_conn() as c:
        for (product_id,) in c.execute("SELECT id FROM products").fetchall():
            values = nutrition.estimate(product_id)
            c.execute(
                "UPDATE products SET nutrition_json = ? WHERE id = ?",
                (values.model_dump_json(), product_id),
            )

    print("Seeded demo data and created FIFO order allocations.")


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()  # so DEMO_SELLER_PHONE in backend/.env is used
    seed()
