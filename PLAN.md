# seller-ops-copilot monorepo – scaffold plan

## Overview

- **Monorepo root:** `seller-ops-copilot/`
- **apps/web:** Next.js (TypeScript)
- **apps/api:** FastAPI (Python)
- **data:** Shared seed JSON + knowledge base markdown
- **eval:** Python evaluation script scaffold

---

## Step 1 – Monorepo root

- Create repo root and a root `package.json` (optional, for workspace scripts).
- Add a root `.gitignore` and `README.md`.

## Step 2 – Next.js app (`apps/web`)

- Use `create-next-app` with TypeScript, App Router, ESLint, no Turbopack (or add later).
- Result: `apps/web/` with `package.json`, `next.config.*`, `src/app/`, etc.

## Step 3 – FastAPI app (`apps/api`)

- Create `apps/api/` with:
  - `main.py` (FastAPI app, one health route).
  - `requirements.txt` (fastapi, uvicorn).
  - Optional: `pyproject.toml` or keep minimal with only `requirements.txt`.

## Step 4 – Shared data (`/data`)

- `data/seed/` – seed JSON (e.g. `data/seed/example.json`).
- `data/knowledge/` – knowledge base markdown (e.g. `data/knowledge/README.md` and one sample doc).

## Step 5 – Eval scaffold (`eval/`)

- `eval/` with:
  - `requirements.txt` (e.g. pytest, requests or httpx).
  - `run_evals.py` – minimal script that loads fixtures and runs placeholder “evals” (e.g. assert True or call a dummy function).

---

## Step 6 – Verify

- From root: run `pnpm dev` (or `npm run dev`) in `apps/web`, run `uvicorn` in `apps/api`, run `python eval/run_evals.py`.

---

## Exact terminal commands (run from repo root)

See **COMMANDS.md** (or the section below) for copy-paste commands.
