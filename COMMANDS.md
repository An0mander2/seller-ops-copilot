# Exact terminal commands to scaffold seller-ops-copilot

Run these from your workspace root (e.g. `c:\Users\Moyo\Documents\AI Prototype` or where you want the repo).

---

## 1. Create monorepo root and go into it

```powershell
mkdir seller-ops-copilot
cd seller-ops-copilot
```

## 2. Scaffold Next.js app (apps/web)

```powershell
npx create-next-app@latest apps/web --typescript --eslint --app --no-src-dir --import-alias "@/*" --turbopack --no-tailwind
```

When prompted, use defaults (or say no to Turbopack if you prefer). To avoid prompts:

```powershell
npx create-next-app@latest apps/web --ts --eslint --app --no-src-dir --import-alias "@/*" --turbopack=false
```

Then install dependencies (if not auto-installed):

```powershell
cd apps/web
npm install
cd ../..
```

## 3. Create FastAPI app (apps/api)

From repo root:

```powershell
mkdir apps\api
```

Then create `apps/api/main.py` and `apps/api/requirements.txt` (see repo; already scaffolded). Install deps:

```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ../..
```

## 4. Create shared data folder

From repo root:

```powershell
mkdir data\seed
mkdir data\knowledge
```

Add `data/seed/example.json` and `data/knowledge/*.md` (see repo; already scaffolded).

## 5. Create eval folder and scaffold

From repo root:

```powershell
mkdir eval
```

Add `eval/run_evals.py` and `eval/requirements.txt` (see repo; already scaffolded). Then:

```powershell
cd eval
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ..
```

## 6. (Optional) Root package.json for scripts

From repo root:

```powershell
npm init -y
```

Then add scripts in `package.json` to run `apps/web` and `apps/api` from root if desired.

---

## Quick reference (copy-paste block)

Assumes you are in the folder where you want `seller-ops-copilot` (e.g. `c:\Users\Moyo\Documents\AI Prototype`).

```powershell
mkdir seller-ops-copilot
cd seller-ops-copilot
npx create-next-app@latest apps/web --ts --eslint --app --no-src-dir --import-alias "@/*" --turbopack=false
cd apps/web && npm install && cd ../..
mkdir apps\api
mkdir data\seed
mkdir data\knowledge
mkdir eval
```

Then create the scaffold files (main.py, requirements.txt, data files, run_evals.py) as in the repo, and install API and eval deps:

```powershell
cd apps/api && python -m venv .venv && .\.venv\Scripts\Activate.ps1 && pip install -r requirements.txt && cd ../..
cd eval && python -m venv .venv && .\.venv\Scripts\Activate.ps1 && pip install -r requirements.txt && cd ..
```
