"""Reorder planning under a budget, solved as an integer program.

Formulation
  For each product i with expected unmet need over the horizon:
    need_i   = ceil(max(0, daily_demand_i × horizon − stock_i))
    x_i      = units to order (decision variable, integer)
  maximise   Σ benefit_i × x_i
             benefit_i = unit_price_i − unit_cost_i (objective "gross_profit") or unit_price_i ("revenue")
  subject to Σ unit_cost_i × x_i ≤ budget
             ceil(min_coverage × need_i) ≤ x_i ≤ need_i
  Ordering beyond the expected need is not allowed: it would only add stock the estimate does not use.

Inputs estimated from the file (all shown in the result):
  daily_demand = units sold in the last 28 days ÷ 28 (sales, which understate demand if the product
                 ran out; such products are flagged)
  unit_cost    = cost ÷ units over the last 90 days;  unit_price = revenue ÷ units over the last 90 days
  stock        = latest stock-on-hand value

The solver (HiGHS, through scipy.optimize.milp) does the optimisation. Its status is checked: a
plan is called optimal only when the solver proves it; an infeasible problem is reported with the
budget the minimum-coverage constraint would need. The returned plan is re-checked independently.
"""

from typing import Any, Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from scipy.optimize import Bounds, LinearConstraint, milp

from app.tools.data_analysis.metrics import Prepared, money

DEMAND_WINDOW_DAYS = 28
PRICE_WINDOW_DAYS = 90
SOLVER_TIME_LIMIT_S = 10.0
SENSITIVITY = (0.5, 0.75, 1.25, 1.5, 2.0)
_STATUS = {0: "optimal", 1: "time_limit", 2: "infeasible", 3: "unbounded", 4: "solver_error"}


class ReorderInput(BaseModel):
    budget: float = Field(gt=0, le=1e10)
    horizon_days: int = Field(default=30, ge=7, le=90)
    objective: Literal["gross_profit", "revenue"] = "gross_profit"
    min_coverage_pct: float = Field(default=0, ge=0, le=100)


def _inputs(prep: Prepared, horizon: int) -> tuple[pd.DataFrame, dict[str, list[str]]]:
    df = prep.frame
    end = df["date"].max()
    demand_rows = df[df["date"] > end - pd.Timedelta(days=DEMAND_WINDOW_DAYS)]
    price_rows = df[(df["date"] > end - pd.Timedelta(days=PRICE_WINDOW_DAYS)) & (df["quantity"] > 0)]
    stock_rows = df.dropna(subset=["stock_on_hand"]).sort_values("date", kind="stable")

    t = pd.DataFrame({"stock": stock_rows.groupby("product")["stock_on_hand"].last()})
    t["daily_demand"] = demand_rows.groupby("product")["quantity"].sum().reindex(t.index).fillna(0.0) / DEMAND_WINDOW_DAYS
    costed = price_rows[price_rows["cost"].notna()]
    t["unit_cost"] = costed.groupby("product")["cost"].sum() / costed.groupby("product")["quantity"].sum()
    t["unit_price"] = price_rows.groupby("product")["revenue"].sum() / price_rows.groupby("product")["quantity"].sum()
    ran_out = stock_rows[stock_rows["date"] > end - pd.Timedelta(days=DEMAND_WINDOW_DAYS)]
    t["ran_out_recently"] = ran_out.groupby("product")["stock_on_hand"].min().reindex(t.index).le(0).fillna(False)
    t["need"] = np.ceil(np.maximum(0.0, t["daily_demand"] * horizon - t["stock"].clip(lower=0))).astype(int)

    excluded: dict[str, list[str]] = {
        "no_recent_sales": sorted(t.index[t["daily_demand"] <= 0]),
        "stock_covers_horizon": sorted(t.index[(t["daily_demand"] > 0) & (t["need"] == 0)]),
        "missing_cost": sorted(t.index[(t["need"] > 0) & ~(t["unit_cost"] > 0)]),
    }
    candidates = t[(t["need"] > 0) & (t["unit_cost"] > 0) & t["unit_price"].notna()].copy()
    return candidates, excluded


def _solve(benefit: np.ndarray, cost: np.ndarray, lower: np.ndarray, upper: np.ndarray, budget: float):
    return milp(
        c=-benefit,
        constraints=[LinearConstraint(cost[np.newaxis, :], -np.inf, budget)],
        bounds=Bounds(lower, upper),
        integrality=np.ones_like(benefit),
        options={"time_limit": SOLVER_TIME_LIMIT_S},
    )


def optimise_reorder(prep: Prepared, params: ReorderInput) -> dict[str, Any]:
    df = prep.frame
    has_stock = "stock_on_hand" in df.columns and df["stock_on_hand"].notna().any()
    missing = [r for r in ("product", "quantity") if r not in df.columns]
    if not has_stock:
        missing.append("stock_on_hand")
    if "cost" not in df.columns:
        missing.append("unit_cost or total_cost")
    if missing:
        return {
            "status": "rejected",
            "reason": "missing_columns",
            "required": missing,
            "explanation": "A reorder plan needs product, quantity, stock on hand and cost columns.",
        }

    candidates, excluded = _inputs(prep, params.horizon_days)
    base = {
        "parameters": params.model_dump(),
        "formulation": {
            "decision": "units to order per product (whole units)",
            "objective": "maximise expected gross profit (price − cost) × units"
            if params.objective == "gross_profit"
            else "maximise expected revenue price × units",
            "constraints": [
                "total purchase cost ≤ budget",
                "units ≤ expected unmet need over the horizon",
                f"units ≥ {params.min_coverage_pct:g}% of each product's unmet need",
            ],
        },
        "excluded": {k: {"count": len(v), "products": v[:15]} for k, v in excluded.items()},
        "estimates": {
            "demand": f"units sold in the last {DEMAND_WINDOW_DAYS} days ÷ {DEMAND_WINDOW_DAYS}",
            "price_and_cost": f"averages over the last {PRICE_WINDOW_DAYS} days",
            "stock": "latest stock-on-hand value in the file",
        },
        "limitations": [
            "Demand is estimated from recent sales; a product that ran out sold less than customers wanted.",
            "Supplier lead time, minimum order quantities, pack sizes, shelf life and storage space are not modelled.",
            "Expected gross profit assumes the ordered units sell within the horizon at recent prices.",
        ],
    }
    if candidates.empty:
        return {"status": "ok", "solver_status": "not_needed", "nothing_to_order": True, "plan": [], **base}

    names = list(candidates.index)
    cost = candidates["unit_cost"].to_numpy(float)
    price = candidates["unit_price"].to_numpy(float)
    need = candidates["need"].to_numpy(float)
    benefit = price - cost if params.objective == "gross_profit" else price
    lower = np.ceil(need * params.min_coverage_pct / 100 - 1e-9)
    budget_for_all = float((need * cost).sum())
    budget_for_minimum = float((lower * cost).sum())

    res = _solve(benefit, cost, lower, need, params.budget)
    solver_status = _STATUS.get(res.status, "solver_error")
    base.update(
        budget_to_cover_all_need=money(budget_for_all),
        budget_for_minimum_coverage=money(budget_for_minimum),
        solver={"name": "HiGHS (scipy.optimize.milp)", "status": solver_status, "message": str(res.message)},
    )
    if solver_status == "infeasible":
        return {
            "status": "rejected",
            "reason": "infeasible",
            "solver_status": solver_status,
            "explanation": "The budget cannot pay for the minimum coverage you asked for. "
            "Raise the budget or lower the minimum coverage.",
            **base,
        }
    if res.x is None:
        return {"status": "rejected", "reason": "solver_failed", "solver_status": solver_status, **base}

    x = np.round(res.x).astype(int)
    spend = float((x * cost).sum())
    checks = {
        "within_budget": bool(spend <= params.budget + 1e-6),
        "within_need": bool(np.all(x <= need) and np.all(x >= lower)),
        "whole_units": bool(np.allclose(res.x, x, atol=1e-6)),
        "objective_matches": bool(abs(float((benefit * x).sum()) - (-res.fun)) <= 1e-6 * max(1.0, abs(res.fun))),
    }
    if not all(checks.values()):
        return {"status": "rejected", "reason": "verification_failed", "checks": checks, "solver_status": solver_status, **base}

    plan = []
    for i, name in enumerate(names):
        r = candidates.iloc[i]
        cover_after = (r.stock + x[i]) / r.daily_demand if r.daily_demand > 0 else None
        plan.append(
            {
                "product": name,
                "order_units": int(x[i]),
                "need_units": int(need[i]),
                "unit_cost": money(cost[i]),
                "unit_price": money(price[i]),
                "spend": money(x[i] * cost[i]),
                "stock": money(r.stock),
                "daily_demand": round(float(r.daily_demand), 2),
                "days_of_cover_after": None if cover_after is None else round(float(cover_after), 1),
                "expected_gross_profit": money(x[i] * (price[i] - cost[i])),
                "margin_per_unit": money(price[i] - cost[i]),
                "ran_out_recently": bool(r.ran_out_recently),
            }
        )
    plan.sort(key=lambda p: (p["order_units"] == 0, -p["spend"], -p["need_units"]))

    sensitivity = []
    for factor in SENSITIVITY:
        b = params.budget * factor
        s = _solve(benefit, cost, lower, need, b)
        st = _STATUS.get(s.status, "solver_error")
        sensitivity.append(
            {
                "budget": money(b),
                "solver_status": st,
                "objective_value": None if s.x is None else money(float((benefit * np.round(s.x)).sum())),
                "spend": None if s.x is None else money(float((np.round(s.x) * cost).sum())),
            }
        )

    covered_units = int(x.sum())
    return {
        "status": "ok",
        "solver_status": solver_status,
        "optimal": solver_status == "optimal",
        "nothing_to_order": False,
        "summary": {
            "products_considered": len(names),
            "products_ordered": int((x > 0).sum()),
            "units_ordered": covered_units,
            "need_units": int(need.sum()),
            "need_covered_pct": round(100 * covered_units / need.sum(), 1) if need.sum() else None,
            "spend": money(spend),
            "budget": money(params.budget),
            "budget_left": money(params.budget - spend),
            "objective_value": money(float((benefit * x).sum())),
            "expected_gross_profit": money(float(((price - cost) * x).sum())),
            "products_sold_at_or_below_cost": [n for n, p, c in zip(names, price, cost, strict=True) if p <= c],
        },
        "checks": checks,
        "plan": plan,
        "budget_sensitivity": sensitivity,
        **base,
    }
