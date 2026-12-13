"""Tests for FSSAI PDF label and QR code generation."""

from pathlib import Path

import pytest

from app.db import conn as db_conn
from app.db.seed import seed
from app.labels import label as label_mod
from app.labels import make_label
from app.models import FssaiNotVerified


@pytest.fixture
def label_env(tmp_path, monkeypatch):
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "labels_test.db"))
    monkeypatch.setattr(label_mod, "LABELS_DIR", tmp_path / "labels")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://demo.ruchi.in")
    seed()
    return tmp_path / "labels"


def test_make_label_generates_pdf_qr_and_persists_row(label_env, monkeypatch):
    qr_urls = []
    orig_qr = label_mod._qr_png_bytes

    def spy_qr(url: str):
        qr_urls.append(url)
        return orig_qr(url)

    monkeypatch.setattr(label_mod, "_qr_png_bytes", spy_qr)

    # Seeded order_item 1 is Mango Pickle 200g; batch 1 is RS-MNG-261001-01 (Mango Pickle 200g)
    result = make_label(1, 1)

    pdf_file = Path(result.pdf_path)
    assert pdf_file.is_file()
    assert pdf_file.parent == label_env
    raw = pdf_file.read_bytes()
    assert raw.startswith(b"%PDF-")
    assert b"%%EOF" in raw[-64:]

    expected_url = "https://demo.ruchi.in/p/RS-MNG-261001-01"
    assert result.qr_url == expected_url
    assert qr_urls == [expected_url]

    with db_conn.get_conn() as conn:
        row = conn.execute(
            "SELECT order_item_id, batch_id, pdf_path, qr_url, created_at FROM labels"
        ).fetchone()
    assert row is not None
    assert row["order_item_id"] == 1
    assert row["batch_id"] == 1
    assert row["pdf_path"] == str(pdf_file)
    assert row["qr_url"] == expected_url
    assert row["created_at"]


def test_make_label_raises_when_fssai_invalid(label_env):
    with db_conn.get_conn() as conn:
        conn.execute("UPDATE sellers SET fssai_valid_until = '2020-01-01' WHERE id = 1")

    with pytest.raises(FssaiNotVerified):
        make_label(1, 1)

    assert list(label_env.glob("*.pdf")) == []
    with db_conn.get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) FROM labels").fetchone()[0]
    assert count == 0


def test_make_label_rejects_missing_or_mismatched_records(label_env):
    with pytest.raises(ValueError, match="not found"):
        make_label(999, 1)

    with pytest.raises(ValueError, match="not found"):
        make_label(1, 999)

    # Order item 1 is Mango Pickle 200g, batch 3 is Mango Pickle 500g -> mismatch
    with pytest.raises(ValueError, match="do not belong"):
        make_label(1, 3)

    # Cross-seller mismatch
    with db_conn.get_conn() as conn:
        conn.execute(
            "INSERT INTO orders VALUES (99, 2, NULL, 'whatsapp', '2026-12-01', 'awaiting_confirm', "
            "'2026-11-26T10:00:00')"
        )
        conn.execute("INSERT INTO order_items VALUES (99, 99, 1, 1, 5, 12000)")

    with pytest.raises(ValueError, match="do not belong"):
        make_label(99, 1)


def test_make_label_is_idempotent_for_same_item_and_batch(label_env):
    first = make_label(1, 1)
    second = make_label(1, 1)

    assert first.pdf_path == second.pdf_path
    assert first.qr_url == second.qr_url

    with db_conn.get_conn() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM labels WHERE order_item_id = 1 AND batch_id = 1"
        ).fetchone()[0]
    assert count == 1


def test_make_label_blocks_insufficient_licence_type(label_env):
    # Basic registration is insufficient when turnover exceeds Rs 12 lakh (120_000_000 paise)
    with db_conn.get_conn() as conn:
        conn.execute("UPDATE sellers SET annual_turnover_paise = 500000000 WHERE id = 1")

    with pytest.raises(FssaiNotVerified):
        make_label(1, 1)


def test_make_label_blocks_missing_required_product_info(label_env):
    with db_conn.get_conn() as conn:
        conn.execute("UPDATE pack_sizes SET mrp_paise = NULL WHERE id = 1")

    with pytest.raises(ValueError, match="mrp_paise"):
        make_label(1, 1)


def test_make_label_multiple_batches_and_unapproved_by_default(label_env):
    r1 = make_label(1, 1)
    r2 = make_label(1, 2)

    assert r1.pdf_path != r2.pdf_path
    assert Path(r1.pdf_path).is_file() and Path(r2.pdf_path).is_file()
    assert r1.qr_url.endswith("/p/RS-MNG-261001-01")
    assert r2.qr_url.endswith("/p/RS-MNG-261110-01")

    with db_conn.get_conn() as conn:
        rows = conn.execute("SELECT approved_at FROM labels WHERE order_item_id = 1").fetchall()
    assert len(rows) == 2
    assert all(row["approved_at"] is None for row in rows)


def test_make_label_uses_pack_mrp_not_sale_price(label_env, monkeypatch):
    rendered_data = {}
    orig_render = label_mod._render_pdf

    def spy_render(out_path, data, qr_url):
        rendered_data.update(data)
        return orig_render(out_path, data, qr_url)

    monkeypatch.setattr(label_mod, "_render_pdf", spy_render)

    with db_conn.get_conn() as conn:
        # Bill order_item 1 at Rs 95 (9500 paise), lower than pack MRP Rs 120 (12000 paise)
        conn.execute("UPDATE order_items SET sale_price_paise = 9500 WHERE id = 1")

    make_label(1, 1)
    assert rendered_data["mrp_paise"] == 12000
    assert label_mod._format_mrp(rendered_data["mrp_paise"]).startswith("Rs. 120")
