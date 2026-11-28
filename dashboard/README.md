# Dashboard / website (owner: Labels & dashboard)

Create the app here with: `npm create vite@latest . -- --template react`

Five pages (see CONTRACTS.md §8):
1. **Setup** — seller profile, yearly turnover, FSSAI status card (✓ or what's missing + FoSCoS/PMFME links), certificate upload.
2. **Products** — add/edit product, pack sizes with MRP, cost per jar vs MRP, nutrition per 100 g with an "estimate" badge.
3. **Stock** — batches oldest first with best-before, add-batch form.
4. **Orders** — sorted by delivery date, status colours, typed-order form (fields or free text), confirm/approve buttons, label PDF links.
5. **Batch lookup** — search a batch number → which orders and buyers got it.

Until the backend API is ready, load `../data/sample_api/*.json` (same shapes as the real API).
Run `npx prettier --write .` before every PR.
