# Ruchi-Setu

WhatsApp assistant that helps home food makers sell beyond their town: proper FSSAI labels, batch records and real costing.
Tech4Bharat · GAVS Hackathon 2026 · PS 6.3 · Team GulabJamun.

**Before writing any code, read [AGENTS.md](AGENTS.md) and [CONTRACTS.md](CONTRACTS.md).**

**New here?** Follow [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md): Part A once, then Part B daily. One branch per person, no pull requests.

**Your brief** (paste it + AGENTS.md + CONTRACTS.md + GIT_WORKFLOW.md into your AI at the start of every chat):
[AI & agents](docs/briefs/1-ai-agents.md) · [WhatsApp & backend](docs/briefs/2-whatsapp-backend.md) · [Data & tools](docs/briefs/3-data-tools.md) · [Labels & website](docs/briefs/4-labels-website.md)

## Team and ownership
| Role | Person | Folder |
|---|---|---|
| AI & agents (+ team lead) | Garima Patel | `backend/app/agents/`, `backend/app/orchestrator/` |
| WhatsApp & backend | _name_ | `backend/app/whatsapp/`, `backend/app/main.py`, `backend/app/api/` |
| Data & tools | _name_ | `backend/app/db/`, `backend/app/tools/` |
| Labels & dashboard | _name_ | `backend/app/labels/`, `dashboard/` |
| Shared contracts (lead only) | Garima Patel | `models.py`, `CONTRACTS.md`, `AGENTS.md` |

## Run it
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env        # fill in your keys
python -m app.db.seed          # demo data
uvicorn app.main:app --reload  # http://localhost:8000/health
pytest                         # should pass
```
To connect WhatsApp locally, expose port 8000 with ngrok and paste `https://<ngrok>/webhook` into the Meta app.

## Scope
- **Now:** English text on WhatsApp + website. Everything on the slides: FSSAI check, products with MRP and cost per jar, nutrition, stock-in, multi-item orders, oldest-jars-first, shortfall + delay message, FSSAI labels with QR, buyer message, dashboard and setup forms.
- **Phase 2:** voice notes, Hindi. (Already designed for — see CONTRACTS.md §9.)
- **Later:** real deployment — see [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Build order
| Day | AI & agents | WhatsApp & backend | Data & tools | Labels & dashboard |
|---|---|---|---|---|
| 1 | Intake agent (orders + stock-in, multi-item) returns `IntakeResult` | Meta app, test number, webhook verified, echo bot | Seed data, `stock.reserve` (oldest first, per item) + tests | Label PDF from seed data (all FSSAI fields) |
| 2 | Orchestrator: orders flow (§5b) incl. buyer phone + contact card | `send` with buttons + PDFs, contact cards, image download | `batches.create_batch`, `costing` (cost vs MRP), `fssai.check` | Website: Orders + Stock pages from sample JSON |
| 3 | Setup agent + certificate reader, onboarding flow (§5a) | API routes for website forms (§8) | `shortfall.plan` + delay draft, `nutrition.estimate` (fill IFCT values) | Nutrition panel on label (bold sugar/salt/sat fat), QR → `/p/{batch_no}` |
| 4 | Stock-in flow (§5c), story writer, edge cases | Buyer messages after APPROVE / SEND | Expiry checks, retry short orders after new batch | Website: Setup, Products, Batch lookup pages on the real API |
| 5 | **Everyone:** end-to-end demo run, fix bugs, record demo video |

## Demo script
1. **Onboarding:** seller sends FSSAI certificate photo → "FSSAI verified ✓" (show a second seller with an expired one → what's missing + FoSCoS link).
2. **Product:** sends recipe → bot asks shelf life → shows cost ₹/jar vs MRP → **PRICE_OK**.
3. **Order:** forwards *"Ramesh Stores 9900000002 wants 24 mango pickle 200g and 10 chakli by Friday"* → summary → **YES**.
4. Labels arrive (oldest batches first, nutrition panel, QR) → **APPROVE** → buyer's phone gets label + ingredient note.
5. **Short order:** 40 chakli → shortfall plan + delay message draft → **SEND**.
6. **Stock-in:** *"made 30 chakli today"* → **STOCK_OK** → short order now covered.
7. **Website:** dashboard shows orders by date, live stock, batch lookup; place a typed order from the form.
