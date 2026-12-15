# Ruchi-Setu

WhatsApp assistant that helps home food makers sell beyond their town: proper FSSAI labels, batch records and real costing.

**Before writing any code, read [AGENTS.md](AGENTS.md) and [CONTRACTS.md](CONTRACTS.md).**

**New here?** Follow [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md): Part A once, then Part B daily. One branch per person, no pull requests.

**Your brief** (paste it + AGENTS.md + CONTRACTS.md + GIT_WORKFLOW.md into your AI at the start of every chat):
[AI & agents](docs/briefs/1-ai-agents.md) · [WhatsApp & backend](docs/briefs/2-whatsapp-backend.md) · [Data & tools](docs/briefs/3-data-tools.md) · [Labels & website](docs/briefs/4-labels-website.md)

## Team and ownership
| Role | Person | Folder |
|---|---|---|
| AI & agents (+ team lead) | Garima Patel | `backend/app/agents/`, `backend/app/orchestrator/` |
| WhatsApp & backend | Abdul Razaq Ramdurg | `backend/app/whatsapp/`, `backend/app/main.py`, `backend/app/api/` |
| Data & tools | Ramya N Kudalkar | `backend/app/db/`, `backend/app/tools/` |
| Labels & dashboard | Padmavati | `backend/app/labels/`, `dashboard/` |
| Shared contracts (lead only) | Garima Patel | `models.py`, `CONTRACTS.md`, `AGENTS.md` |

## Run it
Two terminals. Windows commands shown; on Mac/Linux use `source .venv/bin/activate` and `cp`.

**1. Backend** (http://127.0.0.1:8000, API list at http://127.0.0.1:8000/docs)
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate           # do this in EVERY new terminal: the prompt shows (.venv)
pip install -r requirements.txt
copy ..\.env.example .env         # then fill in JWT_SECRET, GROQ_API_KEY, LYZR_* (and WHATSAPP_* if used)
python -m app.db.seed             # demo data (wipes the demo database)
pytest                            # all tests should pass
uvicorn app.main:app --reload
```

**2. Website** (http://localhost:5173)
```bash
cd dashboard
npm install
npm run dev
```
Log in as **lakshmi@example.com / demo1234**. To point the website at another backend, set `VITE_API_URL` in `dashboard/.env`.

**WhatsApp (optional):** expose port 8000 with ngrok, paste `https://<ngrok>/webhook` into the Meta app, subscribe to **messages**, and add the demo phones to the test number's allowed list.

**Forgot password:** the reset link is sent to the seller's WhatsApp and is always printed in the backend terminal (look for "Password reset link").

## What works where
The chat bot is the same on WhatsApp and Telegram.

| Feature | WhatsApp / Telegram | Website |
|---|---|---|
| FSSAI certificate photo → checked status | ✅ | ✅ Profile |
| Add product (recipe → questions → price check) | ✅ "add product" | ✅ Products form / Assistant |
| Ingredient prices, pack costs, MRP → cost per pack and minimum price | ✅ | ✅ Products → Set Costing |
| Nutrition from IFCT 2017 (or seller's lab report), allergens | ✅ | ✅ Products → Review / Edit |
| Stock-in ("made 30 jars today"), stock corrections | ✅ | ✅ Stock |
| Orders → oldest jars first → shortfall plan or labels | ✅ | ✅ Orders / Assistant |
| FSSAI label PDF with QR → approve / redo | ✅ | ✅ Orders, Labels |
| Mark delivered, cancel | — | ✅ Orders |
| Voice notes (English) | ✅ | ✅ Assistant 🎤 |
| Public batch page from the QR (no buyer details) | `/p/<batch>` | `/batch/<batch>` (seller view) |

**Telegram.** Create a bot with @BotFather and set `TELEGRAM_BOT_TOKEN`; the
backend registers its webhook (`/telegram/webhook`) on start-up when
`PUBLIC_BASE_URL` is https. The first time a seller opens the bot they tap
"Share my phone number", which links the chat to the seller with that number.
A bot can't message people who never opened it, so labels and notes meant for
a buyer go to the seller with "please forward". `/unlink` disconnects a chat.

## Scope
- **Now:** English text and voice notes on WhatsApp + website. Everything on the slides: FSSAI check, products with MRP and cost per jar, nutrition, stock-in, multi-item orders, oldest-jars-first, shortfall + delay message, FSSAI labels with QR, buyer message, dashboard and setup forms.
- **Phase 2:** Hindi. (Already designed for — see CONTRACTS.md §9.)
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
