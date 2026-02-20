#!/usr/bin/env python3
"""
Evaluation harness for /chat.
Loads seed data, runs each question in eval/questions.json against POST /chat,
records metrics, writes eval/report.json and prints summary.

Requires API_BASE_URL (e.g. http://localhost:8000). No trailing slash.
"""
import json
import os
import re
import sys
import time
from pathlib import Path

# Eval dir (where this script and questions.json live)
EVAL_DIR = Path(__file__).resolve().parent


def get_api_base() -> str:
    base = os.environ.get("API_BASE_URL", "").strip().rstrip("/")
    if not base:
        print("Set API_BASE_URL (e.g. http://localhost:8000)", file=sys.stderr)
        sys.exit(1)
    return base


def load_questions() -> dict[str, list[str]]:
    path = EVAL_DIR / "questions.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def fetch_seed_data(api_base: str) -> dict:
    import urllib.request

    req = urllib.request.Request(
        f"{api_base}/seed-data",
        headers={"Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return {
        "orders": data.get("orders", []),
        "refunds": data.get("refunds", []),
        "inventory": data.get("inventory", []),
    }


def post_chat(api_base: str, seller_context: dict, user_question: str) -> tuple[dict, float]:
    import urllib.request

    body = json.dumps({
        "conversation": [],
        "seller_context": seller_context,
        "user_question": user_question,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{api_base}/chat",
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    start = time.perf_counter()
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read().decode("utf-8")
    elapsed = time.perf_counter() - start
    return json.loads(raw), elapsed


def asked_clarifying_question(answer: str) -> bool:
    """Heuristic: answer contains a question mark and clarify/which/rephrase/narrow etc."""
    if not answer or "?" not in answer:
        return False
    lower = answer.lower()
    patterns = [
        r"\bclarif(y|ing)?\b",
        r"\bwhich\b",
        r"\brephrase\b",
        r"\bnarrow\b",
        r"could you\b",
        r"can you\b",
        r"which (policy|order|refund|customer)",
        r"what (do you mean|would you like)",
    ]
    return any(re.search(p, lower) for p in patterns)


def run_eval(api_base: str) -> dict:
    questions_by_category = load_questions()
    seller_context = fetch_seed_data(api_base)

    results = []
    for category, questions in questions_by_category.items():
        for q in questions:
            try:
                resp, latency_seconds = post_chat(api_base, seller_context, q)
            except Exception as e:
                results.append({
                    "category": category,
                    "question": q,
                    "error": str(e),
                    "retrieved_chunks": 0,
                    "confidence": 0.0,
                    "has_citations": False,
                    "action_type": "none",
                    "asked_clarifying_question": False,
                    "latency_seconds": 0.0,
                })
                continue

            meta = resp.get("meta") or {}
            citations = resp.get("citations") or []
            action = resp.get("action") or {}
            answer = resp.get("answer") or ""

            results.append({
                "category": category,
                "question": q,
                "retrieved_chunks": meta.get("retrieved_chunks", 0),
                "confidence": float(meta.get("confidence", 0.0)),
                "has_citations": len(citations) > 0,
                "action_type": action.get("type") or "none",
                "asked_clarifying_question": asked_clarifying_question(answer),
                "latency_seconds": round(latency_seconds, 3),
            })

    n = len(results)
    n_ok = sum(1 for r in results if "error" not in r)
    citation_rate = sum(1 for r in results if r.get("has_citations")) / n if n else 0.0
    avg_confidence = sum(r.get("confidence", 0) for r in results) / n if n else 0.0
    action_rate = sum(1 for r in results if (r.get("action_type") or "none") != "none") / n if n else 0.0
    clarification_rate = sum(1 for r in results if r.get("asked_clarifying_question")) / n if n else 0.0
    avg_latency = sum(r.get("latency_seconds", 0) for r in results) / n if n else 0.0

    report = {
        "summary": {
            "total_questions": n,
            "successful_responses": n_ok,
            "citation_rate": round(citation_rate, 4),
            "avg_confidence": round(avg_confidence, 4),
            "action_rate": round(action_rate, 4),
            "clarification_rate": round(clarification_rate, 4),
            "avg_latency_seconds": round(avg_latency, 3),
        },
        "results": results,
    }
    return report


def main():
    api_base = get_api_base()
    report = run_eval(api_base)
    out_path = EVAL_DIR / "report.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"Wrote {out_path}")

    s = report["summary"]
    print("\n--- Summary ---")
    print(f"  citation_rate:       {s['citation_rate']:.2%}")
    print(f"  avg_confidence:     {s['avg_confidence']:.4f}")
    print(f"  action_rate:        {s['action_rate']:.2%}")
    print(f"  clarification_rate: {s['clarification_rate']:.2%}")
    print(f"  avg_latency_seconds:{s['avg_latency_seconds']:.3f}")
    print(f"  successful:         {s['successful_responses']}/{s['total_questions']}")


if __name__ == "__main__":
    main()
