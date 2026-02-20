# Environment, CORS, and API URL

## .env files

- **Root** `.env.example` – template for the whole repo (reference only; Next.js and FastAPI load from their own dirs).
- **apps/api/.env** – used when running `uvicorn` from `apps/api`. Set `OPENAI_API_KEY` for `/ingest` and `/chat`.
- **apps/web/.env.local** – used by Next.js. Set `NEXT_PUBLIC_API_URL` (default `http://127.0.0.1:8000`).

## CORS

The API (`apps/api/main.py`) allows:

- **Origins:** `http://localhost:3000`, `http://127.0.0.1:3000`
- **Credentials:** allowed
- **Methods / Headers:** all

So the Next.js app on port 3000 can call the API on port 8000.

## API base URL

- **Frontend** (`apps/web/lib/api.ts`): `API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000"`.
- **Backend** runs at `http://127.0.0.1:8000` (or the host/port you use for uvicorn).

Keep `NEXT_PUBLIC_API_URL` (or the default) pointing at that backend URL.

## Ingest once, then chat

1. Start the API: `cd apps/api && .\.venv\Scripts\Activate.ps1 && uvicorn main:app --reload`
2. Start the web app: `cd apps/web && npm run dev`
3. Open http://localhost:3000
4. Click **Ingest Knowledge Base** once → calls `POST /ingest`, indexes `data/kb` into Chroma.
5. Type a question and **Send** → calls `POST /chat` with seed data and your message; answer uses the ingested KB.

If you skip step 4, chat may return “not confident enough” or fewer citations because Chroma has no chunks until you run Ingest.
