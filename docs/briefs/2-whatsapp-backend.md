# Brief: WhatsApp & backend — ____________ (your name)

> **How to use:** paste this file + `AGENTS.md` + `CONTRACTS.md` + `docs/GIT_WORKFLOW.md` into your AI at the start of every chat.
> First time? Do **Part A** of `docs/GIT_WORKFLOW.md` (one-time setup). Your branch is `whatsapp`. Daily, follow **Part B** (save to your branch → pull main → merge into main when it works).

## Who I am and what I own
I am on team GulabJamun, building **Ruchi-Setu** (WhatsApp assistant for home food makers).
I own **only**:
- `backend/app/whatsapp/` — receiving and sending WhatsApp messages
- `backend/app/main.py` and `backend/app/api/` — the FastAPI app, webhook, and website API routes

I never edit agents, orchestrator, tools, labels or the shared models. I call them through their public functions.

## What my code must do
1. **Meta setup (start on day 1, it takes time)**
   - Create a Meta developer app → add WhatsApp → get the **test number**, `WHATSAPP_PHONE_NUMBER_ID` and a token.
   - Add all four team members' phones as verified recipients.
   - Run locally, expose with **ngrok**, set webhook URL `https://<ngrok>/webhook` and `WHATSAPP_VERIFY_TOKEN`. Subscribe to `messages`.
2. **`parse_webhook(payload) -> list[InboundMessage]`**
   - Handle: `text`, `image` (certificate photo → `media_id`), `contacts` (forwarded contact card → `contact_name`, `contact_phone` digits only), `interactive` button replies (→ `button_payload`).
   - Ignore status updates (delivered/read) — return nothing for them.
   - Audio: return `kind=audio` with `text=None` for now (voice is phase 2).
3. **`send(msg: OutboundMessage)`**
   - `text` → plain message.
   - `buttons` → interactive reply buttons (max 3, title ≤ 20 chars; trim if longer).
   - `document` → upload the PDF to `/media`, then send it with `caption`.
   - Log every in/out message to the `messages` table.
4. **`download_media(media_id) -> bytes`** — two calls: get URL, then download with the token.
5. **`main.py` webhook**
   - `GET /webhook` already verifies. `POST /webhook` must return 200 fast: parse → `handle_message` → `send` each reply.
   - Don't process the same WhatsApp message id twice (Meta retries) — keep a small seen-ids set/table.
6. **Website API routes** — build every route in CONTRACTS.md §8.
   - Form posts turn into an `InboundMessage(channel="web")` or call tools directly, same as WhatsApp, so behaviour never differs.
   - `POST /api/seller/certificate` uses `UploadFile` (python-multipart).
   - Allow CORS from `http://localhost:5173` (Vite dev server).
   - `GET /p/{batch_no}` → simple HTML page: product, ingredients, maker, FSSAI number, batch dates, story note.

## Your branch
```cmd
git checkout -b whatsapp
git push -u origin whatsapp
```
Work on `whatsapp` for every task below. When a task's "Done when" passes, merge it into `main` (GIT_WORKFLOW Part B step 3).

## Day-by-day
| Day | Task | Done when |
|---|---|---|
| 1 | Meta app + test number + ngrok + webhook verified + **echo bot** | Message the test number, it replies with the same text |
| 2 | `send` with buttons + PDF documents; contact cards; image download | Can send a sample PDF with APPROVE/REDO buttons to a phone |
| 3 | Website API routes (§8) using the seed data | Dashboard person can fetch `/api/orders`, `/api/stock` |
| 4 | Buyer messages after APPROVE / SEND; duplicate-message guard; `/p/{batch_no}` page | Buyer phone receives label + note |
| 5 | Full demo run with team | Demo script works start to finish |

## Tests I must write (`backend/tests/test_whatsapp.py`, `test_api.py`)
- Saved sample webhook JSONs (text, image, contacts, button, status update) → correct `InboundMessage`s. Store them in `data/sample_webhooks/`.
- `send` builds the right JSON body (mock `httpx`, no real calls in tests).
- Each API route returns data matching the models (use FastAPI `TestClient` + seed data).

## Gotchas
- The test token **expires** after about a day — regenerate it, or create a system-user token.
- Test numbers can only message verified recipients.
- ngrok URL changes every restart on the free plan — update the webhook in Meta each time (or use a fixed ngrok domain).
- Phone numbers: store digits only, no `+`.
- Never commit `.env`.

## Don'ts
- Don't put business logic (stock, labels, prices) in the webhook. That's the orchestrator's job.
- Don't add new libraries — use `httpx` for Meta and Groq.
