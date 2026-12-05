"use client";

import { BarChart, RankedBars } from "@/components/charts";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import { Notice } from "@/components/ui/feedback";
import { currencyLabel, fmtCompact, fmtDate, fmtMoney, fmtNumber, fmtPct } from "@/lib/format";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { OverviewResult } from "@/lib/types";

export function Kpi({ label, value, note, tone }: { label: string; value: string; note?: string; tone?: "good" | "bad" }) {
  return (
    <div className="rounded-[var(--radius-card)] border border-line bg-raised p-4 shadow-[var(--shadow-card)]">
      <p className="text-sm text-ink-muted">{label}</p>
      <p className="num mt-1 whitespace-nowrap text-xl font-semibold text-ink xl:text-2xl">{value}</p>
      {note && <p className={`mt-1 text-xs ${tone === "good" ? "text-good" : tone === "bad" ? "text-bad" : "text-ink-muted"}`}>{note}</p>}
    </div>
  );
}

export function OverviewView({ result }: { result: OverviewResult }) {
  const { t, locale } = useI18n();
  if (result.status !== "ok") return <Notice tone="warn">{t("biz.no_usable_rows")}</Notice>;
  const cur = result.currency;
  const money = (v: number) => fmtMoney(v, cur, locale);
  const axis = (v: number) => fmtCompact(v, locale);
  const p = result.profitability;
  const profitOk = p.status === "ok" || p.status === "partial";
  const cmp = result.comparison;
  const g = t(`biz.g_${result.period.granularity}` as MessageKey);

  return (
    <div className="space-y-5">
      <p className="text-sm text-ink-muted">
        {t("biz.period", { start: fmtDate(result.period.start, locale), end: fmtDate(result.period.end, locale), days: result.period.days })}
      </p>
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi
          label={t("biz.kpi_revenue")}
          value={money(result.totals.revenue)}
          note={
            cmp.status === "ok"
              ? `${fmtPct(cmp.change_pct, locale, true)} ${t("biz.kpi_change", { period: cmp.previous_period })}`
              : t("biz.change_unavailable")
          }
          tone={cmp.status === "ok" && cmp.change_pct !== null ? (cmp.change_pct >= 0 ? "good" : "bad") : undefined}
        />
        <Kpi label={t("biz.kpi_transactions")} value={fmtNumber(result.totals.transactions, locale)} />
        <Kpi label={t("biz.kpi_avg_ticket")} value={money(result.totals.avg_transaction_value ?? NaN)} />
        {profitOk ? (
          <Kpi label={t("biz.kpi_gross_profit")} value={money(p.gross_profit)} note={`${t("biz.kpi_margin")}: ${fmtPct(p.gross_margin_pct, locale)}`} />
        ) : (
          <Kpi label={t("biz.kpi_gross_profit")} value="—" note={t("biz.profit_unavailable")} />
        )}
      </div>

      <Card>
        <BarChart
          title={t("biz.revenue_by", { g })}
          subtitle={currencyLabel(cur, locale)}
          points={result.by_period.map((b) => ({ label: b.period, value: b.revenue, muted: !b.complete, note: b.complete ? undefined : t("biz.incomplete") }))}
          format={money}
          formatAxis={axis}
          valueLabel={t("col.revenue")}
        />
        {result.by_period.some((b) => !b.complete) && <p className="mt-2 text-xs text-ink-muted">{t("biz.incomplete_note")}</p>}
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <BarChart
            title={t("biz.weekday")}
            subtitle={currencyLabel(cur, locale)}
            points={result.by_weekday.map((w) => ({ label: t(`biz.wd_${w.weekday}` as MessageKey), value: w.avg_per_day }))}
            format={money}
            formatAxis={axis}
            valueLabel={t("col.revenue")}
            height={180}
          />
        </Card>
        {result.products ? (
          <Card>
            <RankedBars
              title={t("biz.top_products")}
              items={result.products.top.map((x) => ({ name: x.name, value: x.revenue, note: x.share_pct !== undefined ? fmtPct(x.share_pct, locale) : undefined }))}
              format={money}
            />
            <p className="mt-3 text-sm text-ink-soft">
              {t("biz.products_count", { n: result.products.count })} · {t("biz.pareto", { n: result.products.products_for_80pct_revenue })}
            </p>
          </Card>
        ) : result.categories ? (
          <Card>
            <RankedBars title={t("biz.categories")} items={result.categories.map((x) => ({ name: x.name, value: x.revenue }))} format={money} />
          </Card>
        ) : null}
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title={t("biz.profit")} level={3} />
          {!profitOk ? (
            <Notice>{t("biz.profit_unavailable")}</Notice>
          ) : (
            <div className="space-y-3">
              {p.status === "partial" && <Notice tone="warn">{t("biz.profit_partial", { pct: fmtNumber(p.coverage_pct, locale, 1) })}</Notice>}
              <dl className="grid grid-cols-3 gap-3 text-sm">
                <div>
                  <dt className="text-ink-muted">{t("biz.m_revenue")}</dt>
                  <dd className="num text-ink">{money(p.revenue_covered)}</dd>
                </div>
                <div>
                  <dt className="text-ink-muted">{t("biz.m_cost")}</dt>
                  <dd className="num text-ink">{money(p.cost)}</dd>
                </div>
                <div>
                  <dt className="text-ink-muted">{t("biz.m_gross_profit")}</dt>
                  <dd className="num font-semibold text-ink">{money(p.gross_profit)}</dd>
                </div>
              </dl>
              {p.negative_margin_products.length > 0 && (
                <div>
                  <h4 className="mb-1 text-sm font-medium text-bad">{t("biz.negative_margin")}</h4>
                  <ul className="text-sm text-ink-soft">
                    {p.negative_margin_products.map((x) => (
                      <li key={x.name}>
                        {x.name}: <span className="num">{money(x.gross_profit)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
          <p className="mt-3 text-xs text-ink-muted">{t("biz.net_profit_note")}</p>
        </Card>

        <Card>
          <CardHeader title={t("biz.inventory")} level={3} />
          {result.inventory.status !== "ok" ? (
            <Notice>{t("biz.inventory_unavailable")}</Notice>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <h4 className="mb-1 text-sm font-medium text-ink">{t("biz.fast_movers")}</h4>
                <ul className="space-y-1 text-sm text-ink-soft">
                  {result.inventory.fast_movers.map((m) => (
                    <li key={m.name}>
                      {m.name} · <span className="num">{t("biz.units_week", { n: fmtNumber(m.units_per_week, locale, 1) })}</span>
                    </li>
                  ))}
                </ul>
              </div>
              <div>
                <h4 className="mb-1 text-sm font-medium text-ink">{t("biz.slow_movers")}</h4>
                <ul className="space-y-1 text-sm text-ink-soft">
                  {result.inventory.slow_movers.length === 0 && <li>{t("common.none")}</li>}
                  {result.inventory.slow_movers.map((m) => (
                    <li key={m.name}>
                      {m.name} · {t("biz.days_since", { n: m.days_since_last_sale })}
                    </li>
                  ))}
                </ul>
              </div>
              {result.inventory.stock?.stockout_risk && result.inventory.stock.stockout_risk.length > 0 && (
                <div className="sm:col-span-2">
                  <h4 className="mb-1 text-sm font-medium text-warn">{t("biz.stockout")}</h4>
                  <ul className="space-y-1 text-sm text-ink-soft">
                    {result.inventory.stock.stockout_risk.map((m) => (
                      <li key={m.name}>
                        {m.name} · {t("biz.days_cover", { n: fmtNumber(m.days_of_cover, locale, 1) })}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>

      <DataNotes result={result} />
    </div>
  );
}

function DataNotes({ result }: { result: OverviewResult }) {
  const { t } = useI18n();
  const excluded = Object.values(result.data_notes.excluded).reduce((a, b) => a + b, 0);
  return (
    <Card>
      <CardHeader title={t("biz.data_notes")} level={3} />
      <ul className="space-y-1.5 text-sm text-ink-soft">
        {excluded > 0 && <li>{t("biz.excluded", { n: excluded })}</li>}
        {result.data_notes.warnings.map((w) => (
          <li key={w.code}>
            <Badge tone="warn" className="me-2">
              !
            </Badge>
            {hasKey(`biz.warn_${w.code}`) ? t(`biz.warn_${w.code}` as MessageKey, { count: w.count }) : w.explanation}
          </li>
        ))}
        <li className="text-ink-muted">
          {t("biz.lineage", { rev: result.lineage.revenue_formula, cost: result.lineage.cost_formula ?? "—" })}
        </li>
      </ul>
    </Card>
  );
}
