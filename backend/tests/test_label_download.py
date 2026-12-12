"""Tests for protected PDF label download endpoint."""

import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db.seed import seed
from app.labels import label as label_mod
from app.labels import make_label
from app.main import app
from app.security import create_access_token


@pytest.fixture
def label_api(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-ci-at-least-32-chars")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "label_dl.db"))
    monkeypatch.setattr(label_mod, "LABELS_DIR", tmp_path / "labels")
    seed()
    result = make_label(1, 1)
    with db_conn.get_conn() as conn:
        label_id = conn.execute(
            "SELECT id FROM labels WHERE order_item_id = 1 AND batch_id = 1"
        ).fetchone()["id"]
    client = TestClient(app)
    return client, label_id, result.pdf_path, tmp_path


def test_download_label_requires_authentication(label_api):
    client, label_id, _, _ = label_api
    res = client.get(f"/api/labels/{label_id}/pdf")
    assert res.status_code == 401


def test_download_label_returns_pdf_for_owning_seller(label_api):
    client, label_id, _, _ = label_api
    token = create_access_token(1)
    res = client.get(
        f"/api/labels/{label_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF-")


def test_download_label_forbids_different_seller(label_api):
    client, label_id, _, _ = label_api
    with db_conn.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sellers (id, name, phone, address, email, password_hash, business_name)
            VALUES (2, 'Other', '919900000088', 'Pune', 'other@example.com', 'h', 'Other Kitchen')
            """
        )
    token_other = create_access_token(2)
    res = client.get(
        f"/api/labels/{label_id}/pdf",
        headers={"Authorization": f"Bearer {token_other}"},
    )
    assert res.status_code == 403


def test_download_label_unknown_id_returns_404(label_api):
    client, _, _, _ = label_api
    token = create_access_token(1)
    res = client.get(
        "/api/labels/9999/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404


def test_download_label_missing_file_returns_404(label_api):
    client, label_id, pdf_path, _ = label_api
    from pathlib import Path

    Path(pdf_path).unlink()
    token = create_access_token(1)
    res = client.get(
        f"/api/labels/{label_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404


def test_download_label_rejects_path_outside_labels_dir(label_api):
    client, label_id, _, tmp_path = label_api
    outside_pdf = tmp_path / "secret.pdf"
    outside_pdf.write_bytes(b"%PDF-outside")

    with db_conn.get_conn() as conn:
        conn.execute("UPDATE labels SET pdf_path = ? WHERE id = ?", (str(outside_pdf), label_id))

    token = create_access_token(1)
    res = client.get(
        f"/api/labels/{label_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404


def test_download_label_handles_malformed_record_safely(label_api):
    client, label_id, _, _ = label_api
    with db_conn.get_conn() as conn:
        conn.execute("UPDATE labels SET pdf_path = '' WHERE id = ?", (label_id,))

    token = create_access_token(1)
    res = client.get(
        f"/api/labels/{label_id}/pdf",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404
