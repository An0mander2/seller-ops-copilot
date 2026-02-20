"""
Minimal eval scaffold for seller-ops-copilot.
Run: python run_evals.py
"""
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
SEED_PATH = DATA_DIR / "seed" / "example.json"


def load_fixtures():
    """Load seed/fixture data for evals."""
    if not SEED_PATH.exists():
        return []
    with open(SEED_PATH, encoding="utf-8") as f:
        return json.load(f)


def run_evals():
    fixtures = load_fixtures()
    passed = 0
    failed = 0
    for item in fixtures:
        # Placeholder: replace with real assertions (e.g. call API, check output).
        try:
            assert "id" in item
            passed += 1
        except AssertionError:
            failed += 1
    return passed, failed


if __name__ == "__main__":
    passed, failed = run_evals()
    print(f"Evals: {passed} passed, {failed} failed")
    exit(1 if failed else 0)
