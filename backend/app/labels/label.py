"""FSSAI-compliant PDF label + QR generator. Owner: Labels & dashboard."""

from __future__ import annotations

import json
import os
from datetime import datetime
from io import BytesIO
from pathlib import Path

import qrcode
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.db import get_conn
from app.models import FssaiNotVerified, LabelResult
from app.tools import fssai

LABELS_DIR = Path(__file__).resolve().parents[3] / "data" / "labels"

_NUTRITION_ROWS = [
    ("energy_kcal", "Energy", "kcal", False),
    ("protein_g", "Protein", "g", False),
    ("carbohydrate_g", "Carbohydrate", "g", False),
    ("total_sugars_g", "Total Sugars", "g", True),
    ("added_sugars_g", "Added Sugars", "g", False),
    ("total_fat_g", "Total Fat", "g", False),
    ("saturated_fat_g", "Saturated Fat", "g", True),
    ("trans_fat_g", "Trans Fat", "g", False),
    ("cholesterol_mg", "Cholesterol", "mg", False),
    ("sodium_mg", "Sodium", "mg", True),
]


def _format_mrp(paise: int | None) -> str:
    if paise is None:
        return "N/A"
    if paise % 100 == 0:
        return f"Rs. {paise // 100} (incl. of all taxes)"
    return f"Rs. {paise / 100:.2f} (incl. of all taxes)"


def _nice_date(iso: str) -> str:
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d %b %Y").lstrip("0")
    except ValueError:
        return iso


def _wrap_text(
    text: str,
    font_name: str,
    font_size: float,
    max_width: float,
) -> list[str]:
    words = text.split()
    if not words:
        return []

    from reportlab.pdfbase.pdfmetrics import stringWidth

    lines: list[str] = []
    current = words[0]

    for word in words[1:]:
        candidate = f"{current} {word}"

        if stringWidth(candidate, font_name, font_size) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word

    lines.append(current)
    return lines


def _qr_png_bytes(url: str) -> BytesIO:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )

    qr.add_data(url)
    qr.make(fit=True)

    img = qr.make_image(
        fill_color="black",
        back_color="white",
    )

    buf = BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    return buf


def _draw_veg_symbol(
    c: canvas.Canvas,
    x: float,
    y: float,
    is_veg: bool,
) -> None:
    size = 5 * mm

    mark_color = colors.HexColor("#1D6B35") if is_veg else colors.HexColor("#B91C1C")

    c.saveState()
    c.setStrokeColor(mark_color)
    c.setLineWidth(1)

    c.rect(
        x,
        y,
        size,
        size,
        stroke=1,
        fill=0,
    )

    c.setFillColor(mark_color)

    c.circle(
        x + size / 2,
        y + size / 2,
        size * 0.25,
        stroke=0,
        fill=1,
    )

    c.restoreState()


def _render_pdf(
    out_path: Path,
    data: dict,
    qr_url: str,
) -> None:
    width, height = 148 * mm, 210 * mm
    margin = 10 * mm
    content_width = width - 2 * margin

    c = canvas.Canvas(
        str(out_path),
        pagesize=(width, height),
    )

    c.setTitle(f"{data['product_name']} - {data['batch_no']}")

    y = height - margin

    # Header: Product name + Veg/Non-veg mark
    _draw_veg_symbol(
        c,
        width - margin - 5 * mm,
        y - 5 * mm,
        bool(data["veg"]),
    )

    c.setFont("Helvetica-Bold", 13)
    for line in _wrap_text(data["product_name"], "Helvetica-Bold", 13, content_width - 8 * mm):
        c.drawString(margin, y - 4 * mm, line)
        y -= 5.2 * mm

    y -= 3 * mm

    c.setFont("Helvetica", 9)

    c.drawString(
        margin,
        y,
        f"Net Qty: {data['net_qty_g']} g ({data['pack_label']})  |  "
        f"MRP: {_format_mrp(data['mrp_paise'])}",
    )

    y -= 4 * mm

    c.line(
        margin,
        y,
        width - margin,
        y,
    )

    y -= 5 * mm

    def draw_section(
        title: str,
        body: str,
        font_size: float = 8,
    ) -> None:
        nonlocal y

        c.setFont("Helvetica-Bold", font_size)
        c.drawString(margin, y, title)

        y -= 3.6 * mm

        c.setFont("Helvetica", font_size)

        for line in _wrap_text(
            body,
            "Helvetica",
            font_size,
            content_width,
        ):
            c.drawString(margin, y, line)
            y -= 3.5 * mm

        y -= 1.5 * mm

    # Ingredients sorted descending by weight
    ingredients = json.loads(data["ingredients_json"] or "[]")

    ingredients_sorted = sorted(
        ingredients,
        key=lambda item: float(item.get("qty_per_batch") or 0),
        reverse=True,
    )

    ing_text = ", ".join(item["name"] for item in ingredients_sorted if item.get("name")) or "-"

    draw_section(
        "Ingredients (in descending order by weight):",
        ing_text,
    )

    # Confirmed allergens only
    allergens = json.loads(data["allergens_json"] or "[]") if data["allergens_confirmed"] else []

    if allergens:
        draw_section(
            "Allergen Advice (Contains):",
            ", ".join(allergens),
        )

    # Batch, dates, storage, maker, FSSAI
    draw_section(
        "Batch & Date Details:",
        f"Batch No: {data['batch_no']}   |   "
        f"Mfg/Pkg Date: {_nice_date(data['made_on'])}   |   "
        f"Best Before: {_nice_date(data['best_before'])}",
    )

    if data["storage_instructions"]:
        draw_section(
            "Storage Instructions:",
            data["storage_instructions"],
        )

    maker = data["business_name"] or data["seller_name"]

    draw_section(
        "Manufactured & Packed By:",
        f"{maker}, {data['address']}  |  Customer Care: {data['customer_care'] or '-'}",
    )

    c.setFont("Helvetica-Bold", 9)

    c.drawString(
        margin,
        y,
        f"FSSAI Lic./Reg. No.: {data['fssai_number']}",
    )

    y -= 5 * mm

    c.line(
        margin,
        y,
        width - margin,
        y,
    )

    y -= 5 * mm

    # Nutrition panel + QR code side by side
    nutrition = json.loads(data["nutrition_json"]) if data["nutrition_json"] else {}

    c.setFont("Helvetica-Bold", 9)

    c.drawString(
        margin,
        y,
        "Nutrition Information (per 100 g)",
    )

    y -= 3.5 * mm

    if data["nutrition_is_estimate"]:
        c.setFont("Helvetica-Oblique", 7)

        c.drawString(
            margin,
            y,
            "Approximate values calculated from recipe",
        )

        y -= 3.5 * mm

    qr_size = 32 * mm
    qr_x = width - margin - qr_size

    qr_y = max(
        margin + 6 * mm,
        y - qr_size + 3 * mm,
    )

    qr_img = ImageReader(_qr_png_bytes(qr_url))

    c.drawImage(
        qr_img,
        qr_x,
        qr_y,
        width=qr_size,
        height=qr_size,
    )

    c.setFont("Helvetica", 6.5)

    c.drawCentredString(
        qr_x + qr_size / 2,
        qr_y - 3.5 * mm,
        "Scan for batch details",
    )

    table_width = content_width - qr_size - 6 * mm

    for key, label, unit, highlight in _NUTRITION_ROWS:
        val = nutrition.get(key)

        if val is None:
            continue

        font = "Helvetica-Bold" if highlight else "Helvetica"
        size = 9.5 if highlight else 8

        c.setFont(font, size)

        c.drawString(
            margin,
            y,
            label,
        )

        c.drawRightString(
            margin + table_width,
            y,
            f"{float(val):.1f} {unit}",
        )

        y -= 4.0 * mm

    c.showPage()
    c.save()


def make_label(
    order_item_id: int,
    batch_id: int,
) -> LabelResult:
    """
    Make the FSSAI PDF label.

    Raise FssaiNotVerified unless fssai.check(...).ok_to_label.
    """

    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT
                oi.id AS order_item_id,
                oi.product_id AS item_product_id,
                oi.pack_size_id AS item_pack_size_id,

                o.seller_id AS order_seller_id,

                b.id AS batch_id,
                bp.seller_id AS batch_seller_id,
                b.batch_no,
                b.product_id AS batch_product_id,
                b.pack_size_id AS batch_pack_size_id,
                b.made_on,
                b.best_before,

                p.seller_id AS product_seller_id,
                p.name AS product_name,
                p.veg,
                p.ingredients_json,
                p.allergens_json,
                p.allergens_confirmed,
                p.storage_instructions,
                p.nutrition_json,
                p.nutrition_is_estimate,

                ps.label AS pack_label,
                ps.net_qty_g,
                ps.mrp_paise,

                s.id AS seller_id,
                s.name AS seller_name,
                s.business_name,
                s.address,
                s.fssai_number,
                s.customer_care

            FROM order_items oi

            JOIN orders o
                ON o.id = oi.order_id

            JOIN batches b
                ON b.id = ?

            JOIN products bp
                ON bp.id = b.product_id

            JOIN products p
                ON p.id = oi.product_id

            JOIN pack_sizes ps
                ON ps.id = oi.pack_size_id

            JOIN sellers s
                ON s.id = o.seller_id

            WHERE oi.id = ?
            """,
            (batch_id, order_item_id),
        ).fetchone()

    if row is None:
        raise ValueError(f"Order item {order_item_id} or batch {batch_id} not found")

    # Validate product, pack size and seller ownership
    if (
        row["item_product_id"] != row["batch_product_id"]
        or row["item_pack_size_id"] != row["batch_pack_size_id"]
        or row["order_seller_id"] != row["product_seller_id"]
        or row["order_seller_id"] != row["seller_id"]
        or row["order_seller_id"] != row["batch_seller_id"]
    ):
        raise ValueError(
            f"Order item {order_item_id} and batch {batch_id} "
            "do not belong to the same product/pack or seller"
        )

    # FSSAI validation: block label generation if invalid or expired
    check = fssai.check(row["seller_id"])

    if not check.ok_to_label:
        raise FssaiNotVerified("; ".join(check.missing) or check.guidance)

    ingredients = json.loads(row["ingredients_json"] or "[]")
    missing_fields = []
    if not (row["product_name"] or "").strip():
        missing_fields.append("product_name")
    if not ingredients:
        missing_fields.append("ingredients")
    if row["mrp_paise"] is None:
        missing_fields.append("mrp_paise")
    if not (row["address"] or "").strip():
        missing_fields.append("seller_address")
    if not (row["business_name"] or row["seller_name"] or "").strip():
        missing_fields.append("maker_name")
    if not (row["fssai_number"] or "").strip():
        missing_fields.append("fssai_number")
    if missing_fields:
        raise ValueError(f"Missing required label information: {', '.join(missing_fields)}")

    base_url = (os.getenv("PUBLIC_BASE_URL") or "http://localhost:8000").rstrip("/")

    qr_url = f"{base_url}/p/{row['batch_no']}"

    LABELS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    pdf_path = LABELS_DIR / f"{order_item_id}-{batch_id}.pdf"

    _render_pdf(
        pdf_path,
        dict(row),
        qr_url,
    )

    now = datetime.now().isoformat(timespec="seconds")

    pdf_path_str = str(pdf_path)

    with get_conn() as conn:
        existing = conn.execute(
            """
            SELECT id
            FROM labels
            WHERE order_item_id = ?
              AND batch_id = ?
            """,
            (order_item_id, batch_id),
        ).fetchone()

        if existing:
            # Regenerated labels must receive fresh approval.
            conn.execute(
                """
                UPDATE labels
                SET pdf_path = ?,
                    qr_url = ?,
                    approved_at = NULL
                WHERE id = ?
                """,
                (
                    pdf_path_str,
                    qr_url,
                    existing["id"],
                ),
            )

        else:
            conn.execute(
                """
                INSERT INTO labels (
                    order_item_id,
                    batch_id,
                    pdf_path,
                    qr_url,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    order_item_id,
                    batch_id,
                    pdf_path_str,
                    qr_url,
                    now,
                ),
            )

    return LabelResult(
        order_item_id=order_item_id,
        batch_id=batch_id,
        pdf_path=pdf_path_str,
        qr_url=qr_url,
    )
