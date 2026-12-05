"""Deterministic sales, profitability and inventory metrics.

Formulas (documented in the result's `lineage` section):
  revenue      = mapped revenue column, or quantity × unit_price
  cost         = mapped total_cost column, or unit_cost × quantity
  gross profit = revenue − cost   (only on rows that have both)
  net profit   = NOT computed: operating expenses are not in a sales file.

Rows with an unreadable date or revenue are excluded and counted.
"""

import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np
import pandas as pd

from app.tools.data_analysis.profiling import parse_dates, to_numeric

RESULT_VERSION = 1
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def clean_label(value: Any, limit: int = 80) -> str:
    """Normalises a label that came from user data (product, category…)."""
    text = _CONTROL.sub(" ", str(value))
    text = " ".join(text.split())
    return text[:limit] if text else "(blank)"


def money(x: float) -> float:
    return round(float(x), 2) + 0.0  # + 0.0 normalises -0.0 to 0.0


def pct(numerator: float, denominator: float) -> float | None:
    if denominator == 0 or np.isnan(denominator):
        return None
    return round(100.0 * float(numerator) / float(denominator), 1)


@dataclass
class Prepared:
    frame: pd.DataFrame
    mapping: dict[str, str]
    revenue_source: str
    cost_source: str | None
    cost_unavailable_reason: str | None
    rows_total: int
    excluded: dict[str, int]
    warnings: list[dict[str, Any]] = field(default_factory=list)

    @property
    def has(self) -> set[str]:
        return set(self.frame.columns)


def prepare(raw: pd.DataFrame, mapping: dict[str, str], date_format: str | None = None) -> Prepared:
    out = pd.DataFrame(index=raw.index)
    warnings: list[dict[str, Any]] = []

    out["date"] = parse_dates(raw[mapping["date"]], date_format).values
    for role in ("quantity", "unit_price", "unit_cost", "total_cost", "stock_on_hand"):
        if role in mapping:
            out[role] = to_numeric(raw[mapping[role]])
    for role in ("product", "category", "customer", "order_id"):
        if role in mapping:
            out[role] = raw[mapping[role]].map(lambda v: clean_label(v) if pd.notna(v) else None)

    if "revenue" in mapping:
        out["revenue"] = to_numeric(raw[mapping["revenue"]])
        revenue_source = "revenue_column"
        if {"quantity", "unit_price"} <= set(out.columns):
            implied = out["quantity"] * out["unit_price"]
            both = out["revenue"].notna() & implied.notna() & (out["revenue"].abs() > 0)
            differs = (abs(out.loc[both, "revenue"] - implied[both]) / out.loc[both, "revenue"].abs()) > 0.02
            if both.sum() and differs.mean() > 0.1:
                warnings.append(
                    {
                        "code": "revenue_differs_from_quantity_x_price",
                        "count": int(differs.sum()),
                        "explanation": "The revenue column often differs from quantity × price "
                        "(discounts, taxes or delivery fees?). The revenue column was used.",
                    }
                )
    else:
        out["revenue"] = out["quantity"] * out["unit_price"]
        revenue_source = "quantity_x_unit_price"

    cost_source = None
    cost_reason = None
    if "total_cost" in out.columns:
        out["cost"] = out["total_cost"]
        cost_source = "total_cost_column"
    elif "unit_cost" in out.columns and "quantity" in out.columns:
        out["cost"] = out["unit_cost"] * out["quantity"]
        cost_source = "unit_cost_x_quantity"
    elif "unit_cost" in out.columns:
        cost_reason = "unit_cost_without_quantity"
    else:
        cost_reason = "no_cost_column"

    rows_total = len(out)
    bad_date = out["date"].isna()
    bad_revenue = out["revenue"].isna() & ~bad_date
    excluded = {"invalid_date": int(bad_date.sum()), "invalid_revenue": int(bad_revenue.sum())}
    out = out[~bad_date & ~bad_revenue].copy()

    negative = int((out["revenue"] < 0).sum())
    if negative:
        warnings.append(
            {
                "code": "negative_revenue_rows",
                "count": negative,
                "explanation": "Rows with negative revenue (likely returns) are included in totals.",
            }
        )
    duplicates = int(raw.duplicated().sum())
    if duplicates:
        warnings.append(
            {
                "code": "duplicate_rows_included",
                "count": duplicates,
                "explanation": "Identical rows were kept; if they are accidental copies, totals are overstated.",
            }
        )
    return Prepared(
        frame=out,
        mapping=mapping,
        revenue_source=revenue_source,
        cost_source=cost_source,
        cost_unavailable_reason=cost_reason,
        rows_total=rows_total,
        excluded=excluded,
        warnings=warnings,
    )


def choose_granularity(span_days: int) -> str:
    if span_days >= 120:
        return "month"
    if span_days >= 21:
        return "week"
    return "day"


def period_start(dates: pd.Series, granularity: str) -> pd.Series:
    if granularity == "month":
        return dates.dt.to_period("M").dt.start_time
    if granularity == "week":  # weeks start on Saturday, as the working week does in Egypt
        return (dates - pd.to_timedelta((dates.dt.day_of_week - 5) % 7, unit="D")).dt.normalize()
    return dates.dt.normalize()


def period_end(start: pd.Timestamp, granularity: str) -> pd.Timestamp:
    if granularity == "month":
        return (start + pd.offsets.MonthEnd(0)).normalize()
    if granularity == "week":
        return start + pd.Timedelta(days=6)
    return start


def period_label(start: pd.Timestamp, granularity: str) -> str:
    return start.strftime("%Y-%m") if granularity == "month" else start.strftime("%Y-%m-%d")


def revenue_series(prep: Prepared, granularity: str) -> pd.DataFrame:
    """Revenue per period with missing periods filled with zero.

    Returns columns: start, revenue, units, transactions, complete."""
    df = prep.frame
    first, last = df["date"].min().normalize(), df["date"].max().normalize()
    starts = period_start(df["date"], granularity)
    grouped = df.groupby(starts)
    table = pd.DataFrame({"revenue": grouped["revenue"].sum()})
    if "quantity" in df.columns:
        table["units"] = grouped["quantity"].sum()
    table["transactions"] = grouped["order_id"].nunique() if "order_id" in df.columns else grouped.size()

    freq = {"month": "MS", "week": "7D", "day": "D"}[granularity]
    full = pd.date_range(table.index.min(), table.index.max(), freq=freq)
    table = table.reindex(full, fill_value=0)
    table.index.name = "start"
    table = table.reset_index()
    table["complete"] = [start >= first and period_end(start, granularity) <= last for start in table["start"]]
    return table


def _group_summary(df: pd.DataFrame, key: str, total_revenue: float, limit: int) -> list[dict[str, Any]]:
    g = df.groupby(key, dropna=False)
    summary = pd.DataFrame({"revenue": g["revenue"].sum(), "rows": g.size()})
    if "quantity" in df.columns:
        summary["units"] = g["quantity"].sum()
    summary = summary.sort_values("revenue", ascending=False).head(limit)
    items = []
    for name, row in summary.iterrows():
        item = {
            "name": clean_label(name if name is not None else "(blank)"),
            "revenue": money(row["revenue"]),
            "share_pct": pct(row["revenue"], total_revenue),
            "rows": int(row["rows"]),
        }
        if "units" in summary.columns:
            item["units"] = money(row["units"])
        items.append(item)
    return items


def compute_overview(prep: Prepared) -> dict[str, Any]:
    df = prep.frame
    if df.empty:
        return {"version": RESULT_VERSION, "status": "no_usable_rows", "excluded": prep.excluded}

    first, last = df["date"].min(), df["date"].max()
    span_days = int((last.normalize() - first.normalize()).days) + 1
    granularity = choose_granularity(span_days)
    total_revenue = float(df["revenue"].sum())
    transactions = int(df["order_id"].nunique()) if "order_id" in df.columns else int(len(df))

    totals: dict[str, Any] = {
        "revenue": money(total_revenue),
        "transactions": transactions,
        "transactions_basis": "order_id" if "order_id" in df.columns else "rows",
        "avg_transaction_value": money(total_revenue / transactions) if transactions else None,
        "avg_daily_revenue": money(total_revenue / span_days),
        "rows_used": int(len(df)),
    }
    if "quantity" in df.columns:
        totals["units"] = money(df["quantity"].sum())
    if "product" in df.columns:
        totals["products"] = int(df["product"].nunique())

    series = revenue_series(prep, granularity)
    by_period = [
        {
            "period": period_label(r.start, granularity),
            "revenue": money(r.revenue),
            "transactions": int(r.transactions),
            "complete": bool(r.complete),
            **({"units": money(r.units)} if "units" in series.columns else {}),
        }
        for r in series.itertuples()
    ]

    complete = series[series["complete"]]
    comparison: dict[str, Any]
    if len(complete) >= 2:
        cur, prev = complete.iloc[-1], complete.iloc[-2]
        comparison = {
            "status": "ok",
            "current_period": period_label(cur.start, granularity),
            "previous_period": period_label(prev.start, granularity),
            "current_revenue": money(cur.revenue),
            "previous_revenue": money(prev.revenue),
            "change_pct": pct(cur.revenue - prev.revenue, prev.revenue),
        }
    else:
        comparison = {"status": "not_enough_complete_periods", "complete_periods": int(len(complete))}

    weekday = df.groupby(df["date"].dt.day_of_week)["revenue"].sum()
    day_counts = pd.Series(pd.date_range(first.normalize(), last.normalize(), freq="D").day_of_week).value_counts()
    by_weekday = [
        {
            "weekday": int(d),
            "revenue": money(weekday.get(d, 0.0)),
            "avg_per_day": money(weekday.get(d, 0.0) / day_counts.get(d, 1)),
        }
        for d in range(7)
    ]

    result: dict[str, Any] = {
        "version": RESULT_VERSION,
        "status": "ok",
        "period": {
            "start": first.date().isoformat(),
            "end": last.date().isoformat(),
            "days": span_days,
            "granularity": granularity,
        },
        "totals": totals,
        "by_period": by_period,
        "comparison": comparison,
        "by_weekday": by_weekday,
    }

    if "product" in df.columns:
        products = df.groupby("product")["revenue"].sum().sort_values(ascending=False)
        positive = products[products > 0]
        cumulative = positive.cumsum() / positive.sum() if positive.sum() > 0 else positive
        result["products"] = {
            "count": int(products.size),
            "top": _group_summary(df, "product", total_revenue, 10),
            "products_for_80pct_revenue": int((cumulative < 0.8).sum() + 1) if len(positive) else 0,
        }
    if "category" in df.columns:
        result["categories"] = _group_summary(df, "category", total_revenue, 20)
    if "customer" in df.columns:
        visits = df.groupby("customer")["date"].apply(lambda s: s.dt.normalize().nunique())
        result["customers"] = {
            "count": int(visits.size),
            "repeat_customers": int((visits > 1).sum()),
            "repeat_share_pct": pct((visits > 1).sum(), visits.size),
        }

    result["profitability"] = compute_profitability(prep)
    result["inventory"] = compute_inventory(prep, last)
    result["data_notes"] = {"rows_total": prep.rows_total, "excluded": prep.excluded, "warnings": prep.warnings}
    result["lineage"] = {
        "columns": prep.mapping,
        "revenue_formula": "revenue column" if prep.revenue_source == "revenue_column" else "quantity × unit_price",
        "cost_formula": {"total_cost_column": "total cost column", "unit_cost_x_quantity": "unit_cost × quantity", None: None}[
            prep.cost_source
        ],
        "period_granularity": granularity,
        "week_starts_on": "saturday" if granularity == "week" else None,
    }
    return result


def compute_profitability(prep: Prepared) -> dict[str, Any]:
    df = prep.frame
    net = {"status": "not_computable", "reason": "operating_expenses_not_in_dataset"}
    if "cost" not in df.columns:
        required = (
            ["unit_cost and quantity, or total_cost"]
            if prep.cost_unavailable_reason == "no_cost_column"
            else ["quantity (to multiply unit cost)"]
        )
        return {"status": "unavailable", "reason": prep.cost_unavailable_reason, "required": required, "net_profit": net}

    covered = df[df["cost"].notna()]
    coverage = len(covered) / len(df) if len(df) else 0
    if covered.empty:
        return {"status": "unavailable", "reason": "cost_values_missing", "required": ["cost values"], "net_profit": net}
    revenue = float(covered["revenue"].sum())
    cost = float(covered["cost"].sum())
    gross = revenue - cost

    by_product = []
    negative_products = []
    if "product" in covered.columns:
        g = covered.groupby("product").agg(revenue=("revenue", "sum"), cost=("cost", "sum"))
        g["gross_profit"] = g["revenue"] - g["cost"]
        g["margin_pct"] = np.where(g["revenue"] != 0, 100 * g["gross_profit"] / g["revenue"], np.nan)
        material = g[g["revenue"].abs() >= 0.01 * abs(revenue)] if revenue else g
        for name, row in material.sort_values("gross_profit", ascending=False).iterrows():
            by_product.append(
                {
                    "name": name,
                    "revenue": money(row.revenue),
                    "cost": money(row.cost),
                    "gross_profit": money(row.gross_profit),
                    "margin_pct": None if np.isnan(row.margin_pct) else round(float(row.margin_pct), 1),
                }
            )
        for name, row in g[g["gross_profit"] < 0].sort_values("gross_profit").head(10).iterrows():
            negative_products.append({"name": name, "gross_profit": money(row.gross_profit), "revenue": money(row.revenue)})

    return {
        "status": "ok" if coverage >= 0.95 else "partial",
        "coverage_pct": round(100 * coverage, 1),
        "revenue_covered": money(revenue),
        "cost": money(cost),
        "gross_profit": money(gross),
        "gross_margin_pct": pct(gross, revenue),
        "by_product": by_product[:5] + (by_product[-5:] if len(by_product) > 10 else by_product[5:10]),
        "negative_margin_products": negative_products,
        "net_profit": net,
    }


def compute_inventory(prep: Prepared, dataset_end: pd.Timestamp) -> dict[str, Any]:
    df = prep.frame
    missing = [r for r in ("product", "quantity") if r not in df.columns]
    if missing:
        return {"status": "unavailable", "reason": "missing_columns", "required": missing}
    span_days = int((df["date"].max().normalize() - df["date"].min().normalize()).days) + 1
    if span_days < 28:
        return {"status": "unavailable", "reason": "insufficient_history", "required_days": 28, "days": span_days}

    weeks = span_days / 7
    week_index = (df["date"] - df["date"].min()).dt.days // 7
    total_weeks = int(week_index.max()) + 1
    g = df.groupby("product")
    stats = pd.DataFrame(
        {
            "units": g["quantity"].sum(),
            "active_weeks": week_index.groupby(df["product"]).nunique(),
            "last_sale": g["date"].max(),
        }
    )
    stats["units_per_week"] = stats["units"] / weeks
    stats["active_share"] = stats["active_weeks"] / total_weeks
    stats["days_since_last_sale"] = (dataset_end.normalize() - stats["last_sale"].dt.normalize()).dt.days

    ranked = stats.sort_values("units_per_week", ascending=False)
    n_fast = max(1, int(np.ceil(0.2 * len(ranked))))
    fast = [
        {"name": name, "units_per_week": round(float(r.units_per_week), 2), "active_weeks_pct": round(100 * r.active_share, 1)}
        for name, r in ranked.head(min(n_fast, 5)).iterrows()
    ]
    slow_mask = (stats["days_since_last_sale"] >= 30) | (
        (stats["units_per_week"] <= stats["units_per_week"].quantile(0.2)) & (stats["active_share"] < 0.25)
    )
    slow = [
        {
            "name": name,
            "units_per_week": round(float(r.units_per_week), 2),
            "days_since_last_sale": int(r.days_since_last_sale),
            "active_weeks_pct": round(100 * r.active_share, 1),
        }
        for name, r in stats[slow_mask].sort_values("units_per_week").head(10).iterrows()
    ]

    result: dict[str, Any] = {
        "status": "ok",
        "weeks_observed": total_weeks,
        "fast_movers": fast,
        "slow_movers": slow,
        "method": "Velocity = units sold ÷ weeks in the data. Slow = no sale in the last 30 days, "
        "or bottom-20% velocity with sales in fewer than 25% of weeks.",
    }

    if "stock_on_hand" in df.columns and df["stock_on_hand"].notna().any():
        recent = df[df["date"] > dataset_end - pd.Timedelta(days=28)]
        daily = recent.groupby("product")["quantity"].sum() / 28
        latest_stock = df.dropna(subset=["stock_on_hand"]).sort_values("date").groupby("product")["stock_on_hand"].last()
        risks, excess = [], []
        for name, stock in latest_stock.items():
            rate = float(daily.get(name, 0.0))
            if rate > 0:
                cover = float(stock) / rate
                if cover < 14:
                    risks.append(
                        {
                            "name": name,
                            "stock_on_hand": money(stock),
                            "avg_daily_units": round(rate, 2),
                            "days_of_cover": round(cover, 1),
                        }
                    )
                elif cover > 120:
                    excess.append({"name": name, "stock_on_hand": money(stock), "days_of_cover": round(cover, 1)})
            elif stock > 0:
                excess.append({"name": name, "stock_on_hand": money(stock), "days_of_cover": None})
        result["stock"] = {
            "status": "ok",
            "stockout_risk": sorted(risks, key=lambda r: r["days_of_cover"])[:10],
            "excess_stock": excess[:10],
            "method": "Days of cover = latest stock on hand ÷ average daily units over the last 28 days.",
        }
    else:
        result["stock"] = {"status": "unavailable", "reason": "no_stock_column", "required": ["stock_on_hand"]}
    return result
