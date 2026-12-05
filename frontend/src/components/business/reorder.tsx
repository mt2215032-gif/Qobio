"use client";

import { useState } from "react";
import { Kpi } from "@/components/business/overview";
import { DataTable } from "@/components/business/table";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import { ErrorNotice, Notice, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { currencyLabel, fmtMoney, fmtNumber, fmtPct } from "@/lib/format";
import { useAction } from "@/lib/hooks";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { AnalysisRun, ReorderLine, ReorderParams, ReorderResult } from "@/lib/types";

export function ReorderPanel({ datasetId, currency, initial, readOnly }: { datasetId: string; currency: string; initial?: AnalysisRun<ReorderResult>; readOnly: boolean }) {
  const { t, locale } = useI18n();
  const p = initial?.parameters as Partial<ReorderParams> | undefined;
  const [form, setForm] = useState({
    budget: p?.budget ? String(p.budget) : "",
    horizon: String(p?.horizon_days ?? 30),
    objective: (p?.objective ?? "gross_profit") as ReorderParams["objective"],
    minCov: String(p?.min_coverage_pct ?? 0),
  });
  const [run, setRun] = useState<AnalysisRun<ReorderResult> | undefined>(initial);
  const solve = useAction((body: ReorderParams) => api<AnalysisRun<ReorderResult>>(`/business/datasets/${datasetId}/analyses/reorder`, { method: "POST", body }));
  const fields = useFieldErrors(solve.error);

  if (readOnly) return run ? <ReorderView result={run.result} /> : null;
  return (
    <div className="grid gap-5 xl:grid-cols-[320px_minmax(0,1fr)]">
      <Card className="self-start">
        <CardHeader title={t("ro.title")} lead={t("ro.lead")} level={3} />
        <form
          className="flex flex-col gap-3.5"
          onSubmit={async (e) => {
            e.preventDefault();
            const result = await solve.run({
              budget: Number(form.budget),
              horizon_days: Number(form.horizon),
              objective: form.objective,
              min_coverage_pct: Number(form.minCov),
            });
            if (result) setRun(result);
          }}
        >
          {solve.error?.code !== "validation_error" && <ErrorNotice error={solve.error} />}
          <TextField label={t("ro.budget", { cur: currencyLabel(currency, locale) })} type="number" dir="ltr" min={1} step="any" required value={form.budget} onChange={(e) => setForm({ ...form, budget: e.target.value })} error={fields.budget} />
          <TextField label={t("ro.horizon")} type="number" dir="ltr" min={7} max={90} required value={form.horizon} onChange={(e) => setForm({ ...form, horizon: e.target.value })} error={fields.horizon_days} />
          <SelectField
            label={t("ro.objective")}
            value={form.objective}
            onChange={(e) => setForm({ ...form, objective: e.target.value as ReorderParams["objective"] })}
            options={[
              { value: "gross_profit", label: t("ro.obj_gross_profit") },
              { value: "revenue", label: t("ro.obj_revenue") },
            ]}
          />
          <TextField label={t("ro.min_cov")} hint={t("ro.min_cov_hint")} type="number" dir="ltr" min={0} max={100} required value={form.minCov} onChange={(e) => setForm({ ...form, minCov: e.target.value })} error={fields.min_coverage_pct} />
          <Button type="submit" pending={solve.pending} className="self-start">
            {t("ro.run")}
          </Button>
        </form>
      </Card>
      <div className="min-w-0">{run && <ReorderView result={run.result} />}</div>
    </div>
  );
}

export function ReorderView({ result }: { result: ReorderResult }) {
  const { t, locale } = useI18n();
  const cur = result.currency ?? "";
  const money = (v: number | null | undefined) => fmtMoney(v, cur, locale);
  if (result.status !== "ok") {
    const key = `ro.r_${result.reason}`;
    const text = hasKey(key)
      ? t(key as MessageKey, { cols: ((result.required as string[] | undefined) ?? []).join(", "), need: money(result.budget_for_minimum_coverage) })
      : String(result.explanation ?? result.reason);
    return <Notice tone="warn">{text}</Notice>;
  }
  if (result.nothing_to_order) return <Notice tone="good">{t("ro.nothing", { days: String(result.parameters.horizon_days) })}</Notice>;
  const s = result.summary;
  const ex = result.excluded;
  return (
    <div className="space-y-5">
      <Notice tone={result.optimal ? "good" : "warn"}>{result.optimal ? t("ro.optimal") : t("ro.not_optimal", { status: result.solver_status })}</Notice>
      <div className="grid gap-3 sm:grid-cols-2 2xl:grid-cols-4">
        <Kpi label={t("ro.kpi_spend")} value={money(s.spend)} note={t("ro.kpi_spend_note", { budget: money(s.budget) })} />
        <Kpi label={t("ro.kpi_units")} value={fmtNumber(s.units_ordered, locale)} note={`${fmtNumber(s.products_ordered, locale)} / ${fmtNumber(s.products_considered, locale)}`} />
        <Kpi label={t("ro.kpi_covered")} value={fmtPct(s.need_covered_pct, locale)} />
        <Kpi label={t("ro.kpi_gp")} value={money(s.expected_gross_profit)} note={t("ro.kpi_gp_note")} />
      </div>
      <Card>
        <CardHeader title={t("ro.plan")} lead={result.budget_to_cover_all_need !== undefined ? t("ro.need_all", { amount: money(result.budget_to_cover_all_need) }) : undefined} level={3} />
        <DataTable<ReorderLine>
          caption={t("ro.plan")}
          rows={result.plan}
          rowKey={(r) => r.product}
          rowClass={(r) => (r.order_units > 0 ? "text-ink" : "text-ink-muted")}
          columns={[
            {
              key: "product",
              label: t("col.product"),
              cell: (r) => (
                <span className="inline-block min-w-[9rem]">
                  {r.product}
                  {r.ran_out_recently && (
                    <Badge tone="warn" className="ms-2 whitespace-nowrap">
                      {t("ro.ran_out")}
                    </Badge>
                  )}
                </span>
              ),
            },
            { key: "order", label: t("col.order_units"), end: true, cell: (r) => (r.order_units > 0 ? <span className="num font-semibold">{fmtNumber(r.order_units, locale)}</span> : <span className="text-xs">{t("ro.skipped")}</span>) },
            { key: "need", label: t("col.need_units"), numeric: true, cell: (r) => fmtNumber(r.need_units, locale) },
            { key: "cost", label: t("col.unit_cost"), numeric: true, cell: (r) => money(r.unit_cost) },
            { key: "spend", label: t("col.spend"), numeric: true, cell: (r) => money(r.spend) },
            { key: "gp", label: t("col.expected_gross_profit"), numeric: true, cell: (r) => money(r.expected_gross_profit) },
            { key: "cover", label: t("col.days_of_cover_after"), numeric: true, cell: (r) => fmtNumber(r.days_of_cover_after, locale) },
          ]}
        />
        {result.plan.some((r) => r.ran_out_recently) && <p className="mt-3 text-xs text-ink-muted">{t("ro.ran_out_note")}</p>}
        {s.products_sold_at_or_below_cost.length > 0 && <Notice tone="warn" className="mt-3">{t("ro.below_cost", { list: s.products_sold_at_or_below_cost.join("، ") })}</Notice>}
      </Card>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title={t("ro.sens_title")} level={3} />
          <DataTable
            caption={t("ro.sens_title")}
            rows={result.budget_sensitivity}
            rowKey={(r) => String(r.budget)}
            columns={[
              { key: "budget", label: t("col.budget"), numeric: true, cell: (r) => money(r.budget) },
              { key: "spend", label: t("col.spend"), numeric: true, cell: (r) => money(r.spend) },
              {
                key: "value",
                label: result.parameters.objective === "gross_profit" ? t("col.expected_gross_profit") : t("col.revenue"),
                numeric: true,
                cell: (r) => money(r.objective_value),
              },
            ]}
          />
        </Card>
        <Notice className="self-start">
          <ul className="list-disc space-y-1 ps-4">
            <li>
              {t("ro.excluded", {
                cover: fmtNumber(ex.stock_covers_horizon.count, locale),
                nosales: fmtNumber(ex.no_recent_sales.count, locale),
                nocost: fmtNumber(ex.missing_cost.count, locale),
              })}
            </li>
            <li>{t("ro.estimates")}</li>
            <li>{t("ro.limit_1")}</li>
            <li>{t("ro.limit_2")}</li>
          </ul>
        </Notice>
      </div>
    </div>
  );
}
