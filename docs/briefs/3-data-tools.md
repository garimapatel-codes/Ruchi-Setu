# Brief: Data & tools — ____________ (your name)

> **How to use:** paste this file + `AGENTS.md` + `CONTRACTS.md` + `docs/GIT_WORKFLOW.md` into your AI at the start of every chat.
> First time? Do **Part A** of `docs/GIT_WORKFLOW.md` (one-time setup). Your branch is `tools`. Daily, follow **Part B** (save to your branch → pull main → merge into main when it works).

## Who I am and what I own
I am on team GulabJamun, building **Ruchi-Setu** (WhatsApp assistant for home food makers).
I own **only**:
- `backend/app/db/` — `schema.sql`, `conn.py`, `seed.py`
- `backend/app/tools/` — stock, batches, costing, shortfall, fssai, nutrition
- `data/fssai_rules.json`, `data/nutrition_reference.json`

My code is **plain Python with no AI**. It must be exact and fully tested.
All functions take ids, read/write SQLite via `get_conn()`, and return models from `backend/app/models.py`.

## Key rules
- Money in **integer paise**. Dates ISO `YYYY-MM-DD`.
- **MRP belongs to the pack size** and never changes per order. `order_items.sale_price_paise` may be lower than MRP, never higher.
- Shelf life is never guessed. No shelf life → refuse to create a batch.

## What my code must do
1. **`stock.reserve(order_id) -> ReserveResult`**
   - For each order item: take batches of that product + pack size, **oldest `made_on` first**, skip batches with `best_before` earlier than the order's `delivery_date`, skip `qty_left = 0`.
   - Write `order_allocations`, reduce `qty_left`. Return allocations + `short_qty` per item.
   - All in **one transaction** (all or nothing).
2. **`stock.release(order_id)`** — undo allocations, give jars back. **`stock.current_stock(seller_id)`** — batches with jars left, oldest first.
3. **`batches.create_batch(product_id, pack_size_id, qty, made_on) -> Batch`**
   - `batch_no = RS-{CODE}-{YYMMDD}-{NN}` (NN = next number for that product+day; `make_batch_no` already exists).
   - `best_before = made_on + shelf_life_days`.
4. **`costing.cost_per_pack(pack_size_id) -> CostBreakdown`**
   - Ingredients cost per batch = Σ(qty_per_batch × cost_per_unit) → ÷ `units_per_batch`.
   - Add packaging + fuel (gas) + labour from `cost_settings`.
   - `suggested_min_price = total × (1 + margin%)`, round up to the nearest rupee.
   - `profit_at_mrp = MRP − total` (negative = loss; the bot will warn).
5. **`shortfall.plan(order_id, reserve) -> ShortfallPlan`**
   - Per short line: `batches_needed = ceil(short_qty / units_per_batch)`.
   - Ingredient totals = batches_needed × qty_per_batch, summed across lines (same ingredient → add up).
   - `ready_by = today + 1 day`.
   - `delay_message_draft`: polite, short, names the items and the new date. Example: *"Namaste Ramesh ji, 10 packs of Rice Chakli will be ready by 28 Nov instead of 27 Nov. Sorry for the delay. — Lakshmi Home Foods"*
6. **`fssai.check(seller_id) -> FssaiCheck`** (rules in `data/fssai_rules.json`)
   - Has a number? Exactly 14 digits?
   - Type needed from `annual_turnover_paise` (≤ ₹12 lakh basic, ≤ ₹20 crore state, else central). Type held must be ≥ needed.
   - Not expired; warn if < 60 days left.
   - `ok_to_label` only if all pass. `missing` = plain-language list ("Your registration expired on 31 Mar 2026"). `guidance` = what to do, with FoSCoS and PMFME links.
   - **Check the turnover limits on fssai.gov.in before the demo.**
7. **`nutrition.estimate(product_id) -> NutritionPer100g`**
   - For each ingredient: convert qty to grams (kg×1000, l≈1000 g for oils is fine as an estimate), × reference values ÷ 100.
   - Sum, ÷ `batch_yield_g` × 100 → per 100 g. Salt contributes sodium (salt × 0.39 × 1000 mg/g).
   - Save to `products.nutrition_json`, keep `nutrition_is_estimate = 1`.
   - **Fill `data/nutrition_reference.json` from IFCT 2017 (NIN)** — never use AI-generated numbers. If a key is missing, raise an error listing it.
8. **`seed.py`** — keep demo data working for everyone; add a second seller with an **expired** FSSAI for the demo.

## Your branch
```cmd
git checkout -b tools
git push -u origin tools
```
Work on `tools` for every task below. When a task's "Done when" passes, merge it into `main` (GIT_WORKFLOW Part B step 3).

## Day-by-day
| Day | Task | Done when |
|---|---|---|
| 1 | Seed data runs; `stock.reserve` + `release` + `current_stock` | Tests pass for: full cover, partial (short), skip expired, multi-item, oldest first |
| 2 | `batches.create_batch`, `costing.cost_per_pack`, `fssai.check` | Tests pass, incl. MRP below cost and expired FSSAI |
| 3 | `shortfall.plan` + delay draft, `nutrition.estimate`; fill IFCT values for seed ingredients | Mango pickle shows a nutrition panel |
| 4 | Edge cases: same-day batch numbering, re-reserve after new stock, expiry on delivery date | All tests green |
| 5 | Full demo run with team | Demo script works start to finish |

## Tests I must write (`backend/tests/test_tools.py`)
Use a temp database (see `test_seed_loads` in `test_contracts.py` for how). At minimum:
- Reserve 24 when batches have 8 + 30 → takes 8 from the oldest, 16 from the next.
- Reserve more than available → correct `short_qty`.
- Expired batch is skipped.
- Release returns jars.
- Two batches same product, same day → `-01`, `-02`.
- Cost maths matches a hand calculation.
- FSSAI: 13 digits, expired, basic registration with ₹50 lakh turnover → not ok.

## Don'ts
- No AI calls in tools. No WhatsApp calls. Just data in, model out.
- Don't change `schema.sql` without telling the team (everyone's code depends on it).
