# Brief: Labels & website — ____________ (your name)

> **How to use:** paste this file + `AGENTS.md` + `CONTRACTS.md` + `docs/GIT_WORKFLOW.md` into your AI at the start of every chat.
> First time? Do **Part A** of `docs/GIT_WORKFLOW.md` (one-time setup). Your branch is `labels`. Daily, follow **Part B** (save to your branch → pull main → merge into main when it works).

## Who I am and what I own
I am on team GulabJamun, building **Ruchi-Setu** (WhatsApp assistant for home food makers).
I own **only**:
- `backend/app/labels/` — the FSSAI label PDF with QR code
- `dashboard/` — the React website (setup forms + dashboard)

I also own the **demo script** in the README and run the demo practice.

## Part 1 — The label: `make_label(order_item_id, batch_id) -> LabelResult`
- Use `reportlab` for the PDF and `qrcode` for the QR. Save to `data/labels/{batch_no}_{order_item_id}.pdf`.
- First call `tools.fssai.check(seller_id)`. If not `ok_to_label` → raise `FssaiNotVerified`. **No label without a valid FSSAI number.**
- Size: one label per page, about 100 mm × 75 mm (fits a jar). Plain, readable, black on white.
- Must show (see `data/fssai_rules.json` → `label_fields`):
  1. Product name (large)
  2. Ingredients in **descending order by weight**
  3. Allergens — only if `allergens_confirmed`; e.g. "Contains: mustard"
  4. Veg symbol (green square, green dot) / non-veg (brown square, brown triangle)
  5. **Nutrition per 100 g** table — energy, protein, carbohydrate, total sugars, added sugars, total fat, saturated fat, trans fat, cholesterol, sodium. **Sugar, sodium and saturated fat in bold, larger type.** If `nutrition_is_estimate`: small line "Approximate values calculated from recipe."
  6. Maker name and full address
  7. FSSAI logo + "Lic./Reg. No. 21226999000123" (get the logo file from fssai.gov.in, put it in `backend/app/labels/assets/`)
  8. Net quantity (e.g. "Net Qty: 200 g")
  9. **MRP ₹120.00 (incl. of all taxes)** — from the **pack size**, never the order's sale price
  10. Batch No., Mfg. date, Best before date
  11. Storage instructions
  12. Customer care: phone
  13. QR code → `{PUBLIC_BASE_URL}/p/{batch_no}`
- Return `LabelResult(order_item_id, batch_id, pdf_path, qr_url)`.

## Part 2 — The website (`dashboard/`)
- React + Vite. Start with `npm create vite@latest . -- --template react`. Keep it simple: plain CSS or one small CSS file, no heavy UI library unless the team agrees.
- Colours from our deck: cream `#f5f0e6`, ink `#1f2a30`, teal `#2f8f84`, yellow `#ffde59`. Black text.
- Until the API is ready, load `data/sample_api/*.json` (same shapes as the real API). Put the API base URL in one config file so switching is one line.

Pages (CONTRACTS.md §8):
1. **Setup** — seller profile form, yearly turnover, certificate upload, **FSSAI status card**: green ✓ or a list of what's missing with FoSCoS / PMFME links.
2. **Products** — list + add form (name, ingredients, pack sizes with MRP, shelf life, storage). Show **cost per jar vs MRP** and profit; red warning if MRP < cost. Nutrition panel with an "estimate" badge.
3. **Stock** — batches oldest first: batch no., product, pack, jars left, best-before (orange if < 15 days). "Add batch" form.
4. **Orders** — sorted by delivery date, status colour chips. Each order shows its items, sale price vs MRP, and links to label PDFs. Buttons: Confirm, Approve. "New order" form (fields, or a free-text box that goes through the AI).
5. **Batch lookup** — type a batch number → product, dates, and which orders/buyers got it (traceability).

## Your branch
```cmd
git checkout -b labels
git push -u origin labels
```
Work on `labels` for every task below. When a task's "Done when" passes, merge it into `main` (GIT_WORKFLOW Part B step 3).

## Day-by-day
| Day | Task | Done when |
|---|---|---|
| 1 | Label PDF from seed data with all 13 fields | Open the PDF, tick every field against the list above |
| 2 | Website: Orders + Stock pages from sample JSON | Pages render the sample data cleanly |
| 3 | Nutrition panel on label (bold sugar/sodium/sat fat), QR, FSSAI refusal | Scan the QR with a phone → opens `/p/{batch_no}` |
| 4 | Setup, Products, Batch lookup pages on the **real** API; forms post to the API | A typed order from the website produces a label |
| 5 | Run the demo script twice with the team; fix what breaks | Demo is smooth |

## Tests I must write (`backend/tests/test_labels.py`)
- Label is made for the seed order and the PDF file exists.
- Unverified seller → `FssaiNotVerified`.
- Label text contains MRP from pack size, not the sale price (order item 2 is billed ₹85, label must say ₹90).

## Don'ts
- Don't calculate stock, cost or nutrition in the label or website — get them from tools/API.
- Don't change the API shapes; if you need a new field, ask the team.
- Run `npx prettier --write .` before every merge into `main`.
