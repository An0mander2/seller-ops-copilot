"""
Run POST /ingest, then GET /seed-data, then POST /chat with that context.
Requires the API to be running (uvicorn main:app --reload) and OPENAI_API_KEY in .env.
Usage: from apps/api: python scripts/run_ingest_and_chat.py
"""
import json
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000"


def main():
    # 1. Ingest KB
    print("1. POST /ingest ...")
    req = urllib.request.Request(f"{BASE}/ingest", method="POST")
    try:
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read().decode())
            print(f"   -> chunks_ingested: {data.get('chunks_ingested', 0)}")
    except urllib.error.HTTPError as e:
        print(f"   -> Error {e.code}: {e.read().decode()}")
        return

    # 2. Get seller context
    print("2. GET /seed-data ...")
    with urllib.request.urlopen(f"{BASE}/seed-data") as r:
        seller_context = json.loads(r.read().decode())
    print(f"   -> orders: {len(seller_context.get('orders', []))}, refunds: {len(seller_context.get('refunds', []))}, inventory: {len(seller_context.get('inventory', []))}")

    # 3. Chat
    print("3. POST /chat ...")
    body = json.dumps({
        "conversation": [],
        "seller_context": seller_context,
        "user_question": "What is our refund policy for damaged items?",
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE}/chat",
        data=body,
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req) as r:
            chat = json.loads(r.read().decode())
            print(f"   -> answer (first 200 chars): {chat.get('answer', '')[:200]}...")
            print(f"   -> citations: {len(chat.get('citations', []))}")
            print(f"   -> action.type: {chat.get('action', {}).get('type')}")
            print(f"   -> meta: {chat.get('meta')}")
    except urllib.error.HTTPError as e:
        print(f"   -> Error {e.code}: {e.read().decode()}")
        return

    print("Done.")


if __name__ == "__main__":
    main()
