# Inventory Best Practices (Small Omnichannel Seller)

These are our internal guidelines for keeping stock accurate and avoiding oversells or stockouts across Shopify, Amazon, eBay, Etsy, and in-store.

## Reorder points and safety stock

- Set a **reorder point** per SKU so we reorder when on-hand falls to that level. Reorder point should cover at least **lead time demand** (average daily sales × lead time in days) plus a small buffer (e.g. 20%) for spikes.
- **Safety stock:** For bestsellers or long lead-time items, keep 1–2 weeks of extra stock above the reorder-point level. Don’t overdo it on slow movers; we’re not a warehouse.

## Lead times

- Use **realistic lead times** from our suppliers (in days). If a supplier says “5–7 business days,” use 7 for reorder math so we don’t run out during delays.
- Update lead times when a supplier consistently ships faster or slower. Recheck every quarter.

## Counts and accuracy

- **Cycle counts:** Count a few SKUs each week (e.g. top 20 by value or by velocity). Fix discrepancies in our system the same day. Full physical counts at least twice a year (e.g. pre–Black Friday and mid-year).
- **After receiving:** Reconcile every PO to the packing slip and to what we actually put away. Adjust system quantity before we list more or ship more.
- **Returns and damages:** When we receive a return or write off damaged/expired stock, adjust inventory in **all** channels that sell that SKU. One source of truth; sync daily if using tools.

## Omnichannel rules

- **Single pool of stock:** We sell from one quantity per SKU. Listings (Shopify, Amazon, eBay, Etsy, in-store) must all deduct from that pool when an order is placed or when we mark “shipped.” No channel should sell more than we have.
- **Reserve on order, not on ship:** When an order is placed (any channel), reserve that quantity immediately so the same unit isn’t sold twice. If we only deduct at ship, we risk overselling during the gap.
- **Sync frequency:** If we use a tool, sync at least daily. During peak or flash sales, consider hourly or real-time sync for high-velocity SKUs.

## Edge cases

- **Allocated vs available:** If we allocate stock to a specific channel (e.g. “50 units for Amazon only”), track that separately. Our default is one pool; only use allocation if we have a clear reason (e.g. FBA vs FBM).
- **Pre-orders and backorders:** We don’t allow backorders unless we explicitly turn them on for a SKU. Pre-orders must have an expected date and a clear policy (e.g. “ships by X; refund if we can’t meet it”).
- **Discontinued or seasonal:** When we stop selling a SKU, set quantity to 0 and remove or end listings in every channel. Don’t leave “ghost” stock that can still be ordered.
- **Kits and bundles:** If a “product” is a kit of multiple SKUs, either (a) create a virtual SKU and deduct components when the kit is sold, or (b) sell only the components and don’t oversell any of them. Never sell a kit if we’re short on one component.

## Who does what

- **Buyer/ops:** Set reorder points, lead times, and safety stock; place POs; reconcile receipts.
- **Listings:** Ensure every live listing is tied to the correct SKU and that sales update the same inventory pool.
- **Customer service:** When issuing a refund or replacement, confirm whether we’re getting the unit back. If not, adjust inventory (and consider restock fee per refund policy).

Review this doc when onboarding new channels or new team members. Update when we change tools or processes.
