# Seller Ops Copilot

A small **RAG-powered assistant** for omnichannel sellers. It answers questions using your orders, refunds, and inventory plus internal policy docs—with citations and optional action drafts (refund replies, restock plans, customer follow-ups).

**Who it's for:** Small teams selling across Shopify, Amazon, eBay, Etsy, or in-store who want one place to query data and policies and get draft responses.

---

## Project structure

```
seller-ops-copilot/
├── apps/
│   ├── api/          # FastAPI: /seed-data, /ingest, /chat (RAG + Chroma/keyword)
│   └── web/          # Next.js: sidebar, chat UI, ingest button
├── data/
│   ├── kb/           # Knowledge base markdown (refund, shipping, inventory policies)
│   └── seed/         # Seed JSON (orders, refunds, inventory) for demo
├── eval/             # Eval scaffold: fixtures + run_evals.py
├── scripts/          # run_api.ps1 / run_api.sh (start API with correct venv)
├── .env.example      # Root env template (reference)
└── README.md
```

- **apps/api** reads `data/seed/` and `data/kb/`, persists vector store under `apps/api/.chroma` (or `.store` in keyword mode).
- **apps/web** calls the API; configure `NEXT_PUBLIC_API_URL` in `apps/web/.env.local` if needed.

---

## Key capabilities

- **Grounded answers with citations** – Answers are tied to ingested knowledge base (refund policy, shipping, inventory practices). When confidence is too low, the assistant asks a clarifying question instead of guessing.
- **Action drafts** – For refunds, restocks, or follow-ups, the assistant suggests a draft message and a 3–6 step checklist (e.g. "Review before sending", "Check order", "Send reply"). Copy draft to clipboard; no claim that any action was executed.
- **Seller insights** – Chat is augmented with live seed data (orders, refunds, inventory) so answers can reference specific orders, SKUs, and policies.

---

## Run locally

**Prerequisites:** Node.js, Python 3.10+, and an OpenAI API key (for ingest + chat with OpenAI).

### 1. One-time setup

From the repo root:

```bash
# API
cd apps/api
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set OPENAI_API_KEY=
cd ../..
```

```bash
# Web
cd apps/web
npm install
cp .env.example .env.local
# Optional: set NEXT_PUBLIC_API_URL if the API is not at http://127.0.0.1:8000
cd ../..
```

### 2. Two terminals

**Terminal 1 – API**

From repo root (recommended: uses the API venv so embeddings work):

- **Windows:** `.\scripts\run_api.ps1`
- **macOS/Linux:** `./scripts/run_api.sh`

Or manually:

```bash
cd apps/api && .\.venv\Scripts\Activate.ps1 && uvicorn main:app --reload
```

**Terminal 2 – Web**

```bash
cd apps/web
npm run dev
```

Open **http://localhost:3000**. CORS is set so the frontend (port 3000) can call the API (port 8000).

### 3. Ingest the knowledge base

Before chat can use policy docs, index them once:

1. With the API running and `OPENAI_API_KEY` set in `apps/api/.env`, open http://localhost:3000.
2. Click **Ingest Knowledge Base** (top right). This runs `POST /ingest`: reads markdown from `data/kb/`, chunks and embeds, and stores in Chroma (or keyword store).
3. A success toast shows the number of chunks ingested.

Re-run ingest after changing files in `data/kb/`. Or call the API directly:

```bash
curl -X POST http://127.0.0.1:8000/ingest
```

### 4. Try it – 3 demo prompts

After ingest, try these in the chat:

1. **Policy:** *What is our refund policy for defective items?*  
   You should get an answer grounded in your KB and citations.

2. **Seller data:** *Tell me about Casey Dunn*  
   (Or another customer name in `data/seed/`.) You should get a short summary of orders/refunds for that customer.

3. **Action draft:** *A customer says their order is late. What do I do?*  
   You should get an answer plus a suggested reply and a short checklist (e.g. "Review before sending", "Check order", "Send reply").

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│  apps/web (Next.js)                                             │
│  · Sidebar: Orders / Refunds / Inventory (from GET /seed-data)  │
│  · Chat UI → POST /chat  · "Ingest KB" → POST /ingest            │
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP (CORS: localhost:3000)
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│  apps/api (FastAPI)                                              │
│  · GET /seed-data   → reads data/seed/*.json                    │
│  · POST /ingest     → chunks data/kb/*.md, embeds, stores in    │
│                       Chroma (apps/api/.chroma)                 │
│  · POST /chat       → RAG: retrieve chunks, LLM + context,     │
│                       intent → action draft (if applicable)     │
└────────────────────────────┬────────────────────────────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         ▼                   ▼                   ▼
   data/seed/          data/kb/            .chroma/
   orders.json         refund_policy.md    (vector store)
   refunds.json        shipping_policy.md
   inventory.json      inventory_best_practices.md
```

---

## Environment variables

Use the `.env.example` files as templates; **do not commit real `.env` or `.env.local`.**

| Where | File | Purpose |
|-------|------|--------|
| Root | `.env.example` | Reference only; lists API and web vars |
| API | `apps/api/.env` | `OPENAI_API_KEY` (required for OpenAI), `EMBEDDINGS_PROVIDER`, `LLM_PROVIDER`, optional Chroma/data paths |
| Web | `apps/web/.env.local` | `NEXT_PUBLIC_API_URL` (default `http://127.0.0.1:8000`) |

**API options:**

- **EMBEDDINGS_PROVIDER:** `openai` \| `local` \| `keyword`. `keyword` = no embeddings (chunks in `apps/api/.store`), good for a light demo.
- **LLM_PROVIDER:** `openai` \| `ollama` \| `mock`. If OpenAI quota is exceeded, the API can fall back to local embeddings or keyword retrieval so ingest and chat keep working.

---

## Embeddings and keyword fallback

- **openai** – Use OpenAI embeddings; on quota error the API tries local, then keyword.
- **local** – sentence-transformers (e.g. all-MiniLM-L6-v2). Run the API with the venv that has `sentence_transformers` and `torch` (e.g. `scripts/run_api.ps1`).
- **keyword** – No embeddings; chunks in `apps/api/.store/kb_chunks.json`, retrieval by keyword overlap. Use when you don’t want to install torch/sentence-transformers.

---

## Troubleshooting

**Wrong Python / ModuleNotFoundError: No module named 'sentence_transformers'**

Run the API via the script from repo root so the correct venv is used:

- Windows: `.\scripts\run_api.ps1`
- macOS/Linux: `./scripts/run_api.sh`

**Keyword mode**

Set `EMBEDDINGS_PROVIDER=keyword` in `apps/api/.env` to skip embeddings and torch. Ingest and chat still work using keyword retrieval.

---

## Run the evaluation script

From the **eval** directory:

```bash
cd eval
.\.venv\Scripts\Activate.ps1   # or source .venv/bin/activate
python run_evals.py
```

Expect output like: `Evals: 1 passed, 0 failed`. The script currently loads fixtures and runs placeholder assertions; extend it to call `POST /chat` and assert on citations or action types.

---

## Limitations and next steps

**Limitations**

- Single LLM/embedding provider (OpenAI); Azure path is stubbed.
- Confidence is derived from retrieval distances only; no model-based certainty.
- Action drafts are intent-based (keywords) plus one LLM call; no multi-step tool use.
- No auth; API is local/dev only.
- Eval script is a scaffold (fixture load + placeholder asserts).

**Next steps**

- Add Azure OpenAI (and optional local embeddings) behind the existing provider interfaces.
- Extend evals: call `POST /chat` with fixed prompts, assert on citations and action types.
- Add auth (API key or OAuth) and configurable CORS for deployment.
- Optional: streaming for chat, and re-ingest when KB files change (e.g. file watcher or webhook).
