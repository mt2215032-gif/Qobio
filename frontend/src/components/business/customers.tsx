"use client";

import { RankedBars } from "@/components/charts";
import { Kpi } from "@/components/business/overview";
import { DataTable } from "@/components/business/table";
import { Card, CardHeader } from "@/components/ui/card";
import { Notice } from "@/components/ui/feedback";
import { fmtDate, fmtMoney, fmtNumber, fmtPct } from "@/lib/format";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { CustomersResult } from "@/lib/types";

export function CustomersView({ result }: { result: CustomersResult }) {
  const { t, locale } = useI18n();
  if (result.status !== "ok") {
    const key = `cu.r_${result.reason}`;
    const text = hasKey(key) ? t(key as MessageKey, { have: String(result.customers ?? 0), need: String(result.required_customers ?? "") }) : String(result.explanation ?? result.reason);
    return <Notice tone="warn">{text}</Notice>;
  }
  const money = (v: number) => fmtMoney(v, result.currency, locale);
  const { totals, lapsing } = result;
  const ev = lapsing.evaluation;
  const seg = (s: string) => t(`cu.seg_${s}` as MessageKey);

  return (
    <div className="space-y-5">
      <p className="text-sm text-ink-muted">
        {t("cu.as_of", { date: fmtDate(result.as_of, locale) })} {t(`cu.basis_${result.frequency_basis}` as MessageKey)}
      </p>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi label={t("cu.kpi_customers")} value={fmtNumber(totals.customers, locale)} />
        <Kpi label={t("cu.kpi_repeat")} value={fmtPct(totals.repeat_share_pct, locale)} note={fmtNumber(totals.repeat_customers, locale)} />
        <Kpi label={t("cu.kpi_top10")} value={fmtPct(totals.top_10pct_revenue_share_pct, locale)} />
        <Kpi label={t("cu.kpi_overdue")} value={fmtNumber(lapsing.overdue_customers, locale)} note={t("cu.kpi_overdue_note", { pct: fmtPct(lapsing.overdue_revenue_share_pct, locale) })} />
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <RankedBars
            title={t("cu.segments_chart")}
            items={result.segments.map((s) => ({ name: seg(s.segment), value: s.revenue_share_pct ?? 0, note: fmtNumber(s.customers, locale) }))}
            format={(v) => fmtPct(v, locale)}
            max={100}
          />
        </Card>
        <Card>
          <CardHeader title={t("cu.segments")} level={3} />
          <DataTable
            caption={t("cu.segments")}
            rows={result.segments}
            rowKey={(s) => s.segment}
            columns={[
              {
                key: "segment",
                label: t("col.segment"),
                cell: (s) => (
                  <>
                    <span className="font-medium text-ink">{seg(s.segment)}</span>
                    <span className="block text-xs text-ink-muted">{t(`cu.segd_${s.segment}` as MessageKey)}</span>
                  </>
                ),
              },
              { key: "customers", label: t("col.customers"), numeric: true, cell: (s) => fmtNumber(s.customers, locale) },
              { key: "revenue", label: t("col.revenue"), numeric: true, cell: (s) => money(s.revenue) },
              { key: "recency", label: t("col.median_recency_days"), numeric: true, cell: (s) => fmtNumber(s.median_recency_days, locale) },
            ]}
          />
        </Card>
      </div>

      <Card>
        <CardHeader title={t("cu.overdue_title")} lead={t("cu.overdue_rule")} level={3} />
        {lapsing.top_overdue.length === 0 ? (
          <p className="text-sm text-ink-muted">{t("cu.overdue_none")}</p>
        ) : (
          <DataTable
            caption={t("cu.overdue_title")}
            rows={lapsing.top_overdue}
            rowKey={(c) => c.customer}
            columns={[
              { key: "customer", label: t("col.customer"), cell: (c) => <span className="text-ink">{c.customer}</span> },
              { key: "segment", label: t("col.segment"), cell: (c) => seg(c.segment) },
              { key: "revenue", label: t("col.revenue"), numeric: true, cell: (c) => money(c.revenue) },
              { key: "last", label: t("col.last_purchase"), end: true, cell: (c) => fmtDate(c.last_purchase, locale) },
              { key: "silent", label: t("col.days_silent"), numeric: true, cell: (c) => fmtNumber(c.days_silent, locale) },
              { key: "gap", label: t("col.usual_gap_days"), numeric: true, cell: (c) => fmtNumber(c.usual_gap_days, locale, 1) },
            ]}
          />
        )}
      </Card>

      <Card>
        <CardHeader title={t("cu.eval_title")} level={3} />
        {ev.status === "ok" ? (
          <>
            <p className="text-sm text-ink-soft">
              {t("cu.eval_body", {
                cutoff: fmtDate(ev.cutoff, locale),
                days: String(ev.holdout_days),
                flagged: fmtNumber(ev.flagged, locale),
                precision: fmtPct(ev.precision_pct, locale),
                eligible: fmtNumber(ev.eligible_customers, locale),
                base: fmtPct(ev.base_rate_pct, locale),
              })}
            </p>
            <Notice tone={(ev.precision_pct ?? 0) > (ev.base_rate_pct ?? 0) ? "good" : "warn"} className="mt-3">
              {(ev.precision_pct ?? 0) > (ev.base_rate_pct ?? 0) ? t("cu.eval_better") : t("cu.eval_not_better")}
            </Notice>
          </>
        ) : (
          <p className="text-sm text-ink-muted">
            {ev.reason === "insufficient_history" ? t("cu.eval_none_history", { need: String(ev.required_days ?? ""), have: String(ev.days ?? "") }) : t("cu.eval_none_customers")}
          </p>
        )}
      </Card>

      <Notice>
        <ul className="list-disc space-y-1 ps-4">
          <li>{t("cu.limit_1")}</li>
          <li>{t("cu.limit_2")}</li>
        </ul>
      </Notice>
    </div>
  );
}
