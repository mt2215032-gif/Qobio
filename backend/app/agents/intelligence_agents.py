"""Customer intelligence, recommendation (products bought together) and operations-research agents.

Each workflow resolves the workspace and dataset, runs one deterministic tool from
app.tools.data_analysis, composes a template answer from its result, and lets the LLM
(when configured) explain the stored figures; the verify step rejects any explanation
that contains a number not present in those figures.
"""

import re
from typing import Any

from app.agents.business_agents import explain_if_facts, resolve_dataset, resolve_workspace
from app.agents.contracts import NeedsInput
from app.agents.messages import fmt_num
from app.agents.runtime import AgentContext, Step, verify
from app.services import business as biz
from app.tools.data_analysis.mapping import normalise_name
from app.tools.data_analysis.reorder import ReorderInput

# --------------------------------------------------------------- customers


def run_customers(ctx: AgentContext) -> None:
    run, recs = biz.run_customers(ctx.db, ctx.user, ctx.state.results["dataset"].id)
    ctx.state.results.update(run=run, customers=run.result, recommendations=recs)


def compose_customers(ctx: AgentContext) -> None:
    r: dict[str, Any] = ctx.state.results["customers"]
    ws = ctx.state.results["workspace"]
    ctx.next_step("a_customers", f"/business/{ws.id}?tab=customers")
    if r["status"] != "ok":
        reason = (
            ctx.tr("r_too_few_customers", n=r.get("customers", 0), need=r.get("required_customers", 0))
            if r["reason"] == "too_few_customers"
            else ctx.tr("r_no_customer_column")
        )
        ctx.state.summary = ctx.tr("customers_rejected", reason=reason)
        ctx.state.results["narration_facts"] = None
        return
    lapsing, ev = r["lapsing"], r["lapsing"]["evaluation"]
    summary = ctx.tr(
        "customers_summary",
        as_of=r["as_of"],
        customers=fmt_num(r["totals"]["customers"]),
        overdue=fmt_num(lapsing["overdue_customers"]),
        overdue_share=lapsing["overdue_revenue_share_pct"] or 0,
    )
    if ev["status"] == "ok":
        summary += ctx.tr("customers_eval", cutoff=ev["cutoff"], precision=ev["precision_pct"], base=ev["base_rate_pct"])
    else:
        summary += ctx.tr("customers_not_evaluated")
    ctx.state.summary = summary
    ctx.add_section(
        "table",
        "t_segments",
        [
            {
                "segment": ctx.tr(f"seg_{s['segment']}"),
                "customers": s["customers"],
                "revenue_share_pct": s["revenue_share_pct"],
                "median_recency_days": s["median_recency_days"],
            }
            for s in r["segments"]
        ],
    )
    if lapsing["top_overdue"]:
        ctx.add_section(
            "table",
            "t_overdue",
            [
                {
                    "customer": c["customer"],
                    "revenue": c["revenue"],
                    "days_silent": c["days_silent"],
                    "usual_gap_days": c["usual_gap_days"],
                }
                for c in lapsing["top_overdue"][:10]
            ],
        )
    ctx.state.limitations.extend([ctx.tr("lim_overdue"), ctx.tr("lim_segments_relative")])
    ctx.state.results["narration_facts"] = {
        "as_of": r["as_of"],
        "totals": r["totals"],
        "segments": r["segments"],
        "overdue_customers": lapsing["overdue_customers"],
        "overdue_revenue_share_pct": lapsing["overdue_revenue_share_pct"],
        "evaluation": ev,
        "currency": r["currency"],
    }


# ------------------------------------------------------------ associations


def run_associations(ctx: AgentContext) -> None:
    run, recs = biz.run_associations(ctx.db, ctx.user, ctx.state.results["dataset"].id)
    ctx.state.results.update(run=run, associations=run.result, recommendations=recs)


def compose_associations(ctx: AgentContext) -> None:
    r: dict[str, Any] = ctx.state.results["associations"]
    ws = ctx.state.results["workspace"]
    ctx.next_step("a_pairs", f"/business/{ws.id}?tab=pairs")
    if r["status"] != "ok":
        if r["reason"] == "missing_columns":
            reason = ctx.tr("r_missing_order_columns")
        elif r["reason"] == "too_few_orders":
            reason = ctx.tr("r_too_few_orders", n=fmt_num(r["orders"]), need=r["required_orders"])
        else:
            reason = ctx.tr(
                "r_too_few_multi_item_orders", n=fmt_num(r["multi_item_orders"]), need=r["required_multi_item_orders"]
            )
        ctx.state.summary = ctx.tr("pairs_rejected", reason=reason)
        ctx.state.results["narration_facts"] = None
        return
    held = [x for x in r["rules"] if x["holdout_verdict"] == "held_up"]
    if held:
        top = held[0]
        ctx.state.summary = ctx.tr(
            "pairs_summary",
            orders=fmt_num(r["orders"]),
            multi=r["multi_item_share_pct"],
            held=len(held),
            a=top["if_bought"],
            b=top["also_bought"],
            conf=top["confidence_pct"],
            base=top["baseline_pct"],
        )
    else:
        ctx.state.summary = ctx.tr("pairs_none", orders=fmt_num(r["orders"]))
    if r["rules"]:
        ctx.add_section(
            "table",
            "t_pairs",
            [
                {
                    "if_bought": x["if_bought"],
                    "also_bought": x["also_bought"],
                    "confidence_pct": x["confidence_pct"],
                    "baseline_pct": x["baseline_pct"],
                    "lift": x["lift"],
                    "verdict": ctx.tr(f"verdict_{x['holdout_verdict']}"),
                    "availability": ctx.tr(f"avail_{x['suggested_availability']}"),
                }
                for x in r["rules"][:10]
            ],
        )
    ctx.state.limitations.append(ctx.tr("lim_pairs"))
    ctx.state.results["narration_facts"] = {
        k: r[k] for k in ("orders", "multi_item_orders", "multi_item_share_pct", "held_up", "thresholds")
    } | {"rules": r["rules"][:8]}


# ----------------------------------------------------------------- reorder

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")
_AMOUNT = re.compile(
    r"(?<![\d.,])(\d[\d,]*(?:\.\d+)?)(?![\d.,])\s*(k|thousand|الف|ألف|الاف|آلاف)?"
    r"(?!\s*(?:%|٪|يوم|ايام|أيام|day|days|week|weeks))"
)
_DAYS = re.compile(r"(\d+)\s*(day|days|يوم|ايام|أيام|week|weeks|اسبوع|أسبوع|اسابيع|أسابيع)")


def extract_reorder(text: str) -> dict[str, Any]:
    """Budget and horizon stated in the request. Ambiguous text yields nothing, so the user is asked."""
    plain = text.translate(_DIGITS)
    params: dict[str, Any] = {}
    days = _DAYS.search(plain)
    if days:
        n = int(days.group(1))
        params["horizon_days"] = n * 7 if days.group(2).startswith(("week", "اسبوع", "أسبوع", "اسابيع", "أسابيع")) else n
    elif "اسبوعين" in normalise_name(plain) or "two weeks" in plain.lower():
        params["horizon_days"] = 14
    amounts = []
    for m in _AMOUNT.finditer(plain):
        if days and m.start() == days.start():
            continue
        value = float(m.group(1).replace(",", ""))
        if m.group(2):
            value *= 1000
        amounts.append(value)
    if amounts:
        params["budget"] = max(amounts)
    return params


def extract_reorder_parameters(ctx: AgentContext) -> None:
    ws = ctx.state.results["workspace"]
    params = extract_reorder(ctx.text)
    if "budget" not in params or params["budget"] <= 0:
        raise NeedsInput(
            "reorder_budget_required",
            ctx.tr("reorder_budget_required"),
            actions=[{"label": ctx.tr("a_reorder"), "href": f"/business/{ws.id}?tab=reorder"}],
        )
    params["horizon_days"] = min(90, max(7, params.get("horizon_days", 30)))
    ctx.state.results["reorder_input"] = ReorderInput(**params)


def run_reorder(ctx: AgentContext) -> None:
    run = biz.run_reorder(ctx.db, ctx.user, ctx.state.results["dataset"].id, ctx.state.results["reorder_input"])
    ctx.state.results.update(run=run, reorder=run.result)


def compose_reorder(ctx: AgentContext) -> None:
    r: dict[str, Any] = ctx.state.results["reorder"]
    ws = ctx.state.results["workspace"]
    p = r.get("parameters", {})
    cur = r["currency"]
    ctx.next_step("a_reorder", f"/business/{ws.id}?tab=reorder")
    ctx.state.results["narration_facts"] = None
    if r["status"] != "ok":
        if r.get("reason") == "infeasible":
            ctx.state.summary = ctx.tr(
                "reorder_infeasible", budget=fmt_num(p["budget"]), need=fmt_num(r["budget_for_minimum_coverage"]), currency=cur
            )
        elif r.get("reason") == "missing_columns":
            ctx.state.summary = ctx.tr("reorder_rejected", missing=", ".join(r["required"]))
        else:
            ctx.state.summary = ctx.tr("failed", step="solve_reorder_plan")
        return
    if r["nothing_to_order"]:
        ctx.state.summary = ctx.tr("reorder_nothing", days=p["horizon_days"])
        return
    s = r["summary"]
    summary = ctx.tr(
        "reorder_summary",
        budget=fmt_num(s["budget"]),
        currency=cur,
        days=p["horizon_days"],
        units=fmt_num(s["units_ordered"]),
        products=s["products_ordered"],
        spend=fmt_num(s["spend"]),
        covered=s["need_covered_pct"],
        gp=fmt_num(s["expected_gross_profit"]),
    )
    summary += ctx.tr("reorder_optimal") if r["optimal"] else ctx.tr("reorder_not_optimal", status=r["solver_status"])
    ctx.state.summary = summary
    ctx.add_section(
        "table",
        "t_reorder",
        [
            {
                "product": x["product"],
                "order_units": x["order_units"],
                "need_units": x["need_units"],
                "spend": x["spend"],
                "expected_gross_profit": x["expected_gross_profit"],
                "days_of_cover_after": x["days_of_cover_after"],
            }
            for x in r["plan"]
            if x["order_units"] > 0
        ][:15],
    )
    ctx.state.limitations.extend([ctx.tr("lim_reorder_demand"), ctx.tr("lim_reorder_scope")])
    ctx.state.results["narration_facts"] = {
        "parameters": p,
        "summary": {k: v for k, v in s.items() if k != "products_sold_at_or_below_cost"},
        "solver_status": r["solver_status"],
        "plan": [x for x in r["plan"] if x["order_units"] > 0][:10],
        "currency": cur,
    }


def _base(name: str, *steps: Step) -> list[Step]:
    return [
        Step("resolve_workspace", resolve_workspace),
        Step("resolve_dataset", resolve_dataset),
        *steps,
        Step("explain_results", explain_if_facts(name), requires_llm=True),
        Step("verify_output", verify),
    ]


WORKFLOWS: dict[str, list[Step]] = {
    "customer_analysis": _base(
        "customer_explanation", Step("segment_customers", run_customers), Step("compose_customers", compose_customers)
    ),
    "product_associations": _base(
        "associations_explanation",
        Step("find_products_bought_together", run_associations),
        Step("compose_associations", compose_associations),
    ),
    "reorder_plan": _base(
        "reorder_explanation",
        Step("extract_budget", extract_reorder_parameters),
        Step("solve_reorder_plan", run_reorder),
        Step("compose_reorder", compose_reorder),
    ),
}
