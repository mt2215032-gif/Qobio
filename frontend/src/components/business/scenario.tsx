"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ErrorNotice, Notice, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { fmtMoney, fmtNumber, fmtPct } from "@/lib/format";
import { useAction } from "@/lib/hooks";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { AnalysisRun, ScenarioParams, ScenarioResult } from "@/lib/types";

export function ScenarioPanel({ datasetId, products, initial }: { datasetId: string; products: string[]; initial?: AnalysisRun<ScenarioResult> }) {
  const { t } = useI18n();
  const [form, setForm] = useState({ price: "0", volume: "0", cost: "0", basis: "last_30_days" as ScenarioParams["basis"], product: "" });
  const [run, setRun] = useState<AnalysisRun<ScenarioResult> | undefined>(initial);
  const calc = useAction((body: ScenarioParams) => api<AnalysisRun<ScenarioResult>>(`/business/datasets/${datasetId}/scenarios`, { method: "POST", body }));
  const fields = useFieldErrors(calc.error);

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
      <Card>
        <CardHeader title={t("biz.sc_title")} lead={t("biz.sc_lead")} level={3} />
        <form
          className="flex flex-col gap-3.5"
          onSubmit={async (e) => {
            e.preventDefault();
            const result = await calc.run({
              price_change_pct: Number(form.price),
              volume_change_pct: Number(form.volume),
              unit_cost_change_pct: Number(form.cost),
              basis: form.basis,
              product: form.product || null,
            });
            if (result) setRun(result);
          }}
        >
          {calc.error?.code !== "validation_error" && <ErrorNotice error={calc.error} />}
          <TextField label={t("biz.sc_price")} type="number" dir="ltr" step="0.1" min={-90} max={300} required value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} error={fields.price_change_pct} />
          <TextField label={t("biz.sc_volume")} type="number" dir="ltr" step="0.1" min={-100} max={500} required value={form.volume} onChange={(e) => setForm({ ...form, volume: e.target.value })} error={fields.volume_change_pct} />
          <TextField label={t("biz.sc_cost")} type="number" dir="ltr" step="0.1" min={-90} max={300} required value={form.cost} onChange={(e) => setForm({ ...form, cost: e.target.value })} error={fields.unit_cost_change_pct} />
          <SelectField
            label={t("biz.sc_basis")}
            value={form.basis}
            onChange={(e) => setForm({ ...form, basis: e.target.value as ScenarioParams["basis"] })}
            options={[
              { value: "last_30_days", label: t("biz.sc_basis_30") },
              { value: "full_period", label: t("biz.sc_basis_full") },
            ]}
          />
          {products.length > 0 && (
            <SelectField
              label={t("biz.sc_product")}
              value={form.product}
              onChange={(e) => setForm({ ...form, product: e.target.value })}
              options={[{ value: "", label: t("biz.sc_all_products") }, ...products.map((p) => ({ value: p, label: p }))]}
            />
          )}
          <Button type="submit" pending={calc.pending} className="self-start">
            {t("biz.sc_run")}
          </Button>
        </form>
      </Card>
      {run && <ScenarioView result={run.result} />}
    </div>
  );
}

export function ScenarioView({ result }: { result: ScenarioResult }) {
  const { t, locale } = useI18n();
  if (result.status !== "ok") {
    return <Notice tone="warn">{hasKey(`biz.sc_r_${result.reason}`) ? t(`biz.sc_r_${result.reason}` as MessageKey) : result.reason}</Notice>;
  }
  const money = (v: number | undefined) => fmtMoney(v, result.currency, locale);
  const hasProfit = result.baseline.gross_profit !== undefined;
  const rows: { key: string; base: string; next: string; change: string }[] = [
    { key: "revenue", base: money(result.baseline.revenue), next: money(result.scenario.revenue), change: `${money(result.change.revenue)} (${fmtPct(result.change.revenue_pct, locale, true)})` },
  ];
  if (hasProfit) {
    rows.push(
      { key: "cost", base: money(result.baseline.cost), next: money(result.scenario.cost), change: "" },
      {
        key: "gross_profit",
        base: money(result.baseline.gross_profit),
        next: money(result.scenario.gross_profit),
        change: `${money(result.change.gross_profit)} (${fmtPct(result.change.gross_profit_pct, locale, true)})`,
      },
      { key: "gross_margin_pct", base: fmtPct(result.baseline.gross_margin_pct, locale), next: fmtPct(result.scenario.gross_margin_pct, locale), change: "" },
    );
  }
  return (
    <Card>
      <CardHeader title={t("biz.sc_scenario")} lead={`${t("biz.sc_basis")}: ${result.basis.start} → ${result.basis.end} · ${fmtNumber(result.basis.rows, locale)} ${t("col.rows")}`} level={3} />
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-ink-muted">
            <tr className="border-b border-line">
              <th className="py-2 text-start font-medium">{t("col.metric")}</th>
              <th className="py-2 text-end font-medium">{t("biz.sc_baseline")}</th>
              <th className="py-2 text-end font-medium">{t("biz.sc_scenario")}</th>
              <th className="py-2 text-end font-medium">{t("biz.sc_change")}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.key} className="border-b border-line last:border-0">
                <td className="py-2 text-ink">{t(`biz.m_${r.key}` as MessageKey)}</td>
                <td className="num py-2 text-end text-ink-soft">{r.base}</td>
                <td className="num py-2 text-end font-semibold text-ink">{r.next}</td>
                <td className="num py-2 text-end text-ink-soft">{r.change}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!hasProfit && <Notice className="mt-3">{t("biz.sc_no_cost")}</Notice>}
      {result.break_even_volume_change_pct !== undefined && result.break_even_volume_change_pct !== null && (
        <p className="mt-3 text-sm text-ink-soft">{t("biz.sc_breakeven", { pct: fmtNumber(result.break_even_volume_change_pct, locale, 1) })}</p>
      )}
      <p className="mt-3 text-xs text-ink-muted">{t("biz.sc_caveat")}</p>
    </Card>
  );
}
