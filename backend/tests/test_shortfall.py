import json
from datetime import date, timedelta

import pytest

from app.db import get_conn, init_db
from app.models import ItemReserve, ReserveResult
from app.tools.shortfall import plan


def setup_database(monkeypatch, tmp_path):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.db.conn.DB_PATH", str(db_path))
    init_db()

    ingredients = [
        {
            "name": "raw mango",
            "qty_per_batch": 5,
            "unit": "kg",
        },
        {
            "name": "salt",
            "qty_per_batch": 0.5,
            "unit": "kg",
        },
    ]

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sellers (
                id, name, phone, address, email,
                password_hash, business_name
            )
            VALUES (
                1, 'Test Seller', '9999999999', 'Test Address',
                'test@example.com', 'test_hash', 'Test Business'
            )
            """
        )

        conn.execute(
            """
            INSERT INTO products (
                id, seller_id, code, name, veg,
                ingredients_json, shelf_life_days
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (1, 1, "MNG", "Mango Pickle", 1, json.dumps(ingredients), 180),
        )

        conn.execute(
            """
            INSERT INTO pack_sizes (
                id, product_id, label, net_qty_g,
                mrp_paise, units_per_batch
            )
            VALUES (1, 1, '200 g jar', 200, 12000, 10)
            """
        )

        conn.execute(
            """
            INSERT INTO buyers (id, seller_id, name, phone)
            VALUES (1, 1, 'Test Buyer', '8888888888')
            """
        )

        conn.execute(
            """
            INSERT INTO orders (
                id, seller_id, buyer_id, delivery_date, created_at
            )
            VALUES (1, 1, 1, '2026-12-20', '2026-12-01')
            """
        )

        conn.execute(
            """
            INSERT INTO order_items (
                id, order_id, product_id, pack_size_id,
                quantity, sale_price_paise
            )
            VALUES (1, 1, 1, 1, 8, 12000)
            """
        )


def test_plan_calculates_batches_and_ingredients(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    reserve = ReserveResult(
        order_id=1,
        items=[
            ItemReserve(
                order_item_id=1,
                allocations=[],
                short_qty=25,
            )
        ],
    )

    result = plan(1, reserve)

    assert result.lines[0].batches_needed == 3
    assert result.lines[0].short_qty == 25
    assert result.ingredients[0].qty == 15
    assert result.ingredients[1].qty == 1.5


def test_plan_sets_ready_by_tomorrow(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    reserve = ReserveResult(
        order_id=1,
        items=[
            ItemReserve(
                order_item_id=1,
                allocations=[],
                short_qty=5,
            )
        ],
    )

    result = plan(1, reserve)

    expected = (date.today() + timedelta(days=1)).isoformat()
    assert result.ready_by == expected


def test_plan_creates_delay_message(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    reserve = ReserveResult(
        order_id=1,
        items=[
            ItemReserve(
                order_item_id=1,
                allocations=[],
                short_qty=5,
            )
        ],
    )

    result = plan(1, reserve)

    assert "extra time" in result.delay_message_draft
    assert "ready by" in result.delay_message_draft


def test_plan_rejects_wrong_order(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    reserve = ReserveResult(order_id=2, items=[])

    with pytest.raises(ValueError, match="Reservation does not match"):
        plan(1, reserve)


def test_plan_rejects_no_shortfall(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    reserve = ReserveResult(
        order_id=1,
        items=[
            ItemReserve(
                order_item_id=1,
                allocations=[],
                short_qty=0,
            )
        ],
    )

    with pytest.raises(ValueError, match="No stock shortfall"):
        plan(1, reserve)
