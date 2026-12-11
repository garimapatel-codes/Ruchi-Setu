import json
import sqlite3

import pytest

from app.tools.costing import cost_per_pack


@pytest.fixture
def costing_db(tmp_path, monkeypatch):
    db_path = tmp_path / "costing.db"

    conn = sqlite3.connect(db_path)
    conn.executescript("""
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            ingredients_json TEXT
        );

        CREATE TABLE pack_sizes (
            id INTEGER PRIMARY KEY,
            product_id INTEGER,
            units_per_batch INTEGER,
            mrp_paise INTEGER
        );

        CREATE TABLE cost_settings (
            pack_size_id INTEGER PRIMARY KEY,
            packaging_paise INTEGER,
            fuel_paise INTEGER,
            labour_paise INTEGER,
            margin_percent REAL
        );
    """)

    ingredients = [
        {
            "name": "raw mango",
            "qty_per_batch": 5,
            "unit": "kg",
            "cost_per_unit_paise": 6000,
        },
        {
            "name": "salt",
            "qty_per_batch": 0.5,
            "unit": "kg",
            "cost_per_unit_paise": 2500,
        },
    ]

    conn.execute(
        "INSERT INTO products VALUES (?, ?)",
        (1, json.dumps(ingredients)),
    )
    conn.execute(
        "INSERT INTO pack_sizes VALUES (?, ?, ?, ?)",
        (1, 1, 10, 12000),
    )
    conn.execute(
        "INSERT INTO cost_settings VALUES (?, ?, ?, ?, ?)",
        (1, 1500, 300, 800, 20),
    )

    conn.commit()
    conn.close()

    def test_connection():
        test_conn = sqlite3.connect(db_path)
        test_conn.row_factory = sqlite3.Row
        return test_conn

    monkeypatch.setattr("app.tools.costing.get_conn", test_connection)

    return db_path


def test_cost_per_pack(costing_db):
    result = cost_per_pack(1)

    assert result.ingredients_paise == 3125
    assert result.total_paise == 5725
    assert result.suggested_min_price_paise == 6900  # ₹68.70 rounded up to ₹69
    assert result.mrp_paise == 12000
    assert result.profit_at_mrp_paise == 6275


def test_missing_pack_size(costing_db):
    with pytest.raises(ValueError, match="not found"):
        cost_per_pack(999)


def test_missing_ingredient_cost(costing_db):
    conn = sqlite3.connect(costing_db)
    ingredients = [
        {
            "name": "raw mango",
            "qty_per_batch": 5,
            "unit": "kg",
            "cost_per_unit_paise": None,
        }
    ]
    conn.execute(
        "UPDATE products SET ingredients_json = ? WHERE id = 1",
        (json.dumps(ingredients),),
    )
    conn.commit()
    conn.close()

    with pytest.raises(ValueError, match="Cost missing"):
        cost_per_pack(1)


def test_zero_units_per_batch(costing_db):
    conn = sqlite3.connect(costing_db)
    conn.execute("UPDATE pack_sizes SET units_per_batch = 0 WHERE id = 1")
    conn.commit()
    conn.close()

    with pytest.raises(ValueError, match="greater than zero"):
        cost_per_pack(1)


def test_missing_mrp(costing_db):
    conn = sqlite3.connect(costing_db)
    conn.execute("UPDATE pack_sizes SET mrp_paise = NULL WHERE id = 1")
    conn.commit()
    conn.close()

    result = cost_per_pack(1)

    assert result.mrp_paise is None
    assert result.profit_at_mrp_paise is None
    assert result.total_paise == 5725
