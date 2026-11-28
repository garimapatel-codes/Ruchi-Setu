# Git workflow — how every change gets into Ruchi-Setu

> **For AI assistants:** follow this file exactly when helping a teammate with git.
> Commands are for **Windows Command Prompt / VS Code terminal**. Run them one line at a time.
> Never add `#` comments to the end of a command — Windows treats `#` as part of the command.
> **Never** suggest `git push --force`, `git reset --hard`, or committing directly to `main`.

`main` is protected: nobody can push to it directly. Every change goes **branch → pull request → review → merge**.

---

## Part A — One-time setup (do this once on your laptop)

**1. Tell git who you are** (use the same email as your GitHub account):
```cmd
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

**2. Accept the invite.** Garima adds you as a collaborator — accept it from your email or github.com/notifications.

**3. Download the repo:**
```cmd
cd %USERPROFILE%\Documents
git clone https://github.com/garimapatel-codes/Ruchi-Setu.git
cd Ruchi-Setu
```

**4. Set up Python:**
```cmd
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy ..\.env.example .env
python -m app.db.seed
pytest
```
You should see `7 passed` (or more). If yes, you're ready.

**5. Open the folder in VS Code:** File → Open Folder → `Ruchi-Setu`.

> Every time you open a new terminal, activate Python again first:
> `cd backend` then `.venv\Scripts\activate`

---

## Part B — Every task, every time (the daily loop)

### Step 1. Start from the latest `main`
```cmd
git checkout main
git pull
```

### Step 2. Make a new branch for your task
Branch name = `<your-area>/<short-task>`, lowercase, dashes, no spaces.

| Area | Example branch names |
|---|---|
| AI & agents | `agents/intake`, `agents/orchestrator-orders` |
| WhatsApp & backend | `whatsapp/echo-bot`, `api/orders-route` |
| Data & tools | `tools/fifo-reserve`, `tools/costing` |
| Labels & website | `labels/pdf`, `dashboard/orders-page` |

```cmd
git checkout -b tools/fifo-reserve
```
Check you're on it: `git branch` (your branch has a `*` next to it).

**One branch = one task.** Small is good. Aim to finish and merge within a day.

### Step 3. Write code — only in your own folder
See `AGENTS.md` → *Folder ownership*. If you need a change in someone else's folder or in
`models.py` / `CONTRACTS.md` / `schema.sql`, ask in the team group instead.

### Step 4. Check before you save to git
From the `backend` folder, with Python activated:
```cmd
ruff format .
ruff check .
pytest
```
All three must pass. Fix anything red before continuing.

### Step 5. Save your work (commit)
```cmd
cd ..
git status
git add .
git commit -m "tools: reserve stock oldest batch first"
```
- Look at `git status` first. If you see `.env`, a `.db` file, or `.venv`, **stop** — those must never be committed (they should already be ignored).
- Commit message = `<area>: <what you did>` in plain words.
- Commit as often as you like on your branch.

### Step 6. Send your branch to GitHub
First time for this branch:
```cmd
git push -u origin tools/fifo-reserve
```
After that, just: `git push`

### Step 7. Open a pull request (PR)
1. Go to github.com/garimapatel-codes/Ruchi-Setu — a yellow bar says *"tools/fifo-reserve had recent pushes"* → click **Compare & pull request**.
2. Base: `main` ← compare: your branch.
3. Fill in the template: what changed, how to test, which CONTRACTS.md section.
4. Click **Create pull request**.
5. Wait for the green ✓ on **checks** (automatic tests). If red ✗, click *Details*, fix it on your branch, commit, push again — the PR updates itself.

### Step 8. Review and merge
- **Garima** reviews and approves everyone's PRs (usually every evening).
- **Garima's own PRs** are approved by any teammate.
- After approval + green checks → **Squash and merge** → **Delete branch**.

### Step 9. Clean up and start the next task
```cmd
git checkout main
git pull
git branch -d tools/fifo-reserve
```
Then go back to **Step 2** for your next task.

---

## Part C — Keeping your branch up to date

If your PR says *"This branch is out-of-date with the base branch"*, or a teammate merged something you need:
```cmd
git checkout main
git pull
git checkout tools/fifo-reserve
git merge main
```
Run the tests again, then `git push`.

### If git says CONFLICT
1. VS Code highlights the conflicting files (Source Control panel, marked **C**).
2. Open each one — choose **Accept Current**, **Accept Incoming**, or **Accept Both**, then delete any leftover `<<<<<<<`, `=======`, `>>>>>>>` lines.
3. If the conflict is in **someone else's folder or a shared file**, don't guess — accept theirs (incoming) and ask them.
4. Then:
```cmd
git add .
git commit --no-edit
git push
```

---

## Part D — Common problems and fixes

| Problem | Fix |
|---|---|
| `! [rejected] ... (fetch first)` when pushing | Someone pushed to your branch. `git pull` then `git push` |
| `protected branch` / can't push to main | You're on `main`. Make a branch: `git checkout -b <area>/<task>` then `git push -u origin <area>/<task>` |
| I made changes on `main` by mistake (not committed yet) | `git checkout -b <area>/<task>` — your changes move to the new branch |
| I committed on `main` by mistake (not pushed) | `git branch <area>/<task>` then `git checkout <area>/<task>` and open a PR from it. Then ask Garima before touching `main` again |
| `pytest: command not found` / `No module named fastapi` | Python isn't activated: `cd backend` then `.venv\Scripts\activate` |
| `ERROR: file or directory not found: #` | You copied a `#` comment into the command. Run the command without it |
| Yellow `LF will be replaced by CRLF` warnings | Harmless. Ignore |
| Tests pass on my laptop, red on GitHub | Run `ruff format .` and commit again — usually just formatting |
| I committed `.env` by accident | Tell Garima immediately. Change the leaked keys. Do **not** try to rewrite history yourself |
| I don't know what state I'm in | `git status` and `git branch` — paste the output to your AI or the team group |

---

## Part E — Rules for everyone (and every AI)

1. Never work on `main`. Always a branch.
2. Pull `main` before starting a new branch.
3. Only edit files in your own folder.
4. Run `ruff format . && ruff check . && pytest` (from `backend`) before every push.
5. Never commit `.env`, `.db`, `.venv`, or `node_modules`.
6. Never use `git push --force`, `git reset --hard`, or `git rebase` on shared branches.
7. Small PRs, merged daily. Stuck for more than an hour? Tell the group.
