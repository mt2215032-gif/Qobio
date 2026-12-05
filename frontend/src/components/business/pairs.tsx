"use client";

import { Kpi } from "@/components/business/overview";
import { DataTable } from "@/components/business/table";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import { Notice } from "@/components/ui/feedback";
import { fmtDate, fmtNumber, fmtPct } from "@/lib/format";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { AssociationsResult, PairRule } from "@/lib/types";

const VERDICT_TONE = { held_up: "good", did_not_hold_up: "warn", too_few_holdout_orders: "neutral" } as const;
const AVAIL_TONE = { in_stock: "good", sold_recently: "good", out_of_stock: "bad", not_sold_recently: "warn", unknown: "neutral" } as const;

export function PairsView({ result }: { result: AssociationsResult }) {
  const { t, locale } = useI18n();
  if (result.status !== "ok") {
    const key = `pa.r_${result.reason}`;
    const have = result.reason === "too_few_orders" ? result.orders : result.multi_item_orders;
    const need = result.reason === "too_few_orders" ? result.required_orders : result.required_multi_item_orders;
    const text = hasKey(key) ? t(key as MessageKey, { have: fmtNumber(Number(have ?? 0), locale), need: String(need ?? "") }) : String(result.explanation ?? result.reason);
    return <Notice tone="warn">{text}</Notice>;
  }
  return (
    <div className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi label={t("pa.kpi_orders")} value={fmtNumber(result.orders, locale)} />
        <Kpi label={t("pa.kpi_multi")} value={fmtPct(result.multi_item_share_pct, locale)} note={fmtNumber(result.multi_item_orders, locale)} />
        <Kpi label={t("pa.kpi_avg")} value={fmtNumber(result.avg_products_per_order, locale, 2)} />
        <Kpi label={t("pa.kpi_held")} value={fmtNumber(result.held_up, locale)} />
      </div>
      <Card>
        <CardHeader
          title={t("pa.title")}
          lead={t("pa.method", {
            date: fmtDate(result.holdout_from, locale),
            n: fmtNumber(result.holdout_orders, locale),
            min: String(result.thresholds.min_orders_together),
            lift: fmtNumber(result.thresholds.min_lift, locale, 1),
          })}
          level={3}
        />
        {result.rules.length === 0 ? (
          <p className="text-sm text-ink-muted">{t("pa.none")}</p>
        ) : (
          <>
            <DataTable<PairRule>
              caption={t("pa.title")}
              rows={result.rules}
              rowKey={(r) => `${r.if_bought}→${r.also_bought}`}
              rowClass={(r) => (r.holdout_verdict === "held_up" ? "text-ink" : "text-ink-muted")}
              columns={[
                { key: "if", label: t("col.if_bought"), cell: (r) => r.if_bought },
                { key: "then", label: t("col.also_bought"), cell: (r) => r.also_bought },
                { key: "conf", label: t("col.confidence_pct"), numeric: true, cell: (r) => fmtPct(r.confidence_pct, locale) },
                { key: "base", label: t("col.baseline_pct"), numeric: true, cell: (r) => fmtPct(r.baseline_pct, locale) },
                { key: "lift", label: t("col.lift"), numeric: true, cell: (r) => fmtNumber(r.lift, locale, 2) },
                {
                  key: "later",
                  label: t("col.verdict"),
                  cell: (r) => (
                    <Badge tone={VERDICT_TONE[r.holdout_verdict]}>
                      {t(`pa.verdict_${r.holdout_verdict}` as MessageKey)}
                      {r.holdout.confidence_pct !== null && <span className="num">· {fmtPct(r.holdout.confidence_pct, locale)}</span>}
                    </Badge>
                  ),
                },
                { key: "avail", label: t("col.availability"), cell: (r) => <Badge tone={AVAIL_TONE[r.suggested_availability]}>{t(`pa.avail_${r.suggested_availability}` as MessageKey)}</Badge> },
              ]}
            />
            <p className="mt-3 text-xs text-ink-muted">{t("pa.lift_note")}</p>
          </>
        )}
      </Card>
      <Notice>
        <ul className="list-disc space-y-1 ps-4">
          <li>{t("pa.limit_1")}</li>
          <li>{t("pa.limit_2")}</li>
        </ul>
      </Notice>
    </div>
  );
}
