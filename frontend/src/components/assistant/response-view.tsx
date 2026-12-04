"use client";

// Renders a structured AgentResponse. Every section kind the backend emits
// has a renderer; unknown kinds fall back to a plain list so nothing is lost.

import Link from "next/link";
import { BarChart, ForecastChart } from "@/components/charts";
import { Badge } from "@/components/ui/card";
import { fmtCompact, fmtMoney, fmtNumber, fmtPct, currencyLabel } from "@/lib/format";
import { hasKey, useI18n, type Locale } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { AgentResponse, Resource, Section } from "@/lib/types";

export type OptionChoice = { workspace_id?: string; role_key?: string; prompt?: string; label: string };

type Item = Record<string, unknown>;
const str = (v: unknown) => (typeof v === "string" ? v : v === null || v === undefined ? "" : String(v));
const num = (v: unknown) => (typeof v === "number" ? v : Number(v));

function formatValue(value: unknown, unit: unknown, locale: Locale): string {
  if (typeof value !== "number") return str(value) || "—";
  if (unit === "%") return fmtPct(value, locale);
  if (typeof unit === "string" && unit) return fmtMoney(value, unit, locale);
  return fmtNumber(value, locale, Number.isInteger(value) ? 0 : 1);
}

function Resources({ items }: { items: Resource[] }) {
  const { t } = useI18n();
  if (!items?.length) return null;
  return (
    <ul className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1">
      {items.map((r) => (
        <li key={r.url}>
          <a href={r.url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary underline-offset-2 hover:underline">
            {r.title} <span className="sr-only">({t("common.external")})</span>
            <span aria-hidden>↗</span>
          </a>
        </li>
      ))}
    </ul>
  );
}

function Metrics({ items }: { items: Item[] }) {
  const { locale } = useI18n();
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3">
      {items.map((m) => (
        <div key={str(m.key)} className="rounded-lg border border-line bg-surface px-3 py-2.5">
          <dt className="text-xs text-ink-muted">{str(m.label)}</dt>
          <dd className={`num mt-0.5 text-lg font-medium ${m.unit === "%" && num(m.value) < 0 ? "text-bad" : "text-ink"}`}>{formatValue(m.value, m.unit, locale)}</dd>
        </div>
      ))}
    </dl>
  );
}

function Chart({ section }: { section: Section }) {
  const { t, locale } = useI18n();
  const d = section.data as Record<string, unknown>;
  const unit = str(d.unit);
  const money = (v: number) => fmtMoney(v, unit, locale);
  const axis = (v: number) => fmtCompact(v, locale);
  if (d.type === "forecast") {
    return (
      <ForecastChart
        title={section.title}
        history={(d.history as { period: string; revenue: number }[]) ?? []}
        forecast={(d.forecast as { period: string; forecast: number; low: number; high: number }[]) ?? []}
        format={money}
        formatAxis={axis}
        labels={{ actual: t("biz.fc_history"), forecast: t("biz.fc_forecast"), range: t("biz.fc_range"), low: t("biz.fc_low"), high: t("biz.fc_high") }}
      />
    );
  }
  const points = ((d.points as Item[]) ?? []).map((p) => ({
    label: str(p[str(d.x)]),
    value: num(p[str(d.y)]),
    muted: p.complete === false,
    note: p.complete === false ? t("biz.incomplete") : undefined,
  }));
  return (
    <BarChart
      title={section.title}
      subtitle={unit ? currencyLabel(unit, locale) : undefined}
      points={points}
      format={money}
      formatAxis={axis}
      valueLabel={t("col.revenue")}
    />
  );
}

function Table({ items }: { items: Item[] }) {
  const { t, locale } = useI18n();
  if (!items.length) return null;
  const columns = Object.keys(items[0]);
  const label = (k: string) => (hasKey(`col.${k}`) ? t(`col.${k}` as MessageKey) : k);
  const cell = (key: string, value: unknown) => {
    if (key === "metric" && hasKey(`biz.m_${str(value)}`)) return t(`biz.m_${str(value)}` as MessageKey);
    if (key === "chosen") return value ? "✓" : "";
    if (typeof value === "number") return key.endsWith("_pct") ? fmtPct(value, locale) : fmtNumber(value, locale, Number.isInteger(value) ? 0 : 2);
    return str(value) || "—";
  };
  return (
    <div className="overflow-x-auto rounded-lg border border-line">
      <table className="w-full text-sm">
        <thead className="bg-sunken text-ink-muted">
          <tr>
            {columns.map((c) => (
              <th key={c} scope="col" className="px-3 py-2 text-start font-medium">
                {label(c)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((row, i) => (
            <tr key={i} className={`border-t border-line ${row.chosen ? "bg-primary-wash/60" : ""}`}>
              {columns.map((c) => (
                <td key={c} className={`px-3 py-1.5 ${typeof row[c] === "number" ? "num" : ""}`}>
                  {cell(c, row[c])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ListItem({ item }: { item: Item }) {
  const { t, locale } = useI18n();
  switch (item.type) {
    case "issue": {
      const key = `ds.issue_${str(item.code)}`;
      const tone = item.severity === "error" ? "bad" : item.severity === "warning" ? "warn" : "neutral";
      return (
        <div className="flex items-start gap-2">
          <Badge tone={tone}>{t(`ds.sev_${str(item.severity)}` as MessageKey)}</Badge>
          <span>{hasKey(key) ? t(key as MessageKey, { column: str(item.column), count: fmtNumber(num(item.count), locale) }) : str(item.code)}</span>
        </div>
      );
    }
    case "slow_mover":
      return (
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <span>
            <Badge tone="warn">{t("biz.slow_movers")}</Badge> <span className="ms-1">{str(item.name)}</span>
          </span>
          <span className="text-xs text-ink-muted">
            {t("biz.units_week", { n: fmtNumber(num(item.units_per_week), locale, 1) })} · {t("biz.days_since", { n: num(item.days_since_last_sale) })}
          </span>
        </div>
      );
    case "stockout_risk":
      return (
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <span>
            <Badge tone="bad">{t("biz.stockout")}</Badge> <span className="ms-1">{str(item.name)}</span>
          </span>
          <span className="text-xs text-ink-muted">
            {t("assistant.stock_cover", { stock: fmtNumber(num(item.stock_on_hand), locale), days: fmtNumber(num(item.days_of_cover), locale, 1) })}
          </span>
        </div>
      );
    case "opportunity":
      return (
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <a href={str(item.source_url)} target="_blank" rel="noopener noreferrer" className="font-medium text-primary hover:underline">
            {str(item.title)} · {str(item.organization)} <span aria-hidden>↗</span>
            <span className="sr-only">({t("common.external")})</span>
          </a>
          <Badge tone={item.is_expired ? "neutral" : num(item.days_to_deadline) <= 14 ? "warn" : "primary"}>
            {item.is_expired ? t("career.expired") : item.deadline ? t("career.days_left", { n: num(item.days_to_deadline) }) : t("career.no_deadline")}
          </Badge>
        </div>
      );
    default:
      return <span>{str(item.text ?? item.label ?? item.name ?? JSON.stringify(item))}</span>;
  }
}

function SkillsGap({ items }: { items: Item[] }) {
  const { t } = useI18n();
  return (
    <ul className="space-y-3">
      {items.map((s) => {
        const status = str(s.status) as "met" | "partial" | "missing";
        return (
          <li key={str(s.skill_key)} className="rounded-lg border border-line bg-surface px-3 py-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium text-ink">{str(s.name)}</span>
              <span className="flex items-center gap-2 text-xs text-ink-muted">
                <span className="num">
                  {num(s.current_level)}/{num(s.target_level)}
                </span>
                <Badge tone={status === "met" ? "good" : status === "partial" ? "warn" : "bad"}>{t(`career.${status}`)}</Badge>
              </span>
            </div>
            {s.why ? <p className="mt-1 text-sm text-ink-soft">{str(s.why)}</p> : null}
            <Resources items={(s.resources as Resource[]) ?? []} />
          </li>
        );
      })}
    </ul>
  );
}

function PlanItems({ items }: { items: Item[] }) {
  const { t } = useI18n();
  return (
    <ol className="space-y-2.5">
      {items.map((s) => (
        <li key={str(s.id)} className="flex gap-3 rounded-lg border border-line bg-surface px-3 py-2.5">
          <span aria-hidden className={`mt-1 size-2.5 shrink-0 rounded-full ${s.status === "done" ? "bg-good" : s.status === "in_progress" ? "bg-highlight" : "bg-line-strong"}`} />
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium text-ink">{str(s.name)}</span>
              <Badge>{t("career.stage", { n: num(s.stage) })}</Badge>
            </div>
            <p className="mt-0.5 text-sm text-ink-soft">{str(s.milestone)}</p>
            <Resources items={(s.resources as Resource[]) ?? []} />
          </div>
        </li>
      ))}
    </ol>
  );
}

function Recommendations({ items }: { items: Item[] }) {
  const { t } = useI18n();
  return (
    <ul className="space-y-2.5">
      {items.map((r) => (
        <li key={str(r.id)} className="rounded-lg border border-line border-s-4 border-s-highlight bg-surface px-3 py-2.5">
          <p className="font-medium text-ink">{str(r.title)}</p>
          <p className="mt-0.5 text-sm text-ink-soft">{str(r.body)}</p>
          <Badge className="mt-1.5">{t(`biz.rec_status_${str(r.status)}` as MessageKey)}</Badge>
        </li>
      ))}
    </ul>
  );
}

/** Sections that carry no items or data (e.g. no recommendations fired) are not shown as empty headings. */
const SELF_CONTAINED = new Set(["chart", "skills_gap", "plan", "text"]);
function hasContent(s: Section) {
  return SELF_CONTAINED.has(s.kind) || (s.items?.length ?? 0) > 0 || Object.keys(s.data ?? {}).length > 0;
}

export function SectionView({ section, onChoose, disabled }: { section: Section; onChoose?: (choice: OptionChoice) => void; disabled?: boolean }) {
  const items = section.items ?? [];
  let body: React.ReactNode;
  switch (section.kind) {
    case "metrics":
      body = <Metrics items={items} />;
      break;
    case "chart":
      return (
        <div className="rounded-lg border border-line bg-surface p-3">
          <Chart section={section} />
        </div>
      );
    case "table":
      body = <Table items={items} />;
      break;
    case "skills_gap":
      body = <SkillsGap items={items} />;
      break;
    case "plan":
      body = <PlanItems items={items} />;
      break;
    case "recommendations":
      body = <Recommendations items={items} />;
      break;
    case "options":
      body = (
        <div className="flex flex-wrap gap-2">
          {items.map((o) => (
            <button
              key={str(o.workspace_id ?? o.role_key ?? o.prompt ?? o.label)}
              type="button"
              disabled={disabled}
              onClick={() => onChoose?.({ label: str(o.label), workspace_id: o.workspace_id as string | undefined, role_key: o.role_key as string | undefined, prompt: o.prompt as string | undefined })}
              className="rounded-full border border-primary/40 bg-primary-wash px-3.5 py-1.5 text-sm text-primary hover:bg-primary hover:text-primary-ink disabled:opacity-50"
              title={str(o.description) || undefined}
            >
              {str(o.label)}
            </button>
          ))}
        </div>
      );
      break;
    case "limitations":
      return (
        <aside className="rounded-lg bg-sunken px-3.5 py-3 text-sm text-ink-soft">
          <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-ink-muted">{section.title}</h4>
          <ul className="list-disc space-y-1 ps-5">
            {items.map((i, k) => (
              <li key={k}>{str(i.text)}</li>
            ))}
          </ul>
        </aside>
      );
    case "next_steps":
      return (
        <nav aria-label={section.title} className="flex flex-wrap gap-2">
          {items.map((i) => (
            <Link key={str(i.href)} href={str(i.href)} className="rounded-lg border border-line-strong bg-raised px-3 py-1.5 text-sm text-ink hover:border-primary hover:text-primary">
              {str(i.label)} <span aria-hidden className="rtl:rotate-180 inline-block">→</span>
            </Link>
          ))}
        </nav>
      );
    default:
      body = items.length ? (
        <ul className="space-y-2 text-sm">
          {items.map((i, k) => (
            <li key={k} className="rounded-lg border border-line bg-surface px-3 py-2">
              <ListItem item={i} />
            </li>
          ))}
        </ul>
      ) : null;
  }
  if (!body) return null;
  return (
    <section>
      <h4 className="mb-2 text-sm font-semibold text-ink-soft">{section.title}</h4>
      {body}
    </section>
  );
}

export function Provenance({ response }: { response: AgentResponse }) {
  const { t } = useI18n();
  const v = response.verification;
  const text =
    v.status === "verified"
      ? t("assistant.v_verified", { n: v.checked_claims })
      : v.status === "rejected_fallback"
        ? t("assistant.v_rejected", { claims: v.unsupported_claims.join("، ") })
        : v.status === "deterministic"
          ? t("assistant.v_deterministic")
          : t("assistant.v_na");
  return (
    <details className="group rounded-lg border border-line text-sm">
      <summary className="flex cursor-pointer list-none items-center gap-2 px-3 py-2 text-ink-muted hover:text-ink">
        <span aria-hidden className="transition-transform group-open:rotate-90 rtl:group-open:-rotate-90">›</span>
        {t("assistant.how")}
        <Badge tone={response.summary_source === "llm" ? "primary" : "neutral"} className="ms-auto">
          {response.summary_source === "llm" ? t("assistant.source_llm") : t("assistant.source_template")}
        </Badge>
      </summary>
      <div className="space-y-2 border-t border-line px-3 py-2.5">
        <p className="text-ink-soft">{text}</p>
        <div>
          <h5 className="mb-1 text-xs font-medium text-ink-muted">{t("assistant.steps")}</h5>
          <ol className="flex flex-wrap gap-1.5">
            {response.steps.map((s, i) => (
              <li key={i} className="inline-flex items-center gap-1 rounded-md bg-sunken px-2 py-0.5 font-mono text-[11px] text-ink-soft" dir="ltr">
                <span aria-hidden className={s.status === "completed" ? "text-good" : s.status === "skipped" ? "text-ink-muted" : "text-bad"}>
                  {s.status === "completed" ? "✓" : s.status === "skipped" ? "–" : "×"}
                </span>
                {s.step}
                <span className="sr-only">{t(`step.${s.status}`)}</span>
                <span className="text-ink-muted">{s.duration_ms}ms</span>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </details>
  );
}

export function ResponseView({ response, onChoose, disabled }: { response: AgentResponse; onChoose?: (choice: OptionChoice) => void; disabled?: boolean }) {
  const { t } = useI18n();
  return (
    <div className="space-y-4">
      {response.status !== "completed" && (
        <Badge tone={response.status === "failed" ? "bad" : "warn"}>{response.status === "failed" ? t("assistant.status_failed") : t("assistant.status_needs_input")}</Badge>
      )}
      <p className="whitespace-pre-line leading-relaxed text-ink">{response.summary}</p>
      {response.sections.filter(hasContent).map((s, i) => (
        <SectionView key={`${s.kind}-${i}`} section={s} onChoose={onChoose} disabled={disabled} />
      ))}
      <Provenance response={response} />
    </div>
  );
}
