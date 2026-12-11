# Git workflow — simple version

> **For AI assistants:** follow this file exactly when helping a teammate with git.
> Commands are for **Windows Command Prompt / VS Code terminal**. Run them one line at a time.
> Never add `#` comments to the end of a command — Windows treats `#` as part of the command.
> **Never** suggest `git push --force`, `git reset --hard` or `git rebase`. No pull requests are needed.

**The idea:** each person has **one branch** for the whole hackathon. You save to your branch as often as you like.
When something of yours works, you put it into `main`. `main` = everyone's work together.

| Person's area | Your branch | Your folder(s) |
|---|---|---|
| AI & agents | `agents` | `backend/app/agents/`, `backend/app/orchestrator/` |
| WhatsApp & backend | `whatsapp` | `backend/app/whatsapp/`, `backend/app/api/`, `main.py` |
| Data & tools | `tools` | `backend/app/tools/`, `backend/app/db/`, `data/` |
| Labels & website | `labels` | `backend/app/labels/`, `dashboard/` |

---

## Part A — One-time setup

**1. Tell git who you are** (same email as your GitHub account):
```cmd
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

**2. Accept the invite** from your email or github.com/notifications.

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
cd ..
```
You should see `7 passed` (or more).

**5. Make your branch** (use your branch name from the table):
```cmd
git checkout -b tools
git push -u origin tools
```

> Every new terminal: `cd backend` then `.venv\Scripts\activate` before running Python.

---

## Part B — Daily work

### 1. Save your work to your branch (any time, as often as you like)
From the `Ruchi-Setu` folder:
```cmd
git add .
git commit -m "tools: reserve stock oldest batch first"
git push
```
Before `git add .`, run `git status`. If you see `.env`, a `.db` file or `.venv` — **stop**, don't commit those.

### 2. Get everyone else's work (start of every day)
While on your own branch:
```cmd
git pull --no-edit origin main
```
Now your laptop has the whole app — everyone's merged parts plus yours. Run it and test it together.

### 3. Put your work into `main` (when a piece works)
First, from `backend`: `ruff format .` then `ruff check .` then `pytest` — all must pass.
Then from the `Ruchi-Setu` folder:
```cmd
git checkout main
git pull
git merge tools
git push
git checkout tools
```
(Replace `tools` with your branch name.) Tell the group: "merged my stock tool into main".

That's it. No pull requests, no approvals.

---

## Part C — If git says CONFLICT

This only happens if two people changed the same file. Since everyone has their own folder, it should be rare.
1. VS Code shows the file with a **C** in the Source Control panel.
2. Open it. Click **Accept Both** or **Accept Incoming** (theirs) — if it's not your folder, always keep theirs.
3. Delete any leftover `<<<<<<<`, `=======`, `>>>>>>>` lines.
4. Then:
```cmd
git add .
git commit --no-edit
git push
```
Not sure? Stop and ask the group before pushing.

---

## Part D — Common problems

| Problem | Fix |
|---|---|
| `! [rejected] ... (fetch first)` when pushing | Someone pushed first. `git pull` then `git push` |
| Terminal shows a screen with `MERGE_MSG` and `-- INSERT --` (Vim) | Press **Esc**, type `:wq`, press **Enter** (or Esc then `ZZ`). Next time use `git pull --no-edit origin main` |
| I don't know which branch I'm on | `git branch` — the one with `*` is yours right now |
| I was working on `main` by mistake | Not committed yet: `git checkout tools` (your changes come with you) |
| `pytest: command not found` / `No module named fastapi` | `cd backend` then `.venv\Scripts\activate` |
| `ERROR: file or directory not found: #` | You copied a `#` comment. Run the command without it |
| `LF will be replaced by CRLF` warnings | Harmless. Ignore |
| Red ✗ on GitHub after merging | Run `ruff format .`, commit, merge again — usually just formatting |
| I committed `.env` by accident | Tell Garima immediately and change the keys |
| Totally confused | Paste the output of `git status` to your AI or the group |

---

## Part E — Rules

1. Work on your own branch. Go to `main` only to merge (Part B step 3).
2. Only edit files in your own folder. Shared files (`models.py`, `CONTRACTS.md`, `schema.sql`) — ask the group first.
3. Tests must pass before you merge into `main`.
4. Never commit `.env`, `.db`, `.venv` or `node_modules`.
5. Never use `--force`, `reset --hard` or `rebase`.
6. Merge into `main` at least once a day so others can see your work.
