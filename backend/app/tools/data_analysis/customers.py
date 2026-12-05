"""Customer activity: RFM segments and a transparent "lapsing" baseline.

RFM (computed at the last date in the data)
  recency   = days since the customer's last purchase
  frequency = number of distinct purchase days (or orders when an order id is mapped)
  monetary  = total revenue from the customer
Each is scored 1–5 by rank within this dataset (5 = best: most recent, most frequent, highest
spend). Segments are fixed, readable rules on those scores (see SEGMENT_RULES), so every
customer's segment can be explained. They describe the data; they are not "true" customer types.

Lapsing baseline (not a churn prediction)
  For customers with at least MIN_VISITS purchases, the usual gap is the median number of days
  between their purchases. A customer is "overdue" when the time since their last purchase is
  more than LAPSE_FACTOR × their usual gap and at least MIN_SILENCE_DAYS. Customers with fewer
  purchases have no established rhythm and are never flagged.

Evaluation
  The rule is replayed at a past cutoff (HOLDOUT_DAYS before the end) using only data up to the
  cutoff, then checked against what happened after it: a flagged customer counts as correct if
  they did not buy again in the holdout window. Precision and recall are reported next to the
  base rate (share of eligible customers who did not return), so the reader can see whether the
  rule is better than guessing.
"""

from typing import Any

import numpy as np
import pandas as pd

from app.tools.data_analysis.metrics import Prepared, money, pct

MIN_CUSTOMERS = 20
MIN_VISITS = 3
LAPSE_FACTOR = 2.0
MIN_SILENCE_DAYS = 21
HOLDOUT_DAYS = 60
MIN_HISTORY_FOR_EVAL = 150  # days of data before the cutoff

# (segment, rule on scores r, f, m). First match wins; order matters.
SEGMENT_RULES: list[tuple[str, str]] = [
    ("champions", "r >= 4 and f >= 4"),
    ("loyal", "r >= 3 and f >= 4"),
    ("new_or_occasional", "r >= 4 and f <= 2"),
    ("at_risk", "r <= 2 and f >= 3"),
    ("hibernating", "r <= 2 and f <= 2"),
    ("regular", "otherwise"),
]


def _score(values: pd.Series, higher_is_better: bool) -> pd.Series:
    """1–5 by percentile rank; ties share a rank so equal customers get equal scores."""
    ranks = values.rank(method="average", pct=True, ascending=higher_is_better)
    return np.ceil(ranks * 5).clip(1, 5).astype(int)


def _segment(r: int, f: int) -> str:
    if r >= 4 and f >= 4:
        return "champions"
    if r >= 3 and f >= 4:
        return "loyal"
    if r >= 4 and f <= 2:
        return "new_or_occasional"
    if r <= 2 and f >= 3:
        return "at_risk"
    if r <= 2 and f <= 2:
        return "hibernating"
    return "regular"


def _visits(df: pd.DataFrame) -> pd.DataFrame:
    """One row per purchase event: an order when order ids exist, else a customer-day."""
    key = ["customer", "order_id"] if "order_id" in df.columns else ["customer", "day"]
    frame = df.assign(day=df["date"].dt.normalize())
    return frame.groupby(key, as_index=False).agg(day=("day", "min"), revenue=("revenue", "sum"))


def _lapsing(visits: pd.DataFrame, as_of: pd.Timestamp) -> pd.DataFrame:
    """Per customer: purchases, usual gap, days silent, overdue flag (only when eligible)."""
    rows = []
    for customer, g in visits.groupby("customer"):
        days = np.sort(g["day"].drop_duplicates().to_numpy())
        silent = int((as_of - pd.Timestamp(days[-1])).days)
        n = len(days)
        if n >= MIN_VISITS:
            gaps = np.diff(days).astype("timedelta64[D]").astype(int)
            usual = float(np.median(gaps))
            overdue = silent > LAPSE_FACTOR * usual and silent >= MIN_SILENCE_DAYS
        else:
            usual, overdue = None, False
        rows.append({"customer": customer, "purchases": n, "usual_gap_days": usual, "days_silent": silent, "overdue": overdue})
    return pd.DataFrame(rows).set_index("customer")


def _evaluate(visits: pd.DataFrame, end: pd.Timestamp) -> dict[str, Any]:
    start = visits["day"].min()
    cutoff = end - pd.Timedelta(days=HOLDOUT_DAYS)
    if (cutoff - start).days < MIN_HISTORY_FOR_EVAL:
        return {
            "status": "not_evaluated",
            "reason": "insufficient_history",
            "required_days": MIN_HISTORY_FOR_EVAL + HOLDOUT_DAYS,
            "days": int((end - start).days) + 1,
        }
    past = visits[visits["day"] <= cutoff]
    future_buyers = set(visits.loc[visits["day"] > cutoff, "customer"])
    state = _lapsing(past, cutoff)
    eligible = state[state["purchases"] >= MIN_VISITS]
    if len(eligible) < MIN_CUSTOMERS:
        return {"status": "not_evaluated", "reason": "too_few_eligible_customers", "eligible": int(len(eligible))}
    did_not_return = ~eligible.index.isin(future_buyers)
    flagged = eligible["overdue"].to_numpy()
    tp = int((flagged & did_not_return).sum())
    fp = int((flagged & ~did_not_return).sum())
    fn = int((~flagged & did_not_return).sum())
    return {
        "status": "ok",
        "cutoff": cutoff.date().isoformat(),
        "holdout_days": HOLDOUT_DAYS,
        "eligible_customers": int(len(eligible)),
        "flagged": int(flagged.sum()),
        "did_not_return": int(did_not_return.sum()),
        "base_rate_pct": pct(did_not_return.sum(), len(eligible)),
        "precision_pct": pct(tp, tp + fp),
        "recall_pct": pct(tp, tp + fn),
        "definition": f"Correct = a flagged customer made no purchase in the {HOLDOUT_DAYS} days after the cutoff.",
    }


def compute_customers(prep: Prepared) -> dict[str, Any]:
    df = prep.frame
    if "customer" not in df.columns:
        return {
            "status": "rejected",
            "reason": "no_customer_column",
            "required": ["customer"],
            "explanation": "Customer analysis needs a column that identifies the customer on each sale.",
        }
    known = df[df["customer"].notna() & (df["customer"] != "(blank)")]
    unknown_rows = int(len(df) - len(known))
    n_customers = int(known["customer"].nunique())
    if n_customers < MIN_CUSTOMERS:
        return {
            "status": "rejected",
            "reason": "too_few_customers",
            "customers": n_customers,
            "required_customers": MIN_CUSTOMERS,
            "explanation": f"Segmentation needs at least {MIN_CUSTOMERS} identified customers; the data has {n_customers}.",
        }

    end = known["date"].max().normalize()
    visits = _visits(known)
    per = visits.groupby("customer").agg(
        last=("day", "max"), first=("day", "min"), frequency=("day", "size"), monetary=("revenue", "sum")
    )
    per["recency_days"] = (end - per["last"]).dt.days
    per["r"] = _score(-per["recency_days"], higher_is_better=True)
    per["f"] = _score(per["frequency"], higher_is_better=True)
    per["m"] = _score(per["monetary"], higher_is_better=True)
    per["segment"] = [_segment(r, f) for r, f in zip(per["r"], per["f"], strict=True)]
    lapse = _lapsing(visits, end)
    per = per.join(lapse[["usual_gap_days", "days_silent", "overdue", "purchases"]])

    total_revenue = float(per["monetary"].sum())
    segments = []
    for name, _ in SEGMENT_RULES:
        g = per[per["segment"] == name]
        segments.append(
            {
                "segment": name,
                "customers": int(len(g)),
                "share_pct": pct(len(g), len(per)),
                "revenue": money(g["monetary"].sum()),
                "revenue_share_pct": pct(g["monetary"].sum(), total_revenue),
                "median_recency_days": None if g.empty else int(g["recency_days"].median()),
                "median_frequency": None if g.empty else float(g["frequency"].median()),
            }
        )

    ranked = per["monetary"].sort_values(ascending=False)
    top_n = max(1, int(np.ceil(0.1 * len(ranked))))
    overdue = per[per["overdue"]].sort_values("monetary", ascending=False)
    eligible = int((per["purchases"] >= MIN_VISITS).sum())

    return {
        "status": "ok",
        "as_of": end.date().isoformat(),
        "frequency_basis": "orders" if "order_id" in known.columns else "purchase_days",
        "totals": {
            "customers": n_customers,
            "revenue": money(total_revenue),
            "repeat_customers": int((per["frequency"] > 1).sum()),
            "repeat_share_pct": pct((per["frequency"] > 1).sum(), len(per)),
            "top_10pct_revenue_share_pct": pct(ranked.head(top_n).sum(), total_revenue),
            "rows_without_customer": unknown_rows,
        },
        "segments": segments,
        "segment_rules": [{"segment": s, "rule": r} for s, r in SEGMENT_RULES],
        "lapsing": {
            "eligible_customers": eligible,
            "overdue_customers": int(len(overdue)),
            "overdue_revenue": money(overdue["monetary"].sum()),
            "overdue_revenue_share_pct": pct(overdue["monetary"].sum(), total_revenue),
            "top_overdue": [
                {
                    "customer": str(c),
                    "segment": r.segment,
                    "purchases": int(r.purchases),
                    "revenue": money(r.monetary),
                    "last_purchase": r.last.date().isoformat(),
                    "days_silent": int(r.days_silent),
                    "usual_gap_days": None if pd.isna(r.usual_gap_days) else round(float(r.usual_gap_days), 1),
                }
                for c, r in overdue.head(20).iterrows()
            ],
            "rule": f"Overdue = no purchase for more than {LAPSE_FACTOR:g}× the customer's usual gap between "
            f"purchases and at least {MIN_SILENCE_DAYS} days; only customers with {MIN_VISITS}+ purchases.",
            "evaluation": _evaluate(visits, end),
        },
        "method": "RFM scores 1–5 by rank within this file (5 = most recent / most frequent / highest spend).",
        "limitations": [
            "Overdue does not mean lost: customers may be travelling, buying elsewhere for a while, or "
            "buying on a longer cycle than their history shows.",
            "Segments are relative to this file: a 'champion' here is among the best of these customers, "
            "not by any external standard.",
            "Only purchase behaviour is used; no personal attributes are considered.",
        ],
    }
