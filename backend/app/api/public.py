"""The public batch page the QR code on every label opens (SRS FR-37). No login.

Shows only product facts. Never shows buyer names or phone numbers (NFR-9).
"""

import json
from html import escape

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from app.db import get_conn

router = APIRouter(tags=["public"])

NUTRITION_ROWS = [
    ("energy_kcal", "Energy", "kcal"),
    ("protein_g", "Protein", "g"),
    ("carbohydrate_g", "Carbohydrate", "g"),
    ("total_sugars_g", "Total sugars", "g"),
    ("total_fat_g", "Total fat", "g"),
    ("saturated_fat_g", "Saturated fat", "g"),
    ("sodium_mg", "Sodium", "mg"),
]


@router.get("/p/{batch_no}", response_class=HTMLResponse)
def batch_page(batch_no: str) -> str:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT b.batch_no, b.made_on, b.best_before,
                   p.name, p.veg, p.ingredients_json, p.allergens_json, p.allergens_confirmed,
                   p.storage_instructions, p.story, p.nutrition_json,
                   s.business_name, s.address, s.fssai_number, s.customer_care
            FROM batches b
            JOIN products p ON p.id = b.product_id
            JOIN sellers s ON s.id = p.seller_id
            WHERE b.batch_no = ?
            """,
            (batch_no,),
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Batch not found.")

    e = escape
    ingredients = ", ".join(e(i["name"]) for i in json.loads(row["ingredients_json"]))
    allergens = json.loads(row["allergens_json"] or "[]") if row["allergens_confirmed"] else []
    nutrition = json.loads(row["nutrition_json"]) if row["nutrition_json"] else {}
    nutrition_rows = "".join(
        f"<tr><td>{label}</td><td>{nutrition[key]:.1f} {unit}</td></tr>"
        for key, label, unit in NUTRITION_ROWS
        if nutrition.get(key) is not None
    )
    veg = "Veg" if row["veg"] else "Non-veg"

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(row["name"])} · {e(row["batch_no"])}</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:20px;color:#1f2d24;
      background:#fdf8ef;line-height:1.5}}
 h1{{margin:0 0 4px;font-size:1.5rem}} .muted{{color:#5c6b61;font-size:.9rem}}
 .card{{background:#fff;border-radius:12px;padding:14px 16px;margin:12px 0;
       box-shadow:0 1px 3px rgba(0,0,0,.08)}}
 table{{width:100%;border-collapse:collapse}} td{{padding:4px 0;border-bottom:1px solid #eee}}
 .tag{{display:inline-block;background:#e5f4e4;color:#1d6b35;border-radius:6px;
      padding:2px 8px;font-size:.8rem}}
</style></head><body>
<h1>{e(row["name"])}</h1>
<div class="muted">by {e(row["business_name"])} · <span class="tag">{veg}</span></div>
<div class="card">{e(row["story"] or "")}</div>
<div class="card"><table>
 <tr><td>Batch</td><td><b>{e(row["batch_no"])}</b></td></tr>
 <tr><td>Made on</td><td>{e(row["made_on"])}</td></tr>
 <tr><td>Best before</td><td>{e(row["best_before"])}</td></tr>
 <tr><td>FSSAI Reg. No.</td><td>{e(row["fssai_number"] or "-")}</td></tr>
</table></div>
<div class="card"><b>Ingredients:</b> {ingredients}
 {f"<br><b>Contains:</b> {e(', '.join(allergens))}" if allergens else ""}
 {f"<br><b>Storage:</b> {e(row['storage_instructions'])}" if row["storage_instructions"] else ""}
</div>
{
        f'<div class="card"><b>Nutrition per 100 g</b> <span class="muted">(approximate values '
        f"calculated from recipe)</span><table>{nutrition_rows}</table></div>"
        if nutrition_rows
        else ""
    }
<div class="card muted">Made by {e(row["business_name"])}, {e(row["address"])}.
 Contact: {e(row["customer_care"] or "-")}</div>
<p class="muted">Ruchi-Setu supports small food makers with records and labels.
 Food safety is certified by FSSAI and accredited labs.</p>
</body></html>"""
