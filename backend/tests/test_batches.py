import pytest

from app.db import get_conn, init_db
from app.tools.batches import create_batch


def setup_database(monkeypatch, tmp_path):
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("app.db.conn.DB_PATH", str(db_path))
    init_db()

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sellers (
                id, name, phone, address, email,
                password_hash, business_name
            )
            VALUES (1, 'Test Seller', '9999999999', 'Test Address',
                    'test@example.com', 'test_hash', 'Test Business')
            """
        )

        conn.execute(
            """
            INSERT INTO products (
                id, seller_id, code, name, veg,
                ingredients_json, shelf_life_days
            )
            VALUES (1, 1, 'MNG', 'Mango Pickle', 1, '[]', 180)
            """
        )

        conn.execute("INSERT INTO pack_sizes VALUES (1, 1, '200 g jar', 200, 12000, 30)")


def test_create_batch_success(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    batch = create_batch(1, 1, 10, "2026-12-01")

    assert batch.batch_no == "RS-MNG-261201-01"
    assert batch.best_before == "2027-05-30"
    assert batch.qty_made == 10
    assert batch.qty_left == 10


def test_create_second_batch_number(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    create_batch(1, 1, 10, "2026-12-01")
    batch = create_batch(1, 1, 5, "2026-12-01")

    assert batch.batch_no == "RS-MNG-261201-02"


def test_missing_shelf_life(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    with get_conn() as conn:
        conn.execute("UPDATE products SET shelf_life_days = NULL WHERE id = 1")

    with pytest.raises(ValueError, match="Shelf life"):
        create_batch(1, 1, 10, "2026-12-01")


def test_invalid_product(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    with pytest.raises(ValueError, match="Product not found"):
        create_batch(99, 1, 10, "2026-12-01")


def test_invalid_pack_size(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    with pytest.raises(ValueError, match="Pack size"):
        create_batch(1, 99, 10, "2026-12-01")


def test_invalid_quantity(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    with pytest.raises(ValueError, match="Quantity"):
        create_batch(1, 1, 0, "2026-12-01")
