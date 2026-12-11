from datetime import date, timedelta

import app.db.conn as db
from app.db import init_db
from app.tools.fssai import check


def add_seller(conn, **changes):
    seller = {
        "id": 1,
        "name": "Test Seller",
        "phone": "919900000001",
        "address": "Hubballi",
        "email": "test@example.com",
        "password_hash": "test_hash",
        "business_name": "Test Foods",
        "annual_turnover_paise": 80000000,
        "fssai_number": "21226999000123",
        "fssai_type": "basic_registration",
        "fssai_valid_until": (date.today() + timedelta(days=180)).isoformat(),
        "fssai_verified": 1,
    }
    seller.update(changes)

    conn.execute(
        """
        INSERT INTO sellers (
            id, name, phone, address, email, password_hash,
            business_name, annual_turnover_paise, fssai_number,
            fssai_type, fssai_valid_until, fssai_verified
        ) VALUES (
            :id, :name, :phone, :address, :email, :password_hash,
            :business_name, :annual_turnover_paise, :fssai_number,
            :fssai_type, :fssai_valid_until, :fssai_verified
        )
        """,
        seller,
    )


def setup_test_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    init_db()

    with db.get_conn() as conn:
        add_seller(conn)


def test_valid_fssai(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)
    result = check(1)

    assert result.format_ok
    assert result.not_expired
    assert result.ok_to_label


def test_invalid_fssai_number(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE sellers SET fssai_number = ? WHERE id = ?",
            ("12345", 1),
        )

    result = check(1)

    assert not result.format_ok
    assert not result.ok_to_label


def test_expired_fssai(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)
    yesterday = (date.today() - timedelta(days=1)).isoformat()

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE sellers SET fssai_valid_until = ? WHERE id = ?",
            (yesterday, 1),
        )

    result = check(1)

    assert not result.not_expired
    assert not result.ok_to_label
    assert "foscos.fssai.gov.in" in result.guidance


def test_wrong_licence_type(tmp_path, monkeypatch):
    setup_test_db(tmp_path, monkeypatch)

    with db.get_conn() as conn:
        conn.execute(
            "UPDATE sellers SET fssai_type = ? WHERE id = ?",
            ("state_licence", 1),
        )

    result = check(1)

    assert result.type_needed.value == "basic_registration"
    assert not result.ok_to_label
