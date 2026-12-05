"""Customer segments, products bought together and the reorder optimiser.

Small hand-built data with known answers, plus end-to-end runs on the synthetic orders demo.
"""

import itertools
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from app.tools.data_analysis import associations, customers, metrics, reorder
from tests.conftest import DEMO_CSV, DEMO_ORDERS_CSV, upload

D0 = date(2025, 1, 1)


def prepared(rows: list[dict], mapping: dict[str, str] | None = None) -> metrics.Prepared:
    df = pd.DataFrame([{k: None if v is None else str(v) for k, v in r.items()} for r in rows])
    return metrics.prepare(df, mapping or {c: c for c in df.columns})


# ------------------------------------------------------------------ customers
def _customer_rows() -> list[dict]:
    rows = []
    end = D0 + timedelta(days=300)
    # 20 background customers buying every 10 days until the end.
    for i in range(20):
        for d in range(i % 10, 301, 10):
            rows.append({"date": D0 + timedelta(days=d), "revenue": 100, "customer": f"bg{i}"})
    # Weekly buyer who went silent 30 days ago: overdue (30 > 2 × 7 and ≥ 21).
    for d in range(0, 271, 7):
        rows.append({"date": D0 + timedelta(days=d), "revenue": 500, "customer": "weekly_gone"})
    # Buys every 20 days, silent 30 days: within 2 × usual gap, not overdue.
    for d in range(10, 271, 20):
        rows.append({"date": D0 + timedelta(days=d), "revenue": 100, "customer": "slow_steady"})
    # Two purchases only: no rhythm yet, never flagged however long ago.
    for d in (5, 20):
        rows.append({"date": D0 + timedelta(days=d), "revenue": 50, "customer": "two_visits"})
    # Frequent, recent, high spend.
    for d in range(0, 301, 2):
        rows.append({"date": D0 + timedelta(days=d), "revenue": 300, "customer": "best"})
    rows.append({"date": end, "revenue": 1, "customer": "bg0"})
    return rows


def test_customers_requires_customer_column_and_enough_customers():
    no_col = prepared([{"date": D0, "revenue": 10}])
    assert customers.compute_customers(no_col)["reason"] == "no_customer_column"
    few = prepared([{"date": D0 + timedelta(days=i), "revenue": 10, "customer": f"c{i}"} for i in range(5)])
    r = customers.compute_customers(few)
    assert r["status"] == "rejected" and r["reason"] == "too_few_customers" and r["customers"] == 5


def test_overdue_rule_uses_each_customers_own_rhythm():
    r = customers.compute_customers(prepared(_customer_rows()))
    assert r["status"] == "ok"
    overdue = {c["customer"]: c for c in r["lapsing"]["top_overdue"]}
    assert "weekly_gone" in overdue
    assert overdue["weekly_gone"]["usual_gap_days"] == 7 and overdue["weekly_gone"]["days_silent"] == 34
    assert "slow_steady" not in overdue
    assert "two_visits" not in overdue
    assert r["lapsing"]["overdue_customers"] == 1


def test_rfm_segments_are_explainable():
    r = customers.compute_customers(prepared(_customer_rows()))
    seg = {s["segment"]: s for s in r["segments"]}
    assert sum(s["customers"] for s in r["segments"]) == r["totals"]["customers"] == 24
    assert seg["champions"]["customers"] >= 1
    assert round(sum(s["revenue_share_pct"] for s in r["segments"]), 0) == 100
    assert [x["segment"] for x in r["segment_rules"]][-1] == "regular"


def test_customer_scores_are_rank_based():
    s = customers._score(pd.Series([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), higher_is_better=True)
    assert list(s) == [1, 1, 2, 2, 3, 3, 4, 4, 5, 5]
    tied = customers._score(pd.Series([5, 5, 5, 5]), higher_is_better=True)
    assert len(set(tied)) == 1


def test_customer_evaluation_needs_history():
    short = [{"date": D0 + timedelta(days=d % 60), "revenue": 10, "customer": f"c{d % 25}"} for d in range(200)]
    r = customers.compute_customers(prepared(short))
    assert r["lapsing"]["evaluation"]["status"] == "not_evaluated"
    assert r["lapsing"]["evaluation"]["reason"] == "insufficient_history"


# --------------------------------------------------------------- associations
_BLOCK = [{"A", "B"}, {"A", "B"}, {"A", "C"}, {"B", "C"}, {"C"}, {"C"}, {"C"}, {"D"}, {"D", "C"}, {"C"}]


def _basket_rows(blocks: int = 30, stock: dict[str, int] | None = None) -> list[dict]:
    rows, order = [], 0
    for b in range(blocks):
        for items in _BLOCK:
            order += 1
            day = D0 + timedelta(days=b)
            for p in sorted(items):
                row = {"date": day, "revenue": 10, "order_id": f"o{order}", "product": p}
                if stock is not None:
                    row["stock_on_hand"] = stock.get(p, 5)
                rows.append(row)
    return rows


def test_pair_metrics_match_hand_calculation():
    r = associations.compute_associations(prepared(_basket_rows()))
    assert r["status"] == "ok" and r["orders"] == 300 and r["training_orders"] == 240
    rule = next(x for x in r["rules"] if x["if_bought"] == "A" and x["also_bought"] == "B")
    # Training: 240 orders, A in 72, B in 72, both in 48.
    assert rule["orders_together"] == 48
    assert rule["confidence_pct"] == 66.7  # 48 / 72
    assert rule["baseline_pct"] == 30.0  # 72 / 240
    assert rule["lift"] == 2.22  # 0.667 / 0.30
    assert rule["support_pct"] == 20.0
    assert rule["holdout"] == {"orders_with_first": 18, "confidence_pct": 66.7, "baseline_pct": 30.0}
    assert rule["holdout_verdict"] == "held_up"
    # A→C has lift 0.48 (C is in 70% of orders anyway): not a rule.
    assert not any(x["if_bought"] == "A" and x["also_bought"] == "C" for x in r["rules"])


def test_pairs_mark_out_of_stock_suggestions():
    r = associations.compute_associations(prepared(_basket_rows(stock={"B": 0})))
    rule = next(x for x in r["rules"] if x["if_bought"] == "A" and x["also_bought"] == "B")
    assert rule["suggested_availability"] == "out_of_stock"
    back = next(x for x in r["rules"] if x["if_bought"] == "B" and x["also_bought"] == "A")
    assert back["suggested_availability"] == "in_stock"


def test_pairs_need_orders_with_several_products():
    single = [{"date": D0, "revenue": 1, "order_id": f"o{i}", "product": f"p{i % 7}"} for i in range(400)]
    r = associations.compute_associations(prepared(single))
    assert r["status"] == "rejected" and r["reason"] == "too_few_multi_item_orders"
    no_order = prepared([{"date": D0, "revenue": 1, "product": "x"}])
    assert associations.compute_associations(no_order)["required"] == ["order_id"]


# -------------------------------------------------------------------- reorder
def _reorder_rows() -> list[dict]:
    """Three products over 28 days, latest stock 0, known daily demand and prices."""
    spec = {"P1": (2, 10, 6), "P2": (1, 30, 20), "P3": (3, 5, 4)}  # units/day, price, cost
    rows = []
    for d in range(28):
        for p, (units, price, cost) in spec.items():
            rows.append(
                {
                    "date": D0 + timedelta(days=d),
                    "product": p,
                    "quantity": units,
                    "unit_price": price,
                    "unit_cost": cost,
                    "stock_on_hand": 0 if d == 27 else 50,
                }
            )
    return rows


def _brute_force(benefit, cost, need, budget, lower):
    best = -1.0
    for x in itertools.product(*[range(int(lo), int(n) + 1) for lo, n in zip(lower, need, strict=True)]):
        if np.dot(cost, x) <= budget + 1e-9:
            best = max(best, float(np.dot(benefit, x)))
    return best


@pytest.mark.parametrize("budget", [50, 137, 300, 1000])
def test_reorder_matches_brute_force_optimum(budget):
    # Horizon 7 days → need: P1 14, P2 7, P3 21 units.
    prep = prepared(_reorder_rows())
    r = reorder.optimise_reorder(prep, reorder.ReorderInput(budget=budget, horizon_days=7))
    assert r["status"] == "ok" and r["solver_status"] == "optimal" and r["optimal"] is True
    assert all(r["checks"].values())
    plan = {p["product"]: p for p in r["plan"]}
    assert {k: v["need_units"] for k, v in plan.items()} == {"P1": 14, "P2": 7, "P3": 21}
    expected = _brute_force(np.array([4, 10, 1]), np.array([6, 20, 4]), [14, 7, 21], budget, [0, 0, 0])
    assert r["summary"]["objective_value"] == expected
    assert r["summary"]["spend"] <= budget


def test_reorder_reports_infeasible_minimum_coverage():
    prep = prepared(_reorder_rows())
    r = reorder.optimise_reorder(prep, reorder.ReorderInput(budget=100, horizon_days=7, min_coverage_pct=50))
    assert r["status"] == "rejected" and r["reason"] == "infeasible" and r["solver_status"] == "infeasible"
    # 50% of need: P1 7 × 6 + P2 4 × 20 + P3 11 × 4 = 42 + 80 + 44
    assert r["budget_for_minimum_coverage"] == 166.0
    assert r["budget_to_cover_all_need"] == 14 * 6 + 7 * 20 + 21 * 4


def test_reorder_revenue_objective_and_minimum_coverage_respected():
    prep = prepared(_reorder_rows())
    r = reorder.optimise_reorder(prep, reorder.ReorderInput(budget=400, horizon_days=7, objective="revenue", min_coverage_pct=50))
    assert r["status"] == "ok"
    plan = {p["product"]: p for p in r["plan"]}
    assert plan["P1"]["order_units"] >= 7 and plan["P2"]["order_units"] >= 4 and plan["P3"]["order_units"] >= 11
    expected = _brute_force(np.array([10, 30, 5]), np.array([6, 20, 4]), [14, 7, 21], 400, [7, 4, 11])
    assert r["summary"]["objective_value"] == expected


def test_reorder_requires_stock_and_cost_and_valid_input():
    rows = [{k: v for k, v in row.items() if k != "stock_on_hand"} for row in _reorder_rows()]
    r = reorder.optimise_reorder(prepared(rows), reorder.ReorderInput(budget=100))
    assert r["status"] == "rejected" and "stock_on_hand" in r["required"]
    with pytest.raises(ValidationError):
        reorder.ReorderInput(budget=0)
    with pytest.raises(ValidationError):
        reorder.ReorderInput(budget=10, horizon_days=365)


# ---------------------------------------------------------------- API + demo
@pytest.fixture
def orders_dataset(user_client, workspace) -> dict:
    response = upload(user_client, workspace["id"], "orders.csv", DEMO_ORDERS_CSV.read_bytes())
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "ready"
    return body


def test_customer_analysis_on_demo_beats_base_rate(user_client, workspace, orders_dataset):
    run = user_client.post(f"/api/v1/business/datasets/{orders_dataset['id']}/analyses/customers")
    assert run.status_code == 201, run.text
    body = run.json()
    assert body["kind"] == "customers" and body["status"] == "completed"
    ev = body["result"]["lapsing"]["evaluation"]
    assert ev["status"] == "ok" and ev["precision_pct"] > ev["base_rate_pct"]
    recs = user_client.get(f"/api/v1/business/workspaces/{workspace['id']}/recommendations").json()
    assert any(r["code"] == "contact_overdue_customers" and r["analysis_run_id"] == body["id"] for r in recs)


def test_associations_on_demo_find_planted_pairs(user_client, workspace, orders_dataset):
    body = user_client.post(f"/api/v1/business/datasets/{orders_dataset['id']}/analyses/associations").json()
    held = {(r["if_bought"], r["also_bought"]) for r in body["result"]["rules"] if r["holdout_verdict"] == "held_up"}
    assert ("شاي 250 جم", "سكر 1 كجم") in held
    assert ("مكرونة 400 جم", "صلصة طماطم") in held
    assert ("جبنة بيضاء 500 جم", "بيض (طبق)") in held
    recs = user_client.get(f"/api/v1/business/workspaces/{workspace['id']}/recommendations").json()
    assert any(r["code"] == "test_product_pairing" for r in recs)


def test_reorder_on_demo_and_history_filter(user_client, workspace, orders_dataset):
    url = f"/api/v1/business/datasets/{orders_dataset['id']}/analyses/reorder"
    ok = user_client.post(url, json={"budget": 20000}).json()
    assert ok["status"] == "completed" and ok["result"]["optimal"] is True
    assert ok["result"]["summary"]["spend"] <= 20000
    low_stock = {p["product"] for p in ok["result"]["plan"] if p["ran_out_recently"]}
    assert "زيت عباد الشمس 1 لتر" in low_stock
    bad = user_client.post(url, json={"budget": 100, "min_coverage_pct": 100}).json()
    assert bad["status"] == "rejected" and bad["error_code"] == "infeasible"
    assert user_client.post(url, json={"budget": -5}).status_code == 422
    page = user_client.get(f"/api/v1/business/workspaces/{workspace['id']}/analyses?kind=reorder").json()
    assert page["total"] == 2


def test_single_line_invoices_get_an_honest_refusal(user_client, workspace):
    ds = upload(user_client, workspace["id"], "demo.csv", DEMO_CSV.read_bytes()).json()
    pairs = user_client.post(f"/api/v1/business/datasets/{ds['id']}/analyses/associations").json()
    assert pairs["status"] == "rejected" and pairs["result"]["reason"] == "too_few_multi_item_orders"
    cust = user_client.post(f"/api/v1/business/datasets/{ds['id']}/analyses/customers").json()
    assert cust["status"] == "rejected" and cust["result"]["reason"] == "no_customer_column"
