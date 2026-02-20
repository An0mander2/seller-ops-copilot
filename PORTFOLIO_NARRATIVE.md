# Seller Ops Copilot — Portfolio Narrative

A two-page product narrative for a RAG-powered assistant for omnichannel seller operations.

---

## 1. Problem and User

**Problem:** Small teams selling across Shopify, Amazon, eBay, Etsy, or in-store juggle orders, refunds, inventory, and internal policies in silos. Answering “What’s our refund policy for defective items?” or “What do I tell a customer whose order is late?” means hunting through docs and systems. There’s no single place to query live data and policies and get grounded, actionable answers—so responses are slow, inconsistent, and prone to policy drift.

**User:** Seller operations staff (support, ops, small business owners) who need fast, accurate answers and draft replies for refunds, restocks, and customer follow-ups—without the assistant ever executing actions on their behalf.

---

## 2. Goals and Success Metrics

**Goals:**

- **Ground answers in source material** — Every policy or process answer is tied to ingested knowledge (refund, shipping, inventory docs) and to current seller data (orders, refunds, inventory).
- **Reduce time-to-answer** — One place to ask in natural language and get a cited answer plus, when relevant, a draft message and checklist.
- **Preserve human-in-the-loop** — The system suggests; the user decides. No automatic execution of refunds, orders, or restocks.

**Success metrics (current / target):**

- **Citation coverage:** Answers that draw from policy/procedure include at least one citation (document + chunk). *Target: 100% of policy answers cite source.*
- **Low-confidence behavior:** When retrieval confidence is below threshold (0.35), the assistant asks a clarifying question instead of guessing. *Target: zero ungrounded answers when confidence is low.*
- **Action-draft relevance:** For refund/restock/follow-up intents, a draft and 3–6 step checklist are returned. *Target: draft and checklist present for intent-matched questions; evals to be extended.*
- **Eval pass rate:** Automated evals (fixture load + API assertions) pass. *Current: scaffold (fixture load + placeholder asserts); target: real /chat evals with citation and action-type checks.*

---

## 3. Solution Overview and User Flow

**Solution:** Seller Ops Copilot is a RAG-powered chat assistant. The web app shows a sidebar of live seed data (orders, refunds, inventory from `GET /seed-data`). The user asks questions in natural language; the backend retrieves relevant knowledge-base chunks, optionally uses local or OpenAI embeddings (with keyword fallback), and returns an answer with citations. For refund-, restock-, or follow-up-style questions, the system also returns a **draft** (e.g. suggested reply) and a **checklist** (e.g. “Review before sending”, “Check order”, “Send reply”). The user copies the draft and performs actions themselves—no execution by the system.

**User flow:**

1. **Setup:** User runs API and web app, clicks **Ingest Knowledge Base** once (or after changing `data/kb/*.md`). Ingest chunks, embeds, and stores in Chroma (or keyword store).
2. **Context:** Sidebar displays orders, refunds, and inventory; this context is sent with each chat request so answers can reference specific orders, SKUs, and policies.
3. **Ask:** User types a question (e.g. “What is our refund policy for defective items?” or “Tell me about Casey Dunn”).
4. **Answer:** Backend retrieves top-k chunks, computes confidence from retrieval distances; if below threshold, returns a clarifying prompt. Otherwise, LLM answers using seller context + retrieved chunks; response includes citations (doc_title, chunk_id, snippet).
5. **Action draft (when applicable):** Intent is classified (refund_response, restock_plan, customer_followup). If matched, a separate LLM call generates a short draft and 3–6 step checklist; user can copy draft and follow the checklist—no claim of execution.

---

## 4. What Is Implemented (Scope) and What Is Not

**Implemented:**

- **RAG pipeline:** Ingest from `data/kb/*.md` (chunking ~500 chars, ~80 overlap), embed via OpenAI or local (sentence-transformers) or keyword-only; store in Chroma or `.store/kb_chunks.json`. Query: embed user question, retrieve top-4 chunks, pass to LLM with seller context.
- **Chat API:** `POST /chat` with conversation history, seller_context, user_question; returns answer, citations (doc_title, chunk_id, snippet), action (type, draft, checklist), meta (retrieved_chunks, confidence).
- **Confidence and safety:** Confidence from retrieval distances (normalized 0–1); threshold 0.35. Below threshold → clarifying message; no chunks → “rephrase or specify” message. No answer without retrieval.
- **Intent-based action drafts:** Keyword-based intent (refund/restock/follow-up); LLM-generated draft + checklist in JSON; fallback to mock draft if LLM fails. Draft wording and checklist include “Review before sending”; system never claims any action was executed.
- **Web app:** Next.js UI with sidebar (orders/refunds/inventory), chat panel, ingest button, toast. Seed data from `GET /seed-data`; chat calls `POST /chat`; copy-draft behavior.
- **Embedding flexibility:** Configurable provider (OpenAI, local, keyword); fallback from OpenAI to local to keyword on quota/unavailability so ingest and chat are never blocked.
- **Eval scaffold:** `eval/run_evals.py` loads fixtures (e.g. `data/seed/example.json`), runs placeholder assertions (e.g. `assert "id" in item`). `eval/questions.json` holds sample questions by category for future evals.

**Not implemented (explicitly out of scope for this narrative):**

- **Authentication and authorization** — No API key or OAuth; API is local/dev only.
- **Real order/refund/inventory integrations** — Data is seed JSON from `data/seed/` (e.g. `example.json`), not live Shopify/Amazon/etc.
- **Model-based confidence** — Confidence is retrieval-distance-based only; no LLM self-uncertainty or separate certainty model.
- **Multi-step tool use / agents** — Action drafts are single intent + one LLM call; no tools, function calling, or multi-step plans.
- **Streaming** — Chat is request/response only; no SSE or streaming tokens.
- **Production evals** — Evals do not yet call `POST /chat` or assert on citations/action types; placeholders only.
- **Azure OpenAI** — Stubbed; single LLM path is OpenAI (plus mock and optional Ollama).
- **Auto re-ingest** — No file watcher or webhook when KB files change; user must click Ingest again.

---

## 5. How Retrieval-Augmented Generation Works in This Project

1. **Ingest (one-time or after KB changes):**  
   Markdown files in `data/kb/` are read and split into chunks (~500 characters, ~80 character overlap, breaking on sentence/newline where possible). Each chunk has a `doc_title` (filename stem) and `chunk_id` (e.g. `refund_policy::0`). Chunks are embedded with the configured provider (OpenAI, local sentence-transformers, or keyword). With OpenAI/local, embeddings are stored in Chroma (`apps/api/.chroma`) with document text and metadata; with keyword, chunks are stored in `apps/api/.store/kb_chunks.json` and retrieval is by keyword overlap.

2. **Retrieve (per question):**  
   The user question is embedded with the same provider (or keyword-matched). The system retrieves the top 4 chunks (Chroma similarity search or keyword scoring). Retrieval distances are normalized to a 0–1 confidence score (higher = better match).

3. **Decide:**  
   If no chunks are returned, the response is a clarification prompt (no answer). If confidence &lt; 0.35, the response is a low-confidence clarification prompt and no LLM answer. Otherwise, the model is invoked.

4. **Generate:**  
   The LLM receives a system prompt that includes: (a) rules (never claim execution; only answer from sources; cite policy/procedure; no action block in body), (b) seller context (orders, refunds, inventory), and (c) retrieved chunk text with doc_title and chunk_id. The user message (and conversation history) is appended. The model’s reply is used as the answer (any ` ```action ``` ` block is stripped). Citations are built from the retrieved chunks (doc_title, chunk_id, 200-char snippet).

5. **Action draft (optional):**  
   Intent is classified from the user question (refund/restock/follow-up keywords). If not “none”, a second LLM call generates a JSON with `draft` and `checklist` (3–6 steps), using the same context. The draft is appended with “Review before sending” if missing. The front end shows the draft and checklist; the user copies and acts—no execution.

So RAG here is: **retrieve (embed + top-k or keyword) → confidence gate → LLM with context + strict instructions → citations from retrieved chunks → optional intent-based draft.**

---

## 6. Safety and Trust

- **Citations:** Every answer is backed by retrieved chunks. Policy/procedure answers cite document and chunk; citations are surfaced in the UI (doc_title, chunk_id, snippet) so users can verify.
- **Low-confidence behavior:** When confidence &lt; 0.35 or no chunks are found, the assistant does not answer; it asks the user to rephrase or narrow the question. This avoids confident-sounding but ungrounded replies.
- **No action execution:** The system never claims to have executed refunds, orders, restocks, or messages. Prompts and draft wording use “Suggested reply”, “Draft for review”, “Review before sending”. The checklist is advisory; the user performs all actions.
- **Source grounding:** The system prompt instructs the LLM to say “I don’t know” when the answer is not in the retrieved sources or seller context, and to cite when stating policy or process.

---

## 7. Evaluation Approach and Results

**Approach:**

- **Fixture data:** Evals load seed/fixture data (e.g. `data/seed/example.json`) and use `eval/questions.json` (refunds, shipping, inventory, revenue/clarification) as question banks.
- **Planned:** Call `POST /chat` with fixed prompts and seller_context; assert on presence of citations, confidence above/below threshold when expected, and action type (refund_response, restock_plan, customer_followup, none) for intent-matched questions.
- **Current:** Scaffold only: `run_evals.py` loads fixtures and runs placeholder assertions (e.g. `assert "id" in item`). No live API calls or answer/citation checks yet.

**Results (placeholders):**

- **Eval pass rate:** [TBD — e.g. “Once evals are implemented: target ≥95% pass for citation presence and intent classification on curated question set.”]
- **Citation coverage:** [TBD — e.g. “Manual review on N policy questions: all answers included at least one citation; target to automate in evals.”]
- **Low-confidence rate:** [TBD — e.g. “X% of queries in eval set correctly trigger clarification when confidence &lt; 0.35.”]

---

## 8. Next Steps

- **Evals:** Extend `run_evals.py` to call `POST /chat` with `eval/questions.json` and seed context; add assertions for citation presence, confidence behavior, and action type. Optionally add `POST /ingest` in eval setup so evals run against a known KB.
- **Auth and deployment:** Add API key or OAuth and configurable CORS for non-local deployment; keep ingest and chat behind auth.
- **Azure OpenAI:** Implement Azure OpenAI behind the existing LLM provider interface so teams can use Azure endpoints.
- **Streaming:** Add streaming for chat responses to improve perceived latency.
- **Re-ingest:** Optional file watcher or webhook when `data/kb/` changes to trigger re-ingest or notify the user.
- **Confidence:** Explore model-based or hybrid confidence (e.g. self-consistency or separate certainty model) alongside distance-based confidence.

---

*Document generated from the Seller Ops Copilot codebase. Adjust placeholders in §7 with real numbers once evals are in place.*
