from app.db import get_conn, init_db
from app.tools.batches import create_batch
from app.tools.stock import current_stock, release, reserve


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


def test_reserve_fifo(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    first = create_batch(1, 1, 5, "2026-12-01")
    second = create_batch(1, 1, 10, "2026-12-02")

    result = reserve(1)

    assert result.fully_covered
    assert result.items[0].allocations[0].batch_id == first.id
    assert result.items[0].allocations[0].qty == 5
    assert result.items[0].allocations[1].batch_id == second.id
    assert result.items[0].allocations[1].qty == 3


def test_reserve_skips_expired_batch(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO batches (
                batch_no, product_id, pack_size_id,
                made_on, best_before, qty_made, qty_left
            )
            VALUES (
                'EXPIRED', 1, 1, '2026-01-01',
                '2026-12-10', 10, 10
            )
            """
        )

    valid = create_batch(1, 1, 10, "2026-12-02")

    result = reserve(1)

    assert result.fully_covered
    assert all(a.batch_id == valid.id for a in result.items[0].allocations)


def test_reserve_reports_shortfall(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    create_batch(1, 1, 5, "2026-12-01")

    result = reserve(1)

    assert not result.fully_covered
    assert result.items[0].short_qty == 3


def test_release_restores_stock(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    batch = create_batch(1, 1, 10, "2026-12-01")
    reserve(1)

    release(1)

    with get_conn() as conn:
        row = conn.execute(
            "SELECT qty_left FROM batches WHERE id = ?",
            (batch.id,),
        ).fetchone()
        allocations = conn.execute("SELECT COUNT(*) FROM order_allocations").fetchone()[0]

    assert row["qty_left"] == 10
    assert allocations == 0


def test_current_stock(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)

    first = create_batch(1, 1, 5, "2026-12-01")
    second = create_batch(1, 1, 10, "2026-12-02")

    stock = current_stock(1)

    assert len(stock) == 2
    assert stock[0].id == first.id
    assert stock[1].id == second.id


def test_reserving_twice_never_takes_jars_twice(monkeypatch, tmp_path):
    setup_database(monkeypatch, tmp_path)
    batch = create_batch(1, 1, 10, "2026-12-01")

    reserve(1)
    again = reserve(1)

    assert again.items[0].allocations[0].qty == 8
    with get_conn() as conn:
        left = conn.execute("SELECT qty_left FROM batches WHERE id = ?", (batch.id,)).fetchone()
        rows = conn.execute("SELECT COUNT(*) FROM order_allocations").fetchone()
    assert left["qty_left"] == 2
    assert rows[0] == 1
