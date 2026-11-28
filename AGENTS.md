# AGENTS.md — rules for every person and every AI working on Ruchi-Setu

> Paste this whole file (and CONTRACTS.md) at the start of every AI chat.
> If your AI tool reads repo files on its own, point it here first.

## What we are building
Ruchi-Setu is a WhatsApp assistant for home food makers (pickles, snacks, spices, millets).
A seller forwards an order on WhatsApp → we read it → reserve stock (oldest jars first) →
assign a batch number → make an FSSAI-compliant PDF label with a QR code → seller approves → buyer gets a WhatsApp message.

Hackathon: Tech4Bharat · GAVS Hackathon 2026 · PS 6.3 · Team GulabJamun.

**Scope now: English text only, on WhatsApp and the website. Voice notes and Hindi are phase 2 — don't build them yet, but don't block them either (all reply text lives in `orchestrator/replies.py`).**

## Golden rules (read these twice)
1. **CONTRACTS.md and `backend/app/models.py` are the law.** Use them. Never change them on your own.
   Need a change? Ask in the team group, the team lead edits the file, everyone pulls.
2. **Only edit your own folder.** If you need something from another folder, call its public function
   (listed in CONTRACTS.md). Do not rewrite another person's code. Do not copy it into your folder.
3. **No new libraries** without asking the team. The allowed list is below.
4. **Small pull requests, merged daily.** One feature per PR. The team lead reviews before merge.
5. **Fake it till it's ready.** If a part you depend on isn't built yet, use the fake data in `data/`
   or a stub that returns a valid model from `models.py`.
6. **The seller approves every label and every price.** Never send a label or price to a buyer without approval.
7. **No valid FSSAI number → no label.** `make_label` must refuse.
8. **We never guess shelf life.** Best-before always comes from the seller's own shelf-life value.
9. **MRP is fixed per pack size** and is what goes on the label. The seller may bill lower per order (`sale_price_paise`), never higher.
10. **Every buyer has a WhatsApp number.** If the order doesn't include one, ask for it before confirming.
11. **Nutrition values come only from `data/nutrition_reference.json`** (IFCT 2017). Never let an AI make up nutrition numbers. Label them "approximate" until a lab report replaces them.

## Tech stack (fixed — do not swap)
| Part | Choice |
|---|---|
| Language | Python 3.11 |
| Web framework | FastAPI + Uvicorn |
| Data models | Pydantic v2 (all in `backend/app/models.py`) |
| Database | SQLite through Python's built-in `sqlite3` (schema in `backend/app/db/schema.sql`) |
| AI agents | Lyzr Agent Studio, called over HTTP with `httpx` |
| Voice to text | Groq Whisper API |
| Messaging | WhatsApp Cloud API (Meta), called with `httpx` |
| Labels | `reportlab` for PDF, `qrcode` for QR |
| Dashboard | React + Vite (in `dashboard/`) |
| Formatting / lint | `ruff` (Python), `prettier` (dashboard) |
| Tests | `pytest` |

Allowed Python packages: fastapi, uvicorn, pydantic, httpx, python-dotenv, python-multipart, reportlab, qrcode, pillow, pytest, ruff.
Certificate photos are read with a Groq vision model over `httpx` (no extra library).

## Folder ownership
| Folder | Owner | What lives there |
|---|---|---|
| `backend/app/agents/` | AI & agents | Lyzr calls: intake, setup, story writer |
| `backend/app/orchestrator/` | AI & agents | Routing rules + conversation state |
| `backend/app/whatsapp/` | WhatsApp & backend | Webhook parsing, sending, voice download + Whisper |
| `backend/app/main.py`, `backend/app/api/` | WhatsApp & backend | FastAPI app, webhook route, dashboard API routes |
| `backend/app/db/` | Data & tools | schema.sql, connection helper, seed script |
| `backend/app/tools/` | Data & tools | stock, batches, costing, shortfall |
| `backend/app/labels/` | Labels & dashboard | PDF + QR label |
| `dashboard/` | Labels & dashboard | React dashboard |
| `backend/app/models.py`, `CONTRACTS.md`, `AGENTS.md` | Team lead only | Shared contracts |

Write your name next to your role in README.md.

## Code style
- Functions and variables: `snake_case`. Classes and models: `PascalCase`.
- Every public function has type hints and a one-line docstring.
- Return Pydantic models from `models.py`, never raw dicts, across folder boundaries.
- Money is stored as **integer paise** (₹45.50 → `4550`). Never floats for money.
- Dates are ISO strings `YYYY-MM-DD`; timestamps are ISO `YYYY-MM-DDTHH:MM:SS`.
- Phone numbers are stored in E.164 without `+` as WhatsApp sends them: `919876543210`.
- Secrets only in `.env` (never commit it). Read them with `os.getenv`.
- No print debugging left in merged code; use `logging`.

## Git workflow
**Follow [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md) step by step** — new branch, test, commit, push, pull request, merge.
Short version:
- `main` is protected. Never commit or push to it directly.
- `git checkout main` → `git pull` → `git checkout -b <area>/<task>` → code → test → commit → `git push -u origin <area>/<task>` → open PR.
- Before every push (from `backend/`): `ruff format .` then `ruff check .` then `pytest`. All must pass.
- AI assistants must never suggest `git push --force`, `git reset --hard`, or editing another person's folder.

## Prompt to give any AI before asking it to code
```
You are helping build Ruchi-Setu. Follow AGENTS.md, CONTRACTS.md and docs/GIT_WORKFLOW.md exactly.
I own the folder: <your folder>. Only write code inside it.
Use only the models in backend/app/models.py and the functions listed in CONTRACTS.md.
Do not add libraries outside the allowed list. Do not change contracts.
Task: <your task>
```
