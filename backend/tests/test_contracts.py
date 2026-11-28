"""Shared tests: keep these passing. Each owner adds their own test file next to this one."""

from pathlib import Path

from app.models import (
    CertificateRead,
    IntakeIntent,
    IntakeResult,
    Order,
    SetupResult,
)
from app.tools.batches import make_batch_no

ROOT = Path(__file__).resolve().parents[2] / "data"
SAMPLES = ROOT / "sample_agent_outputs"


def test_batch_no_format():
    assert make_batch_no("mng", "2026-11-26", 1) == "RS-MNG-261126-01"


def test_sample_intake_multi_item():
    r = IntakeResult.model_validate_json((SAMPLES / "intake.json").read_text())
    assert r.intent == IntakeIntent.new_order
    assert len(r.items) == 2 and r.buyer_phone


def test_sample_add_stock():
    r = IntakeResult.model_validate_json((SAMPLES / "add_stock.json").read_text())
    assert r.intent == IntakeIntent.add_stock and r.stock.quantity == 30


def test_sample_setup_never_guesses_shelf_life():
    r = SetupResult.model_validate_json((SAMPLES / "setup.json").read_text())
    assert r.shelf_life_days is None and "shelf_life_days" in r.missing_fields


def test_sample_certificate():
    r = CertificateRead.model_validate_json((SAMPLES / "certificate.json").read_text())
    assert len(r.fssai_number) == 14


def test_sample_api_orders_match_model():
    import json

    for o in json.loads((ROOT / "sample_api" / "orders.json").read_text()):
        Order.model_validate(o)


def test_seed_loads(tmp_path, monkeypatch):
    import app.db.conn as conn
    from app.db import seed

    monkeypatch.setattr(conn, "DB_PATH", str(tmp_path / "t.db"))
    seed.seed()
    with conn.get_conn() as c:
        assert c.execute("SELECT COUNT(*) FROM order_items").fetchone()[0] == 3
        # billed below MRP, but MRP on the pack is unchanged
        sale = c.execute("SELECT sale_price_paise FROM order_items WHERE id=2").fetchone()[0]
        mrp = c.execute("SELECT mrp_paise FROM pack_sizes WHERE id=3").fetchone()[0]
        assert sale < mrp
