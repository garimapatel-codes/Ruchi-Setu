# Demo files (mock, not real)

| File | What it is |
|---|---|
| `lakshmi-cert-valid.png` | Mock FSSAI registration for the demo seller, valid till 31-03-2027 → "FSSAI verified ✓" |
| `lakshmi-cert-expired.png` | Same, but expired on 31-03-2026 → label stays locked |

Both are marked "SAMPLE – FOR DEMO ONLY" and were made for the Ruchi-Setu hackathon demo.
They are not issued by FSSAI. Number 21225017000421 is made up and matches the demo seller in `backend/app/db/seed.py`.

Demo website login: `lakshmi@example.com` / `demo1234`.

Try the certificate reader from `backend/`:
```
python try_certificate.py ..\data\demo\lakshmi-cert-valid.png
```
