"""Business agents: workspace/dataset resolution, analysis, forecasting,
what-if and data-quality steps. All figures come from app.tools."""

from typing import Any

from sqlalchemy import select

from app.agents.contracts import NeedsInput
from app.agents.messages import fmt_num
from app.agents.runtime import AgentContext, Step, narrate, verify
from app.agents.scenario_params import extract_scenario
from app.api.deps import require_workspace
from app.core.errors import NotFound
from app.models import BusinessWorkspace, UploadedDataset
from app.services import business as biz
from app.tools.data_analysis.scenario import ScenarioInput

_LABELS = {
    "revenue": ("Revenue", "الإيرادات"),
    "transactions": ("Transactions", "عدد العمليات"),
    "avg_transaction_value": ("Average transaction", "متوسط الفاتورة"),
    "units": ("Units sold", "الوحدات المباعة"),
    "products": ("Products", "المنتجات"),
    "gross_profit": ("Gross profit", "مجمل الربح"),
    "gross_margin_pct": ("Gross margin", "هامش الربح الإجمالي"),
    "cost": ("Cost of goods", "تكلفة البضاعة"),
    "change_pct": ("Change vs previous period", "التغير عن الفترة السابقة"),
}


def _label(ctx: AgentContext, key: str) -> str:
    en, ar = _LABELS[key]
    return ar if ctx.locale == "ar" else en


# ------------------------------------------------------------- resolution


def resolve_workspace(ctx: AgentContext) -> None:
    db, user = ctx.db, ctx.user
    candidate = ctx.requested_workspace_id or (ctx.conversation.workspace_id if ctx.conversation else None)
    if candidate:
        try:
            ctx.state.results["workspace"] = require_workspace(db, user, candidate)
            return
        except NotFound:
            pass  # fall through to the user's own workspaces
    workspaces = biz.list_workspaces(db, user)
    if not workspaces:
        raise NeedsInput(
            "workspace_required",
            ctx.tr("workspace_required"),
            actions=[{"label": ctx.tr("a_create_workspace"), "href": "/business"}],
        )
    if len(workspaces) > 1:
        raise NeedsInput(
            "workspace_choice",
            ctx.tr("workspace_choice"),
            options=[{"label": w.name, "workspace_id": str(w.id)} for w, _, _ in workspaces],
        )
    ctx.state.results["workspace"] = workspaces[0][0]


def resolve_dataset(ctx: AgentContext, *, allow_unmapped: bool = False) -> None:
    """Uses the newest dataset that is ready. A newer upload that still needs
    column confirmation is mentioned, not silently skipped."""
    workspace: BusinessWorkspace = ctx.state.results["workspace"]
    newest_first = (
        select(UploadedDataset).where(UploadedDataset.workspace_id == workspace.id).order_by(UploadedDataset.created_at.desc())
    )
    latest = ctx.db.scalar(newest_first.limit(1))
    if latest is None:
        raise NeedsInput(
            "dataset_required",
            ctx.tr("dataset_required", workspace=workspace.name),
            actions=[{"label": ctx.tr("a_upload"), "href": f"/business/{workspace.id}?tab=data"}],
        )
    if allow_unmapped or latest.status == "ready":
        ctx.state.results["dataset"] = latest
        return
    ready = ctx.db.scalar(newest_first.where(UploadedDataset.status == "ready").limit(1))
    if ready is None:
        raise NeedsInput(
            "mapping_required",
            ctx.tr("mapping_required", file=latest.original_filename),
            actions=[{"label": ctx.tr("a_mapping"), "href": f"/business/{workspace.id}/datasets/{latest.id}"}],
        )
    ctx.state.results["dataset"] = ready
    ctx.state.limitations.append(ctx.tr("lim_newer_unmapped", used=ready.original_filename, pending=latest.original_filename))
    ctx.next_step("a_mapping", f"/business/{workspace.id}/datasets/{latest.id}")


def _dataset_limitations(ctx: AgentContext, result: dict[str, Any]) -> None:
    notes = result.get("data_notes", {})
    excluded = sum((notes.get("excluded") or {}).values())
    if excluded:
        ctx.state.limitations.append(ctx.tr("lim_excluded", n=excluded))
    for w in notes.get("warnings", []):
        if w["code"] == "duplicate_rows_included":
            ctx.state.limitations.append(ctx.tr("lim_duplicates", n=w["count"]))
    if result.get("lineage", {}).get("revenue_formula") == "quantity × unit_price":
        ctx.state.limitations.append(ctx.tr("lim_revenue_derived"))


# --------------------------------------------------------------- overview


def run_overview(ctx: AgentContext) -> None:
    dataset = ctx.state.results["dataset"]
    run, recs = biz.run_overview(ctx.db, ctx.user, dataset.id)
    ctx.state.results.update(run=run, overview=run.result, recommendations=recs)


def compose_overview(ctx: AgentContext) -> None:
    r: dict[str, Any] = ctx.state.results["overview"]
    ws = ctx.state.results["workspace"]
    run = ctx.state.results["run"]
    if r.get("status") != "ok":
        raise NeedsInput(
            "no_usable_rows",
            ctx.tr("dataset_required", workspace=ws.name),
            actions=[{"label": ctx.tr("a_upload"), "href": f"/business/{ws.id}?tab=data"}],
        )
    cur, totals, profit = r["currency"], r["totals"], r["profitability"]

    summary = ctx.tr(
        "overview_summary",
        start=r["period"]["start"],
        end=r["period"]["end"],
        revenue=fmt_num(totals["revenue"]),
        transactions=fmt_num(totals["transactions"]),
        avg=fmt_num(totals["avg_transaction_value"]),
        currency=cur,
    )
    cmp_ = r["comparison"]
    if cmp_.get("status") == "ok" and cmp_["change_pct"] is not None:
        summary += ctx.tr(
            "overview_change",
            current=cmp_["current_period"],
            previous=cmp_["previous_period"],
            change=f"{cmp_['change_pct']:+.1f}",
        )
    if profit["status"] in ("ok", "partial"):
        summary += ctx.tr(
            "overview_profit", gross=fmt_num(profit["gross_profit"]), margin=profit["gross_margin_pct"], currency=cur
        )
    else:
        summary += ctx.tr("overview_no_profit")
    recs = ctx.state.results["recommendations"]
    if recs:
        summary += ctx.tr("overview_recs", n=len(recs))
    ctx.state.summary = summary

    metrics = [
        {
            "key": k,
            "label": _label(ctx, k),
            "value": totals[k],
            "unit": cur if k in ("revenue", "avg_transaction_value") else None,
        }
        for k in ("revenue", "transactions", "avg_transaction_value", "units")
        if k in totals
    ]
    if cmp_.get("status") == "ok":
        metrics.append({"key": "change_pct", "label": _label(ctx, "change_pct"), "value": cmp_["change_pct"], "unit": "%"})
    ctx.add_section("metrics", "t_metrics", metrics)
    ctx.add_section(
        "chart",
        "t_trend",
        data={
            "type": "bar",
            "x": "period",
            "y": "revenue",
            "unit": cur,
            "points": [{"period": p["period"], "revenue": p["revenue"], "complete": p["complete"]} for p in r["by_period"]],
        },
    )

    profit_section = None
    if profit["status"] in ("ok", "partial"):
        profit_section = (
            "metrics",
            "t_profit",
            [
                {"key": "gross_profit", "label": _label(ctx, "gross_profit"), "value": profit["gross_profit"], "unit": cur},
                {
                    "key": "gross_margin_pct",
                    "label": _label(ctx, "gross_margin_pct"),
                    "value": profit["gross_margin_pct"],
                    "unit": "%",
                },
                {"key": "cost", "label": _label(ctx, "cost"), "value": profit["cost"], "unit": cur},
            ],
        )
        if profit["status"] == "partial":
            ctx.state.limitations.append(ctx.tr("lim_partial_profit", pct=profit["coverage_pct"]))
    products_section = ("table", "t_products", r["products"]["top"][:5]) if r.get("products") else None
    inv = r["inventory"]
    inventory_section = None
    if inv["status"] == "ok":
        inventory_section = (
            "list",
            "t_inventory",
            [
                *({"type": "slow_mover", **p} for p in inv["slow_movers"][:5]),
                *({"type": "stockout_risk", **p} for p in (inv.get("stock") or {}).get("stockout_risk", [])[:5]),
            ],
        )
    else:
        ctx.state.limitations.append(ctx.tr("lim_no_inventory"))

    focus = ctx.routing.focus
    ordered = [profit_section, products_section, inventory_section]
    if focus == "inventory":
        ordered = [inventory_section, products_section, profit_section]
    for section in ordered:
        if section:
            ctx.add_section(*section)

    ctx.add_section(
        "recommendations",
        "t_recs",
        [
            {
                "id": str(rec.id),
                "code": rec.code,
                "title": rec.title_ar if ctx.locale == "ar" else rec.title_en,
                "body": rec.body_ar if ctx.locale == "ar" else rec.body_en,
                "evidence": rec.evidence,
                "status": rec.status,
            }
            for rec in recs
        ],
    )
    ctx.state.limitations.append(ctx.tr("lim_net_profit"))
    _dataset_limitations(ctx, r)
    ctx.next_step("a_open_analysis", f"/business/{ws.id}?tab=analysis&run={run.id}")
    ctx.next_step("a_scenario_form", f"/business/{ws.id}?tab=scenarios")
    ctx.next_step("a_forecast", f"/business/{ws.id}?tab=forecast")
    ctx.state.results["narration_facts"] = {
        "period": r["period"],
        "currency": cur,
        "totals": totals,
        "comparison": cmp_,
        "profitability": {
            k: profit.get(k) for k in ("status", "reason", "gross_profit", "gross_margin_pct", "cost", "negative_margin_products")
        },
        "top_products": (r.get("products") or {}).get("top", [])[:5],
        "inventory": {
            "status": inv["status"],
            "slow_movers": inv.get("slow_movers", [])[:3],
            "stockout_risk": (inv.get("stock") or {}).get("stockout_risk", [])[:3],
        },
        "recommendations": [{"code": x.code, "evidence": x.evidence} for x in recs],
        "net_profit": "not_computable",
    }


def explain(purpose: str):
    def step(ctx: AgentContext) -> None:
        narrate(ctx, purpose, ctx.state.results["narration_facts"])

    return step


# --------------------------------------------------------------- forecast


def run_forecast(ctx: AgentContext) -> None:
    run = biz.run_forecast(ctx.db, ctx.user, ctx.state.results["dataset"].id)
    ctx.state.results.update(run=run, forecast=run.result)


def compose_forecast(ctx: AgentContext) -> None:
    r = ctx.state.results["forecast"]
    ws = ctx.state.results["workspace"]
    if r["status"] != "ok":
        ctx.state.summary = ctx.tr("forecast_rejected", reason=r.get("explanation", r.get("reason")))
        ctx.next_step("a_open_analysis", f"/business/{ws.id}?tab=analysis")
        ctx.state.results["narration_facts"] = None
        return
    first = r["forecast"][0]
    gran = ctx.tr(f"granularity_{r['granularity']}")
    ctx.state.summary = ctx.tr(
        "forecast_summary",
        period=first["period"],
        value=fmt_num(first["forecast"]),
        low=fmt_num(first["low"]),
        high=fmt_num(first["high"]),
        currency=r["currency"],
        method=ctx.tr(f"method_{r['method']}"),
        h=r["backtest"]["holdout_periods"],
        granularity=gran,
    )
    ctx.add_section(
        "chart",
        "t_forecast",
        data={"type": "forecast", "x": "period", "unit": r["currency"], "history": r["history"][-24:], "forecast": r["forecast"]},
    )
    ctx.add_section(
        "table",
        "t_backtest",
        [
            {
                "method": ctx.tr(f"method_{b['method']}"),
                "wape_pct": b["wape_pct"],
                "mae": b["mae"],
                "chosen": b["method"] == r["method"],
            }
            for b in r["backtest"]["results"]
        ],
    )
    ctx.state.limitations.extend([ctx.tr("lim_forecast_history"), ctx.tr("lim_forecast_estimate")])
    ctx.next_step("a_open_analysis", f"/business/{ws.id}?tab=forecast")
    ctx.state.results["narration_facts"] = {
        k: r[k] for k in ("granularity", "method", "baseline_method", "backtest", "forecast", "currency")
    }


def explain_if_facts(purpose: str):
    def step(ctx: AgentContext) -> None:
        if ctx.state.results.get("narration_facts"):
            narrate(ctx, purpose, ctx.state.results["narration_facts"])

    return step


# ---------------------------------------------------------------- what-if


def extract_parameters(ctx: AgentContext) -> None:
    params = extract_scenario(ctx.text)
    ws = ctx.state.results["workspace"]
    if not params:
        raise NeedsInput(
            "scenario_params_required",
            ctx.tr("scenario_params_required"),
            actions=[{"label": ctx.tr("a_scenario_form"), "href": f"/business/{ws.id}?tab=scenarios"}],
        )
    ctx.state.results["scenario_input"] = ScenarioInput(**params)


def run_scenario(ctx: AgentContext) -> None:
    run = biz.run_scenario(ctx.db, ctx.user, ctx.state.results["dataset"].id, ctx.state.results["scenario_input"])
    ctx.state.results.update(run=run, scenario=run.result)


def compose_scenario(ctx: AgentContext) -> None:
    r = ctx.state.results["scenario"]
    ws = ctx.state.results["workspace"]
    if r["status"] != "ok":
        raise NeedsInput(
            "scenario_params_required",
            ctx.tr("scenario_params_required"),
            actions=[{"label": ctx.tr("a_scenario_form"), "href": f"/business/{ws.id}?tab=scenarios"}],
        )
    cur = r["currency"]
    summary = ctx.tr(
        "scenario_summary",
        basis_start=r["basis"]["start"],
        basis_end=r["basis"]["end"],
        base_rev=fmt_num(r["baseline"]["revenue"]),
        new_rev=fmt_num(r["scenario"]["revenue"]),
        currency=cur,
        rev_pct=f"{r['change']['revenue_pct']:+.1f}" if r["change"]["revenue_pct"] is not None else "—",
    )
    if "gross_profit" in r["scenario"]:
        summary += ctx.tr(
            "scenario_profit",
            base_gp=fmt_num(r["baseline"]["gross_profit"]),
            new_gp=fmt_num(r["scenario"]["gross_profit"]),
            currency=cur,
        )
    else:
        summary += ctx.tr("overview_no_profit")
    if r.get("break_even_volume_change_pct") is not None and r["break_even_volume_change_pct"] < 0:
        summary += ctx.tr("scenario_break_even", be=abs(r["break_even_volume_change_pct"]))
    ctx.state.summary = summary
    a = r["assumptions"]
    ctx.add_section(
        "metrics",
        "t_assumptions",
        [
            {
                "key": "price_change_pct",
                "label": "Price" if ctx.locale == "en" else "السعر",
                "value": a["price_change_pct"],
                "unit": "%",
            },
            {
                "key": "volume_change_pct",
                "label": "Volume (assumed)" if ctx.locale == "en" else "الكمية (افتراض)",
                "value": a["volume_change_pct"],
                "unit": "%",
            },
            {
                "key": "unit_cost_change_pct",
                "label": "Unit cost" if ctx.locale == "en" else "تكلفة الوحدة",
                "value": a["unit_cost_change_pct"],
                "unit": "%",
            },
        ],
    )
    ctx.add_section(
        "table",
        "t_scenario",
        [
            {"metric": k, "baseline": r["baseline"].get(k), "scenario": r["scenario"].get(k)}
            for k in ("revenue", "cost", "gross_profit", "gross_margin_pct")
            if k in r["baseline"]
        ],
    )
    ctx.state.limitations.append(ctx.tr("lim_scenario"))
    ctx.next_step("a_scenario_form", f"/business/{ws.id}?tab=scenarios")
    ctx.state.results["narration_facts"] = {
        k: r.get(k)
        for k in ("basis", "assumptions", "baseline", "scenario", "change", "break_even_volume_change_pct", "currency")
    }


# ------------------------------------------------------------ data quality


def compose_quality(ctx: AgentContext) -> None:
    dataset: UploadedDataset = ctx.state.results["dataset"]
    ws = ctx.state.results["workspace"]
    report = dataset.quality_report
    issues = report["issues"]
    ctx.state.summary = ctx.tr(
        "quality_summary",
        file=dataset.original_filename,
        rows=fmt_num(report["row_count"]),
        cols=report["column_count"],
        warnings=sum(1 for i in issues if i["severity"] == "warning"),
        infos=sum(1 for i in issues if i["severity"] == "info"),
    )
    ctx.add_section("list", "t_quality", [{"type": "issue", **i} for i in issues[:20]])
    if dataset.status != "ready":
        ctx.next_step("a_mapping", f"/business/{ws.id}/datasets/{dataset.id}")
    else:
        ctx.next_step("a_open_analysis", f"/business/{ws.id}?tab=data")
    ctx.state.verification.status = "deterministic"
    ctx.state.verification.note = "Findings come directly from the automated data checks."


def _resolve_dataset_any(ctx: AgentContext) -> None:
    resolve_dataset(ctx, allow_unmapped=True)


WORKFLOWS: dict[str, list[Step]] = {
    "business_analysis": [
        Step("resolve_workspace", resolve_workspace),
        Step("resolve_dataset", resolve_dataset),
        Step("analyze_sales_profit_inventory", run_overview),
        Step("compose_findings", compose_overview),
        Step("explain_results", explain("business_explanation"), requires_llm=True),
        Step("verify_output", verify),
    ],
    "forecasting": [
        Step("resolve_workspace", resolve_workspace),
        Step("resolve_dataset", resolve_dataset),
        Step("forecast_revenue", run_forecast),
        Step("compose_forecast", compose_forecast),
        Step("explain_results", explain_if_facts("forecast_explanation"), requires_llm=True),
        Step("verify_output", verify),
    ],
    "what_if": [
        Step("resolve_workspace", resolve_workspace),
        Step("resolve_dataset", resolve_dataset),
        Step("extract_assumptions", extract_parameters),
        Step("simulate_scenario", run_scenario),
        Step("compose_scenario", compose_scenario),
        Step("explain_results", explain("scenario_explanation"), requires_llm=True),
        Step("verify_output", verify),
    ],
    "data_quality": [
        Step("resolve_workspace", resolve_workspace),
        Step("resolve_dataset", _resolve_dataset_any),
        Step("summarise_data_quality", compose_quality),
    ],
}
