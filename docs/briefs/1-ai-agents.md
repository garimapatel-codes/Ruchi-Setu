# Brief: AI & agents — Garima (team lead)

> **How to use:** paste this file + `AGENTS.md` + `CONTRACTS.md` + `docs/GIT_WORKFLOW.md` into your AI at the start of every chat.
> First time? Do **Part A** of `docs/GIT_WORKFLOW.md` (one-time setup). Your branch is `agents`. Daily, follow **Part B** (save to your branch → pull main → merge into main when it works).

## Who I am and what I own
I am Garima, team lead of GulabJamun, building **Ruchi-Setu** (WhatsApp assistant for home food makers).
I own **only** these folders:
- `backend/app/agents/` — the AI agents
- `backend/app/orchestrator/` — the rules that decide what happens next

I also edit the shared files `backend/app/models.py`, `CONTRACTS.md`, `AGENTS.md` — but only after the team agrees.

## What my code must do
1. **Intake agent** — `run_intake(text, products, today) -> IntakeResult`
   - Reads a seller's message and returns **either** an order (one or more items) **or** stock-in ("made 30 jars mango today").
   - Matches product names to `ProductRef` list; picks pack size; resolves "Friday"/"tomorrow" from `today`.
   - Extracts buyer name + phone (digits only, add `91` if 10 digits).
   - Anything unclear → `None` + listed in `missing_fields`. Never invent.
2. **Setup agent** — `run_setup(text) -> SetupResult`
   - Turns a recipe message into ingredients (with qty per batch, unit, cost), pack sizes (with MRP), allergens, storage, batch yield.
   - **Never guesses shelf life** → if not stated, `missing_fields: ["shelf_life_days"]`.
   - Sets `nutrition_key` per ingredient to the matching key in `data/nutrition_reference.json` (snake_case names). Never writes nutrition numbers.
3. **Certificate reader** — `read_certificate(image: bytes) -> CertificateRead`
   - Groq vision model over `httpx`. Reads 14-digit FSSAI number, business name, address, type, valid-until.
   - Return a `confidence`; the orchestrator asks the seller to type the number if < 0.8.
4. **Story writer** — `run_story(product) -> StoryResult` (can hand this to the website person later)
   - ≤ 400 characters, warm, honest, only facts from the product (no health claims).
5. **Orchestrator** — `handle_message(msg) -> list[OutboundMessage]`
   - Plain Python rules, **no AI**. Follow the state tables in CONTRACTS.md §5a (onboarding), §5b (orders), §5c (stock-in) exactly.
   - Stores state in the `conversation_state` table.
   - All bot text comes from `orchestrator/replies.py` (so Hindi is easy later).
   - Calls tools/labels only through their public functions.

## How to call Lyzr
- `agents/lyzr_client.py` → `call_agent(agent_id, message, session_id)` returns raw text.
- Agent IDs and API key from `.env`: `LYZR_API_KEY`, `LYZR_INTAKE_AGENT_ID`, `LYZR_SETUP_AGENT_ID`, `LYZR_STORY_AGENT_ID`.
- In each Lyzr agent's system prompt: paste the JSON schema of its output model and the rules above; ask for **JSON only, no markdown**.
- Parse with `IntakeResult.model_validate_json(raw)`. If parsing fails: strip code fences, retry once, then return `intent="not_an_order"` with `missing_fields=["unreadable"]`.

## Your branch
```cmd
git checkout -b agents
git push -u origin agents
```
Work on `agents` for every task below. When a task's "Done when" passes, merge it into `main` (GIT_WORKFLOW Part B step 3).

## Day-by-day
| Day | Task | Done when |
|---|---|---|
| 1 | Intake agent (orders + stock-in, multi-item) | Matches `data/sample_agent_outputs/intake.json` and `add_stock.json` on 10 test messages |
| 2 | Orchestrator orders flow (§5b): summary → YES/NO → reserve → labels/shortfall → APPROVE | Runs end-to-end with fake tool stubs |
| 3 | Setup agent + certificate reader + onboarding flow (§5a) incl. price check | New seller can onboard on WhatsApp |
| 4 | Stock-in flow (§5c), story writer, edge cases (missing fields, REDO, cancelled) | All §5 rows covered |
| 5 | Full demo run with team | Demo script in README works start to finish |

Every evening: check everyone has merged into `main`, then `git pull origin main` and run the full flow.

## Tests I must write (`backend/tests/test_agents.py`, `test_orchestrator.py`)
- 10+ sample messages → expected `IntakeResult` (use a fake `call_agent` returning saved JSON, so tests don't need internet).
- Orchestrator: each state-table row = one test (fake tools return fixed models).

## Test messages to try
- "Ramesh Stores 9900000002 wants 24 mango pickle 200g and 10 chakli by Friday"
- "kirana mart needs 15 chakli tomorrow" (no phone → must ask)
- "made 30 jars mango 200g today"
- "send 5 big jars lemon pickle to Asha 9845012345 on 2 Dec at ₹240 each"
- "hello" (not an order)

## Don'ts
- Don't let an agent touch the database or call tools.
- Don't use AI inside the orchestrator.
- Don't change models/contracts without telling the team first.
