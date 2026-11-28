# Going from demo to a real deployment

The demo runs on a laptop with ngrok. That's fine for judging, but a real seller would need the
bot to answer 24×7. Here's what changes. Check current prices and rules on each provider's site
before deciding — these change often.

## 1. Where the code runs
| Demo | Real |
|---|---|
| Laptop + ngrok tunnel | A small always-on server with a fixed HTTPS address |

Options, cheapest effort first:
- **Render / Railway / Fly.io** — push the repo, they run it. Easiest. Free tiers often "sleep", which breaks WhatsApp webhooks, so expect to pay for the smallest always-on plan.
- **A small VPS** (AWS Lightsail, DigitalOcean, Hetzner, etc.) — more setup (nginx, HTTPS via Let's Encrypt, systemd), more control.
- Pick an India region if available, for speed and data-residency comfort.

## 2. Database and files
- **SQLite works** for one server and dozens of sellers. Turn on daily backups.
- Move to **PostgreSQL** (managed: Supabase, Neon, RDS) when you run more than one server or need safe concurrent writes. Our SQL is plain, so the switch is small.
- Label PDFs and certificate photos go to **object storage** (S3, Cloudflare R2, Supabase Storage), not the server disk.

## 3. WhatsApp: the biggest change
| Demo | Real |
|---|---|
| Meta test number, only a few verified phones | Your own phone number registered on the WhatsApp Business Platform |
| Temporary access token (expires) | Permanent system-user token |
| Free | Paid per message for some message types |

Steps:
1. **Meta Business verification** (business documents) and a **display name** approval ("Ruchi-Setu").
2. A dedicated phone number not already used on the normal WhatsApp app.
3. **Message templates.** The bot can reply freely to a seller within 24 hours of the seller's last message. Messages **we start** — the buyer's label message, delay notices, expiry reminders — need **pre-approved templates**. Our `OutboundMessage.is_business_initiated` flag marks these.
4. **Costs.** Meta charges for template messages (marketing / utility / authentication categories); service replies inside the 24-hour window are generally free. Check Meta's current pricing page for India.
5. Alternatively use a **BSP** (Business Solution Provider, e.g. Gupshup, Interakt, AiSensy, Twilio) — they handle setup and templates for a fee.

One WhatsApp number serves **all sellers** — each seller is identified by their own phone number, which our database already does.

## 4. AI costs
- Intake: ~1 Lyzr call per order. Setup + story: once per product. Certificate: once per seller.
- Set a monthly budget alert on Lyzr and Groq. Cache story notes (already designed in).

## 5. Security and privacy
- Secrets in the host's secret manager, never in the repo.
- Verify Meta's webhook signature (`X-Hub-Signature-256`) on every POST.
- Login for the dashboard (one account per seller); today it is open.
- India's **DPDP Act 2023** applies: tell sellers and buyers what you store (names, phone numbers, certificate), why, and let them delete it. Keep certificate photos private.
- Rate-limit the webhook and the public `/p/{batch_no}` page.

## 6. Running it day to day
- Health check + uptime monitor (e.g. UptimeRobot) on `/health`.
- Error alerts (e.g. Sentry free tier) so a crash at 9 pm doesn't go unnoticed.
- Logs kept for 30 days.
- A staging copy with the test number for trying changes before they reach real sellers.

## 7. Rough order to do it in
1. Deploy backend to an always-on host with HTTPS. Point the test number's webhook at it.
2. Add webhook signature check, dashboard login, backups.
3. Meta business verification + real number + templates for buyer messages.
4. Pilot with 3–5 real sellers (PMFME helpers / SHGs can help find them).
5. Move to Postgres + object storage when the pilot grows.
