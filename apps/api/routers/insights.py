"""GET /insights: refund rates and SKUs near stockout from seed data."""
from fastapi import APIRouter

from services.seed_loader import load_seed_data

router = APIRouter()


@router.get("/insights")
def get_insights():
    """Return refund_rate_overall, refund_rate_by_channel, skus_near_stockout."""
    data = load_seed_data()
    orders = data.get("orders") or []
    refunds = data.get("refunds") or []
    inventory = data.get("inventory") or []

    order_ids_with_refund = {str(r.get("order_id") or "") for r in refunds if isinstance(r, dict)}
    n_orders = len(orders)
    n_with_refund = sum(1 for o in orders if isinstance(o, dict) and str(o.get("order_id") or "") in order_ids_with_refund)
    refund_rate_overall = n_with_refund / n_orders if n_orders else 0.0

    channel_orders: dict[str, list] = {}
    for o in orders:
        if not isinstance(o, dict):
            continue
        ch = str(o.get("channel") or "unknown")
        channel_orders.setdefault(ch, []).append(str(o.get("order_id") or ""))
    refund_rate_by_channel = {}
    for ch, oids in channel_orders.items():
        n_ch = len(oids)
        n_ref = sum(1 for oid in oids if oid in order_ids_with_refund)
        refund_rate_by_channel[ch] = n_ref / n_ch if n_ch else 0.0

    skus_near_stockout = []
    for inv in inventory:
        if not isinstance(inv, dict):
            continue
        on_hand = inv.get("on_hand")
        reorder_point = inv.get("reorder_point")
        if on_hand is None or reorder_point is None:
            continue
        try:
            oh, rp = int(on_hand), int(reorder_point)
        except (TypeError, ValueError):
            continue
        if oh <= rp:
            skus_near_stockout.append({
                "sku": str(inv.get("sku") or ""),
                "name": str(inv.get("name") or ""),
                "on_hand": oh,
                "reorder_point": rp,
            })

    return {
        "refund_rate_overall": round(refund_rate_overall, 4),
        "refund_rate_by_channel": {k: round(v, 4) for k, v in refund_rate_by_channel.items()},
        "skus_near_stockout": skus_near_stockout,
    }
