# Ruchi-Setu website tests (Selenium)

91 browser tests that click through the whole website the way a seller would:
home page, register, login and password recovery, the login guard, dashboard,
profile, products and costing, stock, orders, labels (preview, approve, PDF
download), delivery, cancelling, low-stock levels and alerts, the assistant, and the
public QR page.

## Setup (once)

```
cd e2e
python -m venv .venv
.venv\Scripts\activate          (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

You need Google Chrome installed. Selenium downloads the matching driver by itself.

## Test the live site

```
set E2E_BASE_URL=https://ruchi-setu.onrender.com
set E2E_API_URL=https://ruchi-setu-api.onrender.com
pytest
```

(Mac/Linux: `export` instead of `set`.) The first test waits up to 3 minutes
for the free server to wake up.

## Test on your laptop

Start the backend (`uvicorn app.main:app --reload` in `backend`) and the website
(`npm run dev` in `dashboard`), then just run `pytest` in `e2e`.

## Useful options

| Command | What it does |
| --- | --- |
| `pytest -m "not ai and not voice"` | Skip tests that need the AI keys (assistant, certificate photo, voice) |
| `pytest test_07_orders_and_labels.py` | Run one page's tests |
| `pytest -x` | Stop at the first failure |
| `set E2E_HEADLESS=0` | Watch Chrome while the tests run |

When a test fails, a screenshot of that moment is saved in `e2e/screenshots/`.

The tests add real data (a product, a batch, orders, a test seller account).
On the free Render plan that data disappears when the server restarts and the
demo data loads again.
