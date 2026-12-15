import json
import sqlite3

import pytest

from app.tools import nutrition


@pytest.fixture
def nutrition_setup(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    reference_path = tmp_path / "nutrition_reference.json"

    ingredients = [
        {
            "name": "Mango",
            "nutrition_key": "raw_mango",
            "qty_per_batch": 100,
            "unit": "g",
        },
        {
            "name": "Ingredient B",
            "nutrition_key": "ingredient_b",
            "qty_per_batch": 50,
            "unit": "g",
        },
    ]

    reference = {
        "_fields": ["energy_kcal", "protein_g"],
        "raw_mango": {
            "energy_kcal": 49.0,
            "protein_g": 0.69,
        },
        "ingredient_b": {
            "energy_kcal": 20.0,
            "protein_g": 2.0,
        },
    }

    def get_test_conn():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn

    with get_test_conn() as conn:
        conn.execute(
            """
            CREATE TABLE products (
                id INTEGER PRIMARY KEY,
                ingredients_json TEXT,
                batch_yield_g REAL
            )
            """
        )
        conn.execute(
            """
            INSERT INTO products (id, ingredients_json, batch_yield_g)
            VALUES (?, ?, ?)
            """,
            (1, json.dumps(ingredients), 200),
        )

    reference_path.write_text(json.dumps(reference), encoding="utf-8")

    monkeypatch.setattr(nutrition, "get_conn", get_test_conn)
    monkeypatch.setattr(nutrition, "REFERENCE_FILE", reference_path)

    return get_test_conn, reference


def test_estimate_calculates_nutrition(nutrition_setup):
    result = nutrition.estimate(1)

    assert result.energy_kcal == pytest.approx(29.5)
    assert result.protein_g == pytest.approx(0.845)


def test_estimate_returns_none_for_missing_values(nutrition_setup):
    _, reference = nutrition_setup

    reference["ingredient_b"]["protein_g"] = None

    nutrition.REFERENCE_FILE.write_text(json.dumps(reference), encoding="utf-8")

    result = nutrition.estimate(1)

    assert result.energy_kcal == pytest.approx(29.5)
    assert result.protein_g is None


def test_estimate_returns_none_for_unsupported_units(nutrition_setup):
    get_conn, _ = nutrition_setup

    with get_conn() as conn:
        ingredients = json.loads(
            conn.execute("SELECT ingredients_json FROM products WHERE id = 1").fetchone()[
                "ingredients_json"
            ]
        )
        ingredients[0]["unit"] = "pcs"  # pieces can't be turned into grams

        conn.execute(
            "UPDATE products SET ingredients_json = ? WHERE id = 1",
            (json.dumps(ingredients),),
        )

    result = nutrition.estimate(1)

    assert result.energy_kcal is None
    assert result.protein_g is None


def test_estimate_rejects_missing_product(nutrition_setup):
    with pytest.raises(ValueError, match="Product not found"):
        nutrition.estimate(999)


def test_estimate_rejects_invalid_batch_yield(nutrition_setup):
    get_conn, _ = nutrition_setup

    with get_conn() as conn:
        conn.execute("UPDATE products SET batch_yield_g = 0 WHERE id = 1")

    with pytest.raises(ValueError, match="batch yield"):
        nutrition.estimate(1)


def test_estimate_rejects_missing_reference_key(nutrition_setup):
    get_conn, _ = nutrition_setup

    with get_conn() as conn:
        ingredients = json.loads(
            conn.execute("SELECT ingredients_json FROM products WHERE id = 1").fetchone()[
                "ingredients_json"
            ]
        )
        ingredients[0]["nutrition_key"] = "unknown_ingredient"

        conn.execute(
            "UPDATE products SET ingredients_json = ? WHERE id = 1",
            (json.dumps(ingredients),),
        )

    with pytest.raises(ValueError, match="reference key missing"):
        nutrition.estimate(1)


def test_litres_of_oil_count_as_grams():
    assert nutrition.to_grams(1, "l", "mustard_oil") == pytest.approx(910)
    assert nutrition.to_grams(250, "ml", "groundnut_oil") == pytest.approx(227.5)
    assert nutrition.to_grams(100, "ml", "lemon_juice") == pytest.approx(100)
    assert nutrition.to_grams(1, "l", "x", {"density_g_per_ml": 1.2}) == pytest.approx(1200)
    assert nutrition.to_grams(3, "pcs", "lemon") is None


def test_real_reference_file_is_filled():
    data = json.loads(nutrition.REFERENCE_FILE.read_text(encoding="utf-8"))
    for key, entry in data.items():
        if key.startswith("_"):
            continue
        assert entry.get("source"), f"{key} has no source"
        assert entry["energy_kcal"] is not None, f"{key} has no energy"


def test_everyday_ingredient_names_find_their_ifct_entry():
    assert nutrition.resolve_key("Ragi flour") == "ragi"
    assert nutrition.resolve_key("atta") == "wheat_flour"
    assert nutrition.resolve_key("Lemons") == "lemon"
    assert nutrition.resolve_key("jaggery", "jaggery") == "jaggery"
    assert nutrition.resolve_key("dragon fruit") is None  # never guessed
