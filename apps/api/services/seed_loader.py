import json
from pathlib import Path

from config import settings


def load_json(path: Path) -> list | dict:
    if not path.exists():
        return [] if "orders" in path.name or "refunds" in path.name or "inventory" in path.name else {}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_seed_data() -> dict:
    """Load orders, refunds, inventory from data/seed. Returns dict with keys orders, refunds, inventory."""
    base = settings.seed_dir
    return {
        "orders": load_json(base / "orders.json"),
        "refunds": load_json(base / "refunds.json"),
        "inventory": load_json(base / "inventory.json"),
    }


class SeedLoader:
    """Thin wrapper for dependency injection if needed."""

    def load(self) -> dict:
        return load_seed_data()


seed_loader = SeedLoader()
