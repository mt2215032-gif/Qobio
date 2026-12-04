"use client";

import { ForecastChart } from "@/components/charts";
import { Card, CardHeader } from "@/components/ui/card";
import { Notice } from "@/components/ui/feedback";
import { fmtCompact, fmtMoney, fmtNumber, fmtPct } from "@/lib/format";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { ForecastResult } from "@/lib/types";

export function ForecastView({ result }: { result: ForecastResult }) {
  const { t, locale } = useI18n();
  const g = t(`biz.g_${result.granularity}` as MessageKey);
  if (result.status !== "ok") {
    const reason = hasKey(`biz.fc_r_${result.reason}`)
      ? t(`biz.fc_r_${result.reason}` as MessageKey, { need: result.required_periods ?? "", have: result.complete_periods ?? 0, g })
      : result.explanation;
    return <Notice tone="warn">{t("biz.fc_rejected", { reason })}</Notice>;
  }
  const method = (m: string) => (hasKey(`biz.fc_m_${m}`) ? t(`biz.fc_m_${m}` as MessageKey) : m);
  const money = (v: number) => fmtMoney(v, result.currency, locale);
  return (
    <div className="space-y-5">
      <Card>
        <ForecastChart
          title={t("biz.fc_title")}
          history={result.history}
          forecast={result.forecast}
          format={money}
          formatAxis={(v) => fmtCompact(v, locale)}
          labels={{ actual: t("biz.fc_history"), forecast: t("biz.fc_forecast"), range: t("biz.fc_range"), low: t("biz.fc_low"), high: t("biz.fc_high") }}
        />
        <p className="mt-3 text-sm text-ink-soft">{t("biz.fc_method", { method: method(result.method) })}</p>
      </Card>
      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title={t("biz.fc_backtest", { n: result.backtest.holdout_periods })} level={3} />
          <table className="w-full text-sm">
            <thead className="text-ink-muted">
              <tr className="border-b border-line">
                <th className="py-1.5 text-start font-medium">{t("col.method")}</th>
                <th className="py-1.5 text-end font-medium">{t("col.mae")}</th>
                <th className="py-1.5 text-end font-medium">{t("col.wape_pct")}</th>
              </tr>
            </thead>
            <tbody>
              {result.backtest.results.map((r) => (
                <tr key={r.method} className={`border-b border-line last:border-0 ${r.method === result.method ? "font-semibold text-ink" : "text-ink-soft"}`}>
                  <td className="py-1.5">
                    {method(r.method)}
                    {r.method === result.method && <span className="ms-2 text-xs text-primary">({t("biz.fc_chosen")})</span>}
                  </td>
                  <td className="num py-1.5 text-end">{fmtNumber(r.mae, locale)}</td>
                  <td className="num py-1.5 text-end">{fmtPct(r.wape_pct, locale)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <Card>
          <CardHeader title={t("biz.fc_forecast")} level={3} />
          <table className="w-full text-sm">
            <thead className="text-ink-muted">
              <tr className="border-b border-line">
                <th className="py-1.5 text-start font-medium">{g}</th>
                <th className="py-1.5 text-end font-medium">{t("biz.fc_low")}</th>
                <th className="py-1.5 text-end font-medium">{t("biz.fc_point")}</th>
                <th className="py-1.5 text-end font-medium">{t("biz.fc_high")}</th>
              </tr>
            </thead>
            <tbody>
              {result.forecast.map((f) => (
                <tr key={f.period} className="border-b border-line last:border-0 text-ink-soft">
                  <td className="num py-1.5">{f.period}</td>
                  <td className="num py-1.5 text-end">{money(f.low)}</td>
                  <td className="num py-1.5 text-end font-semibold text-ink">{money(f.forecast)}</td>
                  <td className="num py-1.5 text-end">{money(f.high)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 text-xs text-ink-muted">{t("biz.fc_range_note")}</p>
        </Card>
      </div>
      <Notice>
        <ul className="list-disc space-y-1 ps-4">
          <li>{t("biz.fc_limit_1")}</li>
          <li>{t("biz.fc_limit_2")}</li>
        </ul>
      </Notice>
    </div>
  );
}
