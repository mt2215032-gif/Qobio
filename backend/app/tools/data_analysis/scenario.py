"""What-if simulation on observed sales.

The simulation applies the user's assumptions to an observed baseline. It
does NOT model how customers react to a price change: the volume change is
an explicit user assumption, shown next to every result.
"""

from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from app.tools.data_analysis.metrics import Prepared, money, pct


class ScenarioInput(BaseModel):
    price_change_pct: float = Field(default=0, ge=-90, le=300)
    volume_change_pct: float = Field(default=0, ge=-100, le=500)
    unit_cost_change_pct: float = Field(default=0, ge=-90, le=300)
    basis: Literal["last_30_days", "full_period"] = "last_30_days"
    product: str | None = Field(default=None, max_length=120)


def run_scenario(prep: Prepared, params: ScenarioInput) -> dict[str, Any]:
    df = prep.frame
    end = df["date"].max()
    if params.basis == "last_30_days":
        df = df[df["date"] > end - pd.Timedelta(days=30)]
    if params.product:
        if "product" not in df.columns:
            return {"status": "rejected", "reason": "no_product_column"}
        df = df[df["product"] == params.product]
    if df.empty:
        return {"status": "rejected", "reason": "no_rows_in_basis"}

    p, v, c = params.price_change_pct / 100, params.volume_change_pct / 100, params.unit_cost_change_pct / 100
    revenue = float(df["revenue"].sum())
    new_revenue = revenue * (1 + p) * (1 + v)
    result: dict[str, Any] = {
        "status": "ok",
        "basis": {
            "type": params.basis,
            "start": df["date"].min().date().isoformat(),
            "end": df["date"].max().date().isoformat(),
            "rows": int(len(df)),
            "product": params.product,
        },
        "assumptions": {
            "price_change_pct": params.price_change_pct,
            "volume_change_pct": params.volume_change_pct,
            "unit_cost_change_pct": params.unit_cost_change_pct,
            "volume_is_assumed": True,
        },
        "formulas": {
            "revenue": "baseline revenue × (1 + price change) × (1 + volume change)",
            "cost": "baseline cost × (1 + volume change) × (1 + unit cost change)",
            "gross_profit": "revenue − cost",
        },
        "baseline": {"revenue": money(revenue)},
        "scenario": {"revenue": money(new_revenue)},
        "change": {"revenue": money(new_revenue - revenue), "revenue_pct": pct(new_revenue - revenue, revenue)},
    }
    if "cost" in df.columns and df["cost"].notna().all():
        cost = float(df["cost"].sum())
        new_cost = cost * (1 + v) * (1 + c)
        gross, new_gross = revenue - cost, new_revenue - new_cost
        result["baseline"].update(cost=money(cost), gross_profit=money(gross), gross_margin_pct=pct(gross, revenue))
        result["scenario"].update(
            cost=money(new_cost), gross_profit=money(new_gross), gross_margin_pct=pct(new_gross, new_revenue)
        )
        result["change"].update(gross_profit=money(new_gross - gross), gross_profit_pct=pct(new_gross - gross, abs(gross)))
        if p != 0 and v == 0:
            result["break_even_volume_change_pct"] = _break_even_volume(revenue, cost, p, c)
    else:
        result["profit_unavailable_reason"] = prep.cost_unavailable_reason or "cost_values_missing"
    result["caveat"] = (
        "This is arithmetic on your assumptions, not a prediction. Price changes usually change how "
        "much customers buy; set the volume change to reflect what you expect."
    )
    return result


def _break_even_volume(revenue: float, cost: float, p: float, c: float) -> float | None:
    """Volume change at which gross profit equals the baseline after a price change."""
    gross = revenue - cost
    per_unit_scale = revenue * (1 + p) - cost * (1 + c)
    if per_unit_scale <= 0:
        return None
    return round(100 * (gross / per_unit_scale - 1), 1)
