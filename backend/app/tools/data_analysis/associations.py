"""Products bought together (market-basket pairs).

An order is the set of distinct products sharing an order id. For a pair A, B over N orders:
  support    = orders with both ÷ N
  confidence = orders with both ÷ orders with A          ("of orders with A, how many had B")
  lift       = confidence ÷ (orders with B ÷ N)          (> 1: together more often than chance)

Evidence rules: a pair is reported only if it appears in at least MIN_PAIR_ORDERS orders and has
lift ≥ MIN_LIFT. Each rule is also checked on a time-ordered holdout (the latest HOLDOUT_SHARE of
orders, which were not used to find it) and the holdout confidence is shown next to B's baseline
rate in those orders, so a rule that does not hold up is visible.

Availability: when a stock column exists, a suggested product with zero latest stock is marked
out of stock; otherwise a product with no sale in the last 30 days is marked "not sold recently".
Association is not causation: suggesting B with A is not shown to increase sales.
"""

from collections import Counter
from itertools import combinations
from typing import Any

import pandas as pd

from app.tools.data_analysis.metrics import Prepared, pct

MIN_ORDERS = 200
MIN_MULTI_ITEM_ORDERS = 50
MIN_PAIR_ORDERS = 10
MIN_LIFT = 1.2
MAX_ITEMS_PER_ORDER = 30
HOLDOUT_SHARE = 0.2
TOP_RULES = 20


def _baskets(df: pd.DataFrame) -> pd.DataFrame:
    days = df.groupby("order_id")["date"].min()
    items = df[["order_id", "product"]].drop_duplicates().groupby("order_id")["product"].agg(frozenset)
    return pd.DataFrame({"day": days, "items": items}).sort_values("day", kind="stable")


def _count(baskets: pd.Series) -> tuple[Counter, Counter, int]:
    single: Counter = Counter()
    pairs: Counter = Counter()
    skipped = 0
    for items in baskets:
        single.update(items)
        if len(items) > MAX_ITEMS_PER_ORDER:
            skipped += 1
            continue
        pairs.update(combinations(sorted(items), 2))
    return single, pairs, skipped


def compute_associations(prep: Prepared) -> dict[str, Any]:
    df = prep.frame
    missing = [r for r in ("order_id", "product") if r not in df.columns]
    if missing:
        return {
            "status": "rejected",
            "reason": "missing_columns",
            "required": missing,
            "explanation": "Products bought together needs an order (invoice) number and a product on each line.",
        }
    df = df[df["order_id"].notna() & df["product"].notna() & (df["revenue"] > 0)]
    baskets = _baskets(df)
    n = len(baskets)
    sizes = baskets["items"].map(len)
    multi = int((sizes >= 2).sum())
    if n < MIN_ORDERS or multi < MIN_MULTI_ITEM_ORDERS:
        return {
            "status": "rejected",
            "reason": "too_few_orders" if n < MIN_ORDERS else "too_few_multi_item_orders",
            "orders": n,
            "multi_item_orders": multi,
            "required_orders": MIN_ORDERS,
            "required_multi_item_orders": MIN_MULTI_ITEM_ORDERS,
            "explanation": "Pairs can only be found when many orders contain more than one product. "
            "If each line of your file has its own invoice number, the file has no baskets to compare.",
        }

    split = int(n * (1 - HOLDOUT_SHARE))
    train, test = baskets["items"].iloc[:split], baskets["items"].iloc[split:]
    single, pairs, skipped = _count(train)
    n_train = len(train)
    test_single, test_pairs, _ = _count(test)
    n_test = len(test)

    end = df["date"].max()
    recent = set(df.loc[df["date"] > end - pd.Timedelta(days=30), "product"])
    stock: dict[str, float] = {}
    if "stock_on_hand" in df.columns and df["stock_on_hand"].notna().any():
        stock = df.dropna(subset=["stock_on_hand"]).sort_values("date").groupby("product")["stock_on_hand"].last().to_dict()

    def availability(product: str) -> str:
        if stock:
            if product not in stock:
                return "unknown"
            return "in_stock" if stock[product] > 0 else "out_of_stock"
        return "sold_recently" if product in recent else "not_sold_recently"

    rules = []
    for (a, b), both in pairs.items():
        if both < MIN_PAIR_ORDERS:
            continue
        for x, y in ((a, b), (b, a)):
            confidence = both / single[x]
            lift = confidence / (single[y] / n_train)
            if lift < MIN_LIFT:
                continue
            t_x = test_single.get(x, 0)
            t_both = test_pairs.get(tuple(sorted((x, y))), 0)
            rules.append(
                {
                    "if_bought": x,
                    "also_bought": y,
                    "orders_together": both,
                    "support_pct": round(100 * both / n_train, 2),
                    "confidence_pct": round(100 * confidence, 1),
                    "baseline_pct": round(100 * single[y] / n_train, 1),
                    "lift": round(lift, 2),
                    "holdout": {
                        "orders_with_first": t_x,
                        "confidence_pct": pct(t_both, t_x),
                        "baseline_pct": pct(test_single.get(y, 0), n_test),
                    },
                    "suggested_availability": availability(y),
                }
            )
    for r in rules:
        h = r["holdout"]
        if h["orders_with_first"] < MIN_PAIR_ORDERS or h["confidence_pct"] is None:
            r["holdout_verdict"] = "too_few_holdout_orders"
        elif h["baseline_pct"] is not None and h["confidence_pct"] > h["baseline_pct"] * MIN_LIFT:
            r["holdout_verdict"] = "held_up"
        else:
            r["holdout_verdict"] = "did_not_hold_up"

    order = {"held_up": 0, "too_few_holdout_orders": 1, "did_not_hold_up": 2}
    rules.sort(key=lambda r: (order[r["holdout_verdict"]], -r["lift"], -r["orders_together"]))
    shown = rules[:TOP_RULES]
    return {
        "status": "ok",
        "orders": n,
        "multi_item_orders": multi,
        "multi_item_share_pct": pct(multi, n),
        "avg_products_per_order": round(float(sizes.mean()), 2),
        "training_orders": n_train,
        "holdout_orders": n_test,
        "holdout_from": baskets["day"].iloc[split].date().isoformat() if n_test else None,
        "orders_skipped_too_large": skipped,
        "rules_found": len(rules),
        "rules": shown,
        "held_up": sum(1 for r in shown if r["holdout_verdict"] == "held_up"),
        "thresholds": {"min_orders_together": MIN_PAIR_ORDERS, "min_lift": MIN_LIFT},
        "method": "Pairs counted on the earlier 80% of orders; each pair re-checked on the latest 20%.",
        "limitations": [
            "Bought together does not mean one causes the other; placing them together or bundling them "
            "is a test to try, not a guaranteed sales increase.",
            "Profitability is not considered here; check the margin of both products before discounting a bundle.",
        ],
    }
