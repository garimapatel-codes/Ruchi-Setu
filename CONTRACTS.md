# CONTRACTS.md — how the pieces talk to each other

Every function below is **public**: other folders may call it. Everything else in your folder is private.
All types come from `backend/app/models.py`. Database tables are in `backend/app/db/schema.sql`.
Changing anything here needs team agreement; the team lead makes the edit.

**Scope now:** English text only, on WhatsApp and the website.
**Phase 2:** voice notes (Groq Whisper) and Hindi. The design already allows both — see §9.

---

## 1. The full flow

```
Seller WhatsApp ─► whatsapp.parse_webhook() ─┐
Seller website  ─► api routes (forms)  ──────┼─► InboundMessage ─► orchestrator.handle_message()
                                             │
        ┌──────────────┬──────────────┬──────┴───────┬──────────────┬──────────────┐
        ▼              ▼              ▼              ▼              ▼              ▼
  agents.run_*   tools.fssai    tools.stock    tools.batches  tools.costing  labels.make_label
                               tools.shortfall               tools.nutrition
        └──────────────┴──────────────┴──────┬───────┴──────────────┴──────────────┘
                                             ▼
                                 list[OutboundMessage] ─► whatsapp.send() ─► Seller / Buyer
```

The orchestrator is the **only** place that decides what happens next.
Tools never call agents. Agents never touch the database. The website calls the same tools.

---

## 2. Pricing rule (important)

- **MRP** belongs to the pack size. It is printed on the label and **never changes per order**.
- **Sale price** belongs to each order line. It defaults to MRP. The seller may bill **lower**, never **higher** (selling above MRP is illegal).
- Costing compares cost per jar with MRP and warns if MRP is below cost.

---

## 3. WhatsApp layer — `backend/app/whatsapp/` (owner: WhatsApp & backend)

| Function | Output | Notes |
|---|---|---|
| `parse_webhook(payload: dict) -> list[InboundMessage]` | parsed messages | text, image (certificate), contacts (forwarded contact card → `contact_name`, `contact_phone`), button replies |
| `send(msg: OutboundMessage) -> None` | — | `buttons` → reply buttons (max 3, title ≤ 20 chars). `document` → upload PDF, send with caption |
| `download_media(media_id: str) -> bytes` | file bytes | for certificate photos |
| `transcribe(media_id: str) -> str` | text | **phase 2** |

Routes in `main.py`: `GET /webhook` (Meta verification), `POST /webhook` (messages).

**Button payload format:** `"<ACTION>:<id>"`

| Action | Meaning |
|---|---|
| `YES:<order_id>` / `NO:<order_id>` | confirm / reject the order summary |
| `APPROVE:<order_id>` / `REDO:<order_id>` | approve labels / ask again |
| `PRICE_OK:<product_id>` / `PRICE_EDIT:<product_id>` | accept cost vs MRP at setup |
| `SEND:<order_id>` / `SKIP:<order_id>` | send / don't send the delay message to the buyer |
| `STOCK_OK:<draft_id>` | confirm a new batch |

---

## 4. AI agents — `backend/app/agents/` (owner: AI & agents)

| Function | Output | When |
|---|---|---|
| `run_intake(text, products: list[ProductRef], today: str) -> IntakeResult` | order **or** stock-in | every free-text message (1 AI call) |
| `run_setup(text: str) -> SetupResult` | product data | once per product |
| `read_certificate(image: bytes) -> CertificateRead` | FSSAI details from photo | once per seller (part of the Setup agent) |
| `run_story(product: Product) -> StoryResult` | ingredient note for buyers | once per product, then reused |

Rules for agents:
- Return **only** JSON matching the model; parse with `Model.model_validate_json(...)`.
- Unclear → leave `None` and add the field name to `missing_fields`. **Never invent.**
- Resolve relative dates ("Friday", "tomorrow", "today") using `today`.
- `shelf_life_days` is never guessed.
- Phone numbers: keep digits only; if 10 digits, add `91`.
- Multi-item orders: one `IntakeItem` per product line.
- `read_certificate` uses a vision model (Groq). If confidence < 0.8, the orchestrator asks the seller to type the number.

Example — *"Ramesh Stores 9900000002 wants 24 mango pickle 200g and 10 chakli by Friday"* (today 2026-11-26):
```json
{
  "intent": "new_order",
  "items": [
    {"product_id": 1, "product_name_raw": "mango pickle", "pack_size_label": "200 g jar", "quantity": 24, "sale_price_paise": null},
    {"product_id": 2, "product_name_raw": "chakli", "pack_size_label": "250 g pack", "quantity": 10, "sale_price_paise": null}
  ],
  "stock": null,
  "buyer_name": "Ramesh Stores",
  "buyer_phone": "919900000002",
  "delivery_date": "2026-11-27",
  "notes": null,
  "missing_fields": [],
  "confidence": 0.9
}
```

Example — *"made 30 jars mango 200g today"*:
```json
{"intent": "add_stock", "items": [], "stock": {"product_id": 1, "product_name_raw": "mango", "pack_size_label": "200 g jar", "quantity": 30, "made_on": "2026-11-26"}, "missing_fields": [], "confidence": 0.95}
```

---

## 5. Orchestrator — `backend/app/orchestrator/` (owner: AI & agents)

`handle_message(msg: InboundMessage) -> list[OutboundMessage]` — plain rules, no AI. State lives in `conversation_state`.

### 5a. Onboarding (step 00 on slide 6: FSSAI check)

| State | Trigger | Action | Next |
|---|---|---|---|
| new phone | any message | Welcome. Ask for FSSAI certificate photo (or number) and yearly turnover range | `onboard_fssai` |
| onboard_fssai | image | `read_certificate` → save → `fssai.check` | — |
| onboard_fssai | after check | If `ok_to_label`: "FSSAI verified ✓". Else: send `missing` + `guidance` (FoSCoS link, PMFME helper) | `onboard_product` or stay |
| onboard_product | recipe text | `run_setup` → ask only for `missing_fields` → save product → `nutrition.estimate` | `price_check` |
| price_check | — | `costing.cost_per_pack` → "Cost ₹38/jar · Suggested min ₹46 · MRP ₹120 · Profit ₹82" [PRICE_OK][PRICE_EDIT] | idle after OK |
| any | "add product" | start product setup again | `onboard_product` |

### 5b. Orders

| State | Trigger | Action | Next |
|---|---|---|---|
| idle | text → `run_intake` = `new_order` | create order + items (sale price = MRP unless given) | — |
| — | `buyer_phone` missing | "What's the buyer's WhatsApp number? You can forward their contact." | `awaiting_buyer_phone` |
| awaiting_buyer_phone | contacts / number | save buyer | — |
| — | order complete | "24 × Mango Pickle 200 g + 10 × Chakli 250 g for Ramesh Stores, Fri 27 Nov. Total ₹3,780?" [YES][NO] | `awaiting_confirm` |
| awaiting_confirm | `YES` | `fssai.check` (refuse if not ok) → `stock.reserve` | — |
| — | fully covered | `labels.make_label` per item+batch → send PDFs [APPROVE][REDO] | `awaiting_approve` |
| — | short | `shortfall.plan` → send plan + delay message draft [SEND][SKIP] | `awaiting_delay_ok` |
| awaiting_delay_ok | `SEND` / `SKIP` | send / don't send delay message to buyer | idle (order `short`) |
| awaiting_confirm | `NO` | cancel, `stock.release`, "What should I change?" | idle |
| awaiting_approve | `APPROVE` | mark labels approved → send buyer the label PDF + story note | idle |
| awaiting_approve | `REDO` | "What's wrong?" → re-run intake on reply | `awaiting_confirm` |
| any | intake `missing_fields` | ask only for the missing field | unchanged |

### 5c. Stock in

| State | Trigger | Action | Next |
|---|---|---|---|
| idle | `run_intake` = `add_stock` | "New batch: 30 × Mango Pickle 200 g, made 26 Nov, best before 25 May 2027?" [STOCK_OK] | `awaiting_stock_ok` |
| awaiting_stock_ok | `STOCK_OK` | `batches.create_batch` → "Batch RS-MNG-261126-01 added" → re-try any `short` orders | idle |

---

## 6. Tools — `backend/app/tools/` (owner: Data & tools)

| Function | Output | Rule |
|---|---|---|
| `fssai.check(seller_id) -> FssaiCheck` | status + what's missing | 14 digits · type held ≥ type needed (from turnover, `data/fssai_rules.json`) · not expired · warn if < 60 days left · `ok_to_label` only if all pass. Guidance links FoSCoS + PMFME |
| `stock.reserve(order_id) -> ReserveResult` | per item | **oldest `made_on` first**, skip batches whose `best_before` < delivery date, write `order_allocations`, lower `qty_left` |
| `stock.release(order_id) -> None` | — | undo reservation |
| `stock.current_stock(seller_id) -> list[Batch]` | `qty_left > 0` | dashboard |
| `batches.create_batch(product_id, pack_size_id, qty, made_on) -> Batch` | new batch | `RS-{CODE}-{YYMMDD}-{NN}`, `best_before = made_on + shelf_life_days`; refuse if shelf life unknown |
| `costing.cost_per_pack(pack_size_id) -> CostBreakdown` | cost per jar | ingredients ÷ `units_per_batch` + packaging + gas + labour; min price = total × (1 + margin); compares with MRP |
| `shortfall.plan(order_id, reserve: ReserveResult) -> ShortfallPlan` | what to cook | batches needed per line (ceil), ingredient totals, `ready_by` = today + 1, polite delay draft for buyer |
| `nutrition.estimate(product_id) -> NutritionPer100g` | per 100 g | Σ(ingredient qty × reference per 100 g) ÷ `batch_yield_g` × 100, using `data/nutrition_reference.json` (IFCT 2017). Marked **estimate** |

---

## 7. Labels — `backend/app/labels/` (owner: Labels & dashboard)

| Function | Output | Rule |
|---|---|---|
| `make_label(order_item_id, batch_id) -> LabelResult` | PDF + QR | Raises `FssaiNotVerified` unless `fssai.check(...).ok_to_label`. Saves to `data/labels/` |

Every label shows (FSSAI, see `data/fssai_rules.json`):
product name · ingredients in descending order by weight · allergens (only if confirmed) · veg/non-veg symbol ·
**nutrition per 100 g** (with "Approximate values calculated from recipe" while `nutrition_is_estimate`) ·
sugar, salt (sodium) and saturated fat in **bold, larger type** · maker name & address · FSSAI logo + number ·
net quantity · **MRP (incl. of all taxes)** from the pack size · batch no. · date of manufacture/packing ·
best before · storage instructions · customer care.
QR opens `GET /p/{batch_no}`: product, ingredients, batch dates, maker, FSSAI number, story note.

---

## 8. Website — `backend/app/api/` + `dashboard/`

### Backend routes (owner: WhatsApp & backend)

| Route | Does |
|---|---|
| `POST /api/seller` | seller profile + turnover + FSSAI number (setup form) |
| `POST /api/seller/certificate` | upload certificate photo → `read_certificate` → `fssai.check` |
| `GET /api/seller/fssai` | `FssaiCheck` |
| `POST /api/products` | add product (form or free-text recipe → `run_setup`) |
| `GET /api/products` | `list[Product]` incl. cost breakdown |
| `POST /api/batches` | add stock (same as WhatsApp stock-in) |
| `POST /api/orders` | typed order — either form fields, or a free-text box → `run_intake` |
| `POST /api/orders/{id}/confirm` | same as YES |
| `POST /api/orders/{id}/approve` | same as APPROVE |
| `GET /api/orders?from&to` | `list[Order]` sorted by delivery date |
| `GET /api/stock` | `list[Batch]` with `qty_left > 0` |
| `GET /api/batches/{batch_no}` | batch + which orders used it |
| `GET /p/{batch_no}` | public batch page for the QR code |

Website messages go through the **same orchestrator and tools** (`InboundMessage.channel = "web"`), so behaviour never differs between channels.

### Dashboard pages (owner: Labels & dashboard)

1. **Setup** — seller profile, FSSAI status card (✓ / what's missing + links), certificate upload.
2. **Products** — add/edit product, pack sizes with MRP, cost per jar vs MRP, nutrition (estimate badge).
3. **Stock** — batches oldest first, best-before, add-batch form.
4. **Orders** — by delivery date, status colours, typed-order form, confirm/approve buttons, label PDF links.
5. **Batch lookup** — search a batch number → orders and buyers that got it (traceability).

Until the API is ready, read `data/sample_api/*.json`.

---

## 9. Phase 2 (designed for, not built now)

- **Voice notes:** `parse_webhook` calls `transcribe`, puts text in `InboundMessage.text`. Nothing else changes.
- **Hindi:** agents already read mixed text; add `language` to `conversation_state.context`, and reply templates per language in one file (`orchestrator/replies.py`). Labels stay English + Hindi optional.
