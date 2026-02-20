import json
import logging
import re
import urllib.error
from collections import Counter

from config import settings
from models.schemas import ChatAction, ChatResponse, Citation
from services.chroma_store import get_chroma_count, query_chunks
from services.embeddings import LocalEmbeddingsUnavailableError, get_embeddings_provider
from services.keyword_store import get_retrieval_mode, has_kb_chunks, keyword_retrieve_with_scores
from services.llm import get_llm_provider

log = logging.getLogger(__name__)


def _log_chat_start(
    *,
    request_id: str,
    user_question: str,
    orders: int,
    refunds: int,
    inventory: int,
    retrieval_mode: str,
    llm_provider: str,
    embeddings_provider: str,
) -> None:
    """Structured log line for /chat start."""
    log.info(
        "event=chat_start request_id=%s user_question=%s orders=%s refunds=%s inventory=%s retrieval_mode=%s llm_provider=%s embeddings_provider=%s",
        request_id,
        user_question[:80] if user_question else "",
        orders,
        refunds,
        inventory,
        retrieval_mode,
        llm_provider,
        embeddings_provider,
    )


def _log_chat_complete(
    request_id: str,
    outcome: str,
    *,
    retrieved_chunks: int = 0,
    confidence: float | None = None,
) -> None:
    """Structured log line for /chat completion."""
    parts = [f"event=chat_complete request_id={request_id} outcome={outcome} retrieved_chunks={retrieved_chunks}"]
    if confidence is not None:
        parts.append(f"confidence={confidence}")
    log.info(" ".join(parts))


# For OpenAI fallback on quota/rate limit
try:
    from openai import RateLimitError as OpenAIRateLimitError
except ImportError:
    OpenAIRateLimitError = type("OpenAIRateLimitError", (), {})  # no-op if openai not installed


CONFIDENCE_THRESHOLD = 0.35

SYSTEM_PROMPT = """You are a helpful seller operations assistant for a small omnichannel business.
Use the provided seller context (orders, refunds, inventory) and the retrieved knowledge base chunks to answer questions accurately.

Rules:
- Never claim that you have executed, performed, or completed any action (e.g. refunds, orders, restocking). You only suggest; the user decides.
- If it is not in the retrieved sources, say you do not know.
- When answering from policy or "how to" procedures, cite the source (document and chunk). When the question is about current data (orders, refunds, inventory), reference the seller_context and cite sources only when you are stating policy or process.
- Do not output any action block; the system will attach action suggestions separately."""


# Intent classification: rule-based keyword match (order matters for precedence)
INTENT_KEYWORDS = [
    ("refund_response", ["refund", "return", "chargeback", "unhappy customer", "money back", "reimburse"]),
    ("restock_plan", ["inventory", "stockout", "reorder", "supplier", "out of stock", "restock", "low stock"]),
    ("customer_followup", ["shipping delay", "appointment", "missed delivery", "late delivery", "tracking", "where is my order"]),
]


def _classify_intent(user_question: str) -> str:
    """Map user_question to refund_response | restock_plan | customer_followup | none."""
    q = (user_question or "").lower().strip()
    if not q:
        return "none"
    for intent, keywords in INTENT_KEYWORDS:
        if any(kw in q for kw in keywords):
            return intent
    return "none"


DRAFT_SYSTEM = """You generate a single action draft and a checklist for a seller operations assistant.
Use the seller context and policy excerpts below. Output valid JSON only, no markdown, in this exact format:
{"draft": "concise usable draft text (2-4 sentences max)", "checklist": ["step 1", "step 2", ...]}

Rules:
- Draft must be concise and immediately usable (e.g. suggested message to customer or internal note).
- Never claim that the message was sent or the action was done. Use wording like "You could say:" or "Suggested reply:" or "Draft for review:".
- Include a short reminder in the draft or as the first checklist item: "Review before sending" (or similar).
- Checklist: exactly 3 to 6 concrete steps a seller would actually do next (e.g. check order, confirm policy, send reply, log in system).
- Be specific to the context (reference order IDs, SKUs, or policy when relevant)."""


def _generate_action_draft(
    action_type: str,
    user_question: str,
    seller_context: dict,
    retrieved: list[dict],
) -> tuple[str, list[str]]:
    """LLM call to produce draft and 3-6 step checklist. Returns (draft, checklist). Falls back to mock on failure."""
    context_str = _build_context(seller_context, retrieved)
    prompt = (
        f"Action type: {action_type}\nUser question: {user_question}\n\n"
        "Generate a draft and checklist for the seller based on the following context.\n\n"
        f"{context_str}"
    )
    llm = get_llm_provider()
    if llm is None:
        return _mock_action_draft(action_type, retrieved)
    try:
        raw = llm.complete([
            {"role": "system", "content": DRAFT_SYSTEM},
            {"role": "user", "content": prompt},
        ])
    except (OpenAIRateLimitError, urllib.error.URLError, OSError, ConnectionError, TimeoutError, Exception):
        return _mock_action_draft(action_type, retrieved)
    draft = ""
    checklist: list[str] = []
    try:
        # Strip possible markdown code fence
        text = raw.strip()
        if text.startswith("```"):
            text = re.sub(r"^```\w*\n?", "", text)
            text = re.sub(r"\n?```\s*$", "", text)
        data = json.loads(text)
        draft = (data.get("draft") or "").strip()
        raw_list = data.get("checklist") or []
        checklist = [str(x).strip() for x in raw_list if str(x).strip()][:6]
        if not draft and checklist:
            draft = "Review the checklist below before taking action."
    except (json.JSONDecodeError, TypeError, ValueError):
        draft = "Review policy and seller context, then reply to the customer. Review before sending."
        checklist = ["Review before sending", "Check relevant policy", "Confirm order/refund details", "Draft reply", "Send after review"]
    if not checklist or len(checklist) < 3:
        base = ["Review before sending", "Check relevant policy or inventory", "Take action and log"]
        checklist = (checklist + base)[:6]
    return draft, checklist


def _normalize_seller_context(seller_context: dict | None) -> dict:
    """Coerce orders/refunds/inventory to lists; guard None in order fields for summarizing."""
    if not seller_context:
        return {"orders": [], "refunds": [], "inventory": []}
    orders = seller_context.get("orders")
    orders = list(orders) if isinstance(orders, list) else []
    refunds = seller_context.get("refunds")
    refunds = list(refunds) if isinstance(refunds, list) else []
    inventory = seller_context.get("inventory")
    inventory = list(inventory) if isinstance(inventory, list) else []
    # Guard None in order fields when summarizing
    safe_orders = []
    for o in orders:
        if not isinstance(o, dict):
            continue
        safe_orders.append({
            **o,
            "customer_name": o.get("customer_name") if o.get("customer_name") is not None else "",
            "items": o.get("items") if isinstance(o.get("items"), list) else [],
            "totals": o.get("totals") if isinstance(o.get("totals"), dict) else {},
        })
    return {"orders": safe_orders, "refunds": refunds, "inventory": inventory}


def _build_context(seller_context: dict, retrieved: list[dict]) -> str:
    parts = []
    if seller_context:
        parts.append("## Seller context (orders, refunds, inventory)")
        safe = _normalize_seller_context(seller_context)
        parts.append(json.dumps(safe, indent=2)[:4000])
    if retrieved:
        parts.append("\n## Relevant knowledge base excerpts")
        for r in retrieved:
            doc = r.get("doc_title", "")
            chunk_id = r.get("chunk_id", "")
            text = (r.get("document") or r.get("documents", [None])[0] if isinstance(r.get("documents"), list) else r.get("document")) or ""
            parts.append(f"[{doc} | {chunk_id}]\n{text}")
    return "\n".join(parts)


def _answer_without_action_block(content: str) -> str:
    """Remove the ```action ... ``` block from the model output for the displayed answer."""
    return re.sub(r"\n?```action\s*\n?.*?\n?```", "", content, flags=re.DOTALL).strip()


def _confidence_from_distances(distances: list[float]) -> float:
    """Normalize distances to 0-1; higher means more confident (lower distance = better match)."""
    if not distances:
        return 0.0
    d_min, d_max = min(distances), max(distances)
    if d_max == d_min:
        return 1.0
    normalized = [(d_max - d) / (d_max - d_min) for d in distances]
    return round(sum(normalized) / len(normalized), 4)


def _low_confidence_answer(user_question: str) -> str:
    return (
        "I don't have enough confidence in the retrieved sources to answer that directly. "
        "Could you rephrase or narrow your question (e.g. which policy or which order/refund)? "
        "I can only answer from the ingested knowledge base and your current seller data."
    )


def _no_chunks_answer() -> str:
    """When retrieval returns no chunks: ask for clarification instead of guessing."""
    return (
        "I didn't find any relevant content for that question. "
        "Could you rephrase, or specify which topic (e.g. refunds, shipping, inventory) or order you mean?"
    )


def _extract_customer_name_from_question(question: str) -> str | None:
    """If question looks like 'tell me about X' / 'who is X' / 'orders for X', return X (trimmed)."""
    q = (question or "").strip()
    if not q:
        return None
    q_lower = q.lower()
    for prefix in ("tell me about ", "who is ", "orders for ", "customer ", "about "):
        if q_lower.startswith(prefix):
            name = q[len(prefix) :].strip()
            if name and len(name) > 1:
                return name
    if " about " in q_lower:
        i = q_lower.index(" about ") + 7
        name = q[i:].strip()
        if name and len(name) > 1:
            return name
    return None


def _mock_answer(user_question: str, seller_context: dict, retrieved: list[dict]) -> str:
    """Deterministic answer from seller_context and retrieved snippets; no external LLM."""
    orders = seller_context.get("orders") or []
    refunds = seller_context.get("refunds") or []
    inventory = seller_context.get("inventory") or []

    name = _extract_customer_name_from_question(user_question)
    if name:
        # Case-insensitive partial match on customer_name
        matching_orders = [
            o for o in orders
            if isinstance(o, dict) and (str(o.get("customer_name") or "").lower().find(name.lower()) >= 0)
        ]
        if not matching_orders:
            return (
                f"I didn't find any customer matching \"{name}\". "
                "You can search by **customer name**, **order_id**, or **SKU**. "
                "Try e.g. \"Tell me about Casey Dunn\" or \"Orders for ORD-1001\"."
            )
        # Aggregate
        order_ids = {str(o.get("order_id") or "") for o in matching_orders}
        total_spend = 0.0
        channels = []
        statuses = []
        dates = []
        for o in matching_orders:
            total_spend += float(o.get("total") or 0)
            if o.get("channel"):
                channels.append(str(o["channel"]))
            if o.get("status"):
                statuses.append(str(o["status"]))
            if o.get("date"):
                dates.append(str(o["date"]))
        last_order_date = max(dates) if dates else "—"
        channel_counts = Counter(channels)
        most_common_channel = channel_counts.most_common(1)[0][0] if channel_counts else "—"
        recent_statuses = list(dict.fromkeys(statuses[-5:]))  # last 5 unique

        related_refunds = [r for r in refunds if isinstance(r, dict) and str(r.get("order_id") or "") in order_ids]
        refund_count = len(related_refunds)
        total_refunded = sum(float(r.get("amount") or 0) for r in related_refunds)

        lines = [
            f"**{matching_orders[0].get('customer_name') or name}**",
            f"- **Orders:** {len(matching_orders)}",
            f"- **Last order date:** {last_order_date}",
            f"- **Total spend:** ${total_spend:.2f}",
            f"- **Most common channel:** {most_common_channel}",
            f"- **Recent statuses:** {', '.join(recent_statuses) or '—'}",
        ]
        if refund_count > 0:
            lines.append(f"- **Related refunds:** {refund_count} (total refunded: ${total_refunded:.2f})")
        return "\n".join(lines)

    # Generic mock response
    n_orders = len(orders)
    n_refunds = len(refunds)
    n_inv = len(inventory)
    return (
        f"You have **{n_orders}** orders, **{n_refunds}** refunds, and **{n_inv}** inventory items. "
        "Ask about a specific customer (e.g. \"Tell me about Casey Dunn\"), order, or a topic from the knowledge base. "
        "In mock mode I answer from your data and ingested docs only."
    )


def _mock_action_draft(intent: str, retrieved: list[dict]) -> tuple[str, list[str]]:
    """Template draft and checklist for mock mode; references policy snippets if available."""
    policy_snippet = ""
    if retrieved:
        policy_snippet = (retrieved[0].get("document") or "")[:300] + ("..." if len(retrieved[0].get("document") or "") > 300 else "")
    draft = (
        "Suggested reply (review before sending): Based on your policy and context, "
        "you could acknowledge the request and outline next steps. "
        "Review before sending."
    )
    if policy_snippet:
        draft = (
            "Suggested reply (review before sending): Per the policy excerpt below, "
            "you could acknowledge and follow the steps. Review before sending."
        )
    checklist = [
        "Review before sending",
        "Check relevant policy or order details",
        "Confirm amounts or SKUs if applicable",
        "Draft reply and send after review",
    ]
    return draft, checklist[:6]


def _kb_ready() -> bool:
    mode = get_retrieval_mode()
    if mode == "keyword":
        return has_kb_chunks()
    return get_chroma_count() > 0


def chat(
    conversation: list[dict],
    seller_context: dict,
    user_question: str,
    request_id: str | None = None,
) -> ChatResponse:
    request_id = request_id or "unknown"
    seller_context = _normalize_seller_context(seller_context)
    orders = seller_context.get("orders") or []
    refunds = seller_context.get("refunds") or []
    inventory = seller_context.get("inventory") or []

    mode = get_retrieval_mode()
    embeddings_provider = settings.embeddings_provider
    llm_provider = settings.llm_provider
    log.info(
        "chat start request_id=%s user_question=%s orders=%s refunds=%s inventory=%s LLM_PROVIDER=%s EMBEDDINGS_PROVIDER=%s",
        request_id,
        (user_question or "")[:80],
        len(orders),
        len(refunds),
        len(inventory),
        llm_provider,
        embeddings_provider,
    )

    if not _kb_ready():
        return ChatResponse(
            answer="The knowledge base has not been ingested yet. Please click **Ingest Knowledge Base** first, then try again.",
            citations=[],
            action=ChatAction(type="none", draft="", checklist=[]),
            meta={"retrieved_chunks": 0, "confidence": 0.0},
        )

    retrieved: list[dict] = []
    distances: list[float] = []

    if mode == "keyword":
        retrieved_list, dists = keyword_retrieve_with_scores(user_question, n_results=4)
        for r in retrieved_list:
            retrieved.append({
                "doc_title": r.get("doc_title", ""),
                "chunk_id": r.get("chunk_id", ""),
                "document": r.get("document", ""),
            })
        distances = dists
    else:
        try:
            embeddings_provider = get_embeddings_provider(provider_override=mode)
            query_embedding = embeddings_provider.embed([user_question])[0]
            res = query_chunks(query_embedding, n_results=4)
            if res and res.get("documents") and res["documents"] and res["documents"][0]:
                docs = res["documents"][0]
                metadatas = (res.get("metadatas") or [[]])[0]
                dists = (res.get("distances") or [[]])[0]
                for i, doc in enumerate(docs):
                    meta = metadatas[i] if i < len(metadatas) else {}
                    retrieved.append({
                        "doc_title": meta.get("doc_title", ""),
                        "chunk_id": meta.get("chunk_id", ""),
                        "document": doc,
                    })
                    if i < len(dists):
                        distances.append(dists[i])
        except LocalEmbeddingsUnavailableError:
            log.info("request_id=%s local embeddings unavailable, falling back to keyword retrieval", request_id)
            retrieved_list, dists = keyword_retrieve_with_scores(user_question, n_results=4)
            for r in retrieved_list:
                retrieved.append({
                    "doc_title": r.get("doc_title", ""),
                    "chunk_id": r.get("chunk_id", ""),
                    "document": r.get("document", ""),
                })
            distances = dists

    n_retrieved = len(retrieved)
    confidence = _confidence_from_distances(distances) if distances else 0.0

    # Citations: snippet max 200 chars
    citations = [
        Citation(
            doc_title=r.get("doc_title", ""),
            chunk_id=r.get("chunk_id", ""),
            snippet=(r.get("document") or "")[:200] + ("..." if len(r.get("document") or "") > 200 else ""),
        )
        for r in retrieved
    ]

    # No chunks: ask for clarification instead of guessing
    if n_retrieved == 0:
        _log_chat_complete(request_id, "no_chunks", retrieved_chunks=0)
        return ChatResponse(
            answer=_no_chunks_answer(),
            citations=[],
            action=ChatAction(type="none", draft="", checklist=[]),
            meta={"retrieved_chunks": 0, "confidence": 0.0},
        )

    # Below threshold: ask clarifying question rather than guessing
    if confidence < CONFIDENCE_THRESHOLD:
        _log_chat_complete(request_id, "low_confidence", retrieved_chunks=n_retrieved, confidence=confidence)
        return ChatResponse(
            answer=_low_confidence_answer(user_question),
            citations=citations,
            action=ChatAction(type="none", draft="", checklist=[]),
            meta={"retrieved_chunks": n_retrieved, "confidence": confidence},
        )

    context_str = _build_context(seller_context, retrieved)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + context_str},
    ]
    for msg in conversation:
        if msg.get("role") in ("user", "assistant") and msg.get("content"):
            messages.append({"role": msg["role"], "content": msg["content"]})
    messages.append({"role": "user", "content": user_question})

    use_mock = settings.llm_provider == "mock"
    meta_extra: dict = {}

    if use_mock:
        answer = _mock_answer(user_question, seller_context, retrieved)
    else:
        provider = get_llm_provider()
        if provider is None:
            answer = _mock_answer(user_question, seller_context, retrieved)
            meta_extra = {"warning": "LLM not configured (no API key or mock).", "provider_used": "mock"}
        else:
            try:
                raw_answer = provider.complete(messages)
                answer = _answer_without_action_block(raw_answer)
            except OpenAIRateLimitError as e:
                log.warning("request_id=%s OpenAI rate limit/quota, falling back to mock: %s", request_id, e)
                meta_extra = {"warning": "OpenAI quota unavailable; answer from mock mode.", "provider_used": "mock"}
                answer = _mock_answer(user_question, seller_context, retrieved)
            except (urllib.error.URLError, OSError, ConnectionError, TimeoutError) as e:
                log.warning("request_id=%s Ollama unreachable, falling back to mock: %s", request_id, e)
                meta_extra = {"warning": "Ollama unreachable; answer from mock mode.", "provider_used": "mock"}
                answer = _mock_answer(user_question, seller_context, retrieved)
            except Exception as e:
                log.warning("request_id=%s LLM call failed, falling back to mock: %s", request_id, e)
                meta_extra = {"warning": "LLM call failed; answer from mock mode.", "provider_used": "mock"}
                answer = _mock_answer(user_question, seller_context, retrieved)

    # Action drafts: use mock draft when in mock mode or after fallback
    intent = _classify_intent(user_question)
    use_mock_for_action = use_mock or meta_extra.get("provider_used") == "mock"
    if intent == "none":
        action = ChatAction(type="none", draft="", checklist=[])
    elif use_mock_for_action:
        draft, checklist = _mock_action_draft(intent, retrieved)
        action = ChatAction(type=intent, draft=draft, checklist=checklist)
    else:
        draft, checklist = _generate_action_draft(intent, user_question, seller_context, retrieved)
        if draft and "review before sending" not in draft.lower():
            draft = draft.rstrip() + " Review before sending."
        action = ChatAction(type=intent, draft=draft, checklist=checklist)

    meta = {"retrieved_chunks": n_retrieved, "confidence": confidence, **meta_extra}
    _log_chat_complete(request_id, "success", retrieved_chunks=n_retrieved, confidence=confidence)
    return ChatResponse(
        answer=answer,
        citations=citations,
        action=action,
        meta=meta,
    )


class ChatService:
    def run(
        self,
        conversation: list[dict],
        seller_context: dict,
        user_question: str,
        request_id: str | None = None,
    ) -> ChatResponse:
        return chat(conversation, seller_context, user_question, request_id=request_id)


chat_service = ChatService()
