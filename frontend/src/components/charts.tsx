"use client";

// Lightweight SVG charts. Spec (docs/design-system.md): bars <= 24px with a
// 4px rounded data end, 2px lines, >= 8px markers with a surface ring,
// hairline grid, one y-axis, hover + keyboard tooltips, and a table view so
// no value is reachable only by hovering. Series colours were validated for
// colour-vision deficiency on both surfaces.

import { useCallback, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { useI18n } from "@/lib/i18n";

export function niceTicks(max: number, count = 4): number[] {
  if (max <= 0) return [0];
  const raw = max / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const ticks = [];
  for (let v = 0; v <= max + step * 0.001; v += step) ticks.push(Number(v.toPrecision(12)));
  if (ticks[ticks.length - 1] < max) ticks.push(Number((ticks[ticks.length - 1] + step).toPrecision(12)));
  return ticks;
}

/** Measures the chart's container so the SVG is drawn at its real pixel width:
 * text and marks keep their specified sizes on phones and in narrow cards. */
function useChartWidth(fallback = 640) {
  const [width, setWidth] = useState(fallback);
  const observer = useRef<ResizeObserver | null>(null);
  const ref = useCallback((el: HTMLDivElement | null) => {
    observer.current?.disconnect();
    if (!el || typeof ResizeObserver === "undefined") return;
    observer.current = new ResizeObserver(([entry]) => {
      const w = Math.round(entry.contentRect.width);
      if (w > 0) setWidth(Math.max(240, w));
    });
    observer.current.observe(el);
  }, []);
  return [ref, width] as const;
}

function ChartFrame({
  title,
  subtitle,
  legend,
  table,
  children,
}: {
  title: string;
  subtitle?: ReactNode;
  legend?: ReactNode;
  table: ReactNode;
  children: ReactNode;
}) {
  const { t } = useI18n();
  const [showTable, setShowTable] = useState(false);
  const id = useId();
  return (
    <figure className="m-0" aria-labelledby={`${id}-t`}>
      <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
        <figcaption id={`${id}-t`} className="font-medium text-ink">
          {title}
          {subtitle && <span className="ms-2 text-sm font-normal text-ink-muted">{subtitle}</span>}
        </figcaption>
        <button type="button" className="text-xs text-primary underline-offset-2 hover:underline" onClick={() => setShowTable((v) => !v)} aria-expanded={showTable}>
          {showTable ? t("common.hide_table") : t("common.show_table")}
        </button>
      </div>
      {legend}
      {showTable ? <div className="max-h-80 overflow-auto rounded-lg border border-line">{table}</div> : children}
    </figure>
  );
}

function Tooltip({ x, yPct, width, children }: { x: number; yPct: number; width: number; children: ReactNode }) {
  // Positioned in percentages of the SVG box so it scales with the chart.
  const left = Math.min(Math.max((x / width) * 100, 12), 88);
  return (
    <div
      role="status"
      className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-full rounded-lg border border-line bg-raised px-3 py-2 text-xs shadow-[var(--shadow-card)]"
      style={{ left: `${left}%`, top: `calc(${Math.max(yPct, 8)}% - 8px)` }}
      dir="auto"
    >
      {children}
    </div>
  );
}

function SimpleTable({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <table className="w-full text-sm">
      <thead className="sticky top-0 bg-sunken text-start text-ink-muted">
        <tr>
          {head.map((h) => (
            <th key={h} scope="col" className="px-3 py-2 text-start font-medium">
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-t border-line">
            {r.map((c, j) => (
              <td key={j} className={`px-3 py-1.5 ${j > 0 ? "num" : ""}`}>
                {c}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// ------------------------------------------------------------------ bar chart
export type BarPoint = { label: string; value: number; muted?: boolean; note?: string };

export function BarChart({
  title,
  subtitle,
  points,
  format,
  formatAxis,
  valueLabel,
  height = 220,
}: {
  title: string;
  subtitle?: ReactNode;
  points: BarPoint[];
  format: (v: number) => string;
  formatAxis: (v: number) => string;
  valueLabel: string;
  height?: number;
}) {
  const [box, width] = useChartWidth();
  const pad = { top: 12, right: 8, bottom: 28, left: 52 };
  const [active, setActive] = useState<number | null>(null);
  const max = Math.max(0, ...points.map((p) => p.value));
  const min = Math.min(0, ...points.map((p) => p.value));
  const ticks = niceTicks(max);
  const top = ticks[ticks.length - 1] || 1;
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;
  const y = (v: number) => pad.top + innerH - ((v - Math.min(min, 0)) / (top - Math.min(min, 0))) * innerH;
  const band = innerW / Math.max(points.length, 1);
  const barW = Math.min(24, Math.max(2, band - 2));
  const labelEvery = Math.ceil(points.length / Math.max(2, Math.floor(innerW / 72)));

  const onKey = (e: KeyboardEvent, i: number) => {
    if (e.key === "ArrowRight") setActive(Math.min(points.length - 1, i + 1));
    if (e.key === "ArrowLeft") setActive(Math.max(0, i - 1));
  };

  return (
    <ChartFrame
      title={title}
      subtitle={subtitle}
      table={<SimpleTable head={["", valueLabel]} rows={points.map((p) => [p.label + (p.note ? ` (${p.note})` : ""), format(p.value)])} />}
    >
      <div ref={box} className="relative" dir="ltr" onPointerLeave={() => setActive(null)}>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-auto w-full overflow-visible" role="img" aria-label={title}>
          {ticks.map((tick) => (
            <g key={tick}>
              <line x1={pad.left} x2={width - pad.right} y1={y(tick)} y2={y(tick)} stroke="var(--chart-grid)" strokeWidth={1} />
              <text x={pad.left - 8} y={y(tick)} dy="0.32em" textAnchor="end" fontSize={11} fill="var(--chart-axis)" className="num">
                {formatAxis(tick)}
              </text>
            </g>
          ))}
          {points.map((p, i) => {
            const cx = pad.left + band * i + band / 2;
            const y0 = y(0);
            const y1 = y(p.value);
            const h = Math.abs(y0 - y1);
            const r = Math.min(4, h, barW / 2);
            const up = p.value >= 0;
            const x0 = cx - barW / 2;
            const path = up
              ? `M${x0},${y0} V${y1 + r} Q${x0},${y1} ${x0 + r},${y1} H${x0 + barW - r} Q${x0 + barW},${y1} ${x0 + barW},${y1 + r} V${y0} Z`
              : `M${x0},${y0} V${y1 - r} Q${x0},${y1} ${x0 + r},${y1} H${x0 + barW - r} Q${x0 + barW},${y1} ${x0 + barW},${y1 - r} V${y0} Z`;
            return (
              <g
                key={p.label + i}
                tabIndex={0}
                role="graphics-symbol"
                aria-label={`${p.label}: ${format(p.value)}${p.note ? ` (${p.note})` : ""}`}
                onPointerEnter={() => setActive(i)}
                onFocus={() => setActive(i)}
                onBlur={() => setActive(null)}
                onKeyDown={(e) => onKey(e, i)}
                className="outline-none"
              >
                <rect x={pad.left + band * i} y={pad.top} width={band} height={innerH} fill="transparent" />
                <path d={path} fill="var(--series-1)" opacity={p.muted ? 0.35 : active === null || active === i ? 1 : 0.7} />
                {i % labelEvery === 0 && (
                  <text x={cx} y={height - 8} textAnchor="middle" fontSize={11} fill="var(--chart-axis)">
                    {p.label}
                  </text>
                )}
              </g>
            );
          })}
          <line x1={pad.left} x2={width - pad.right} y1={y(0)} y2={y(0)} stroke="var(--line-strong)" strokeWidth={1} />
        </svg>
        {active !== null && points[active] && (
          <Tooltip x={pad.left + band * active + band / 2} yPct={(y(Math.max(points[active].value, 0)) / height) * 100} width={width}>
            <div className="num text-sm font-semibold text-ink">{format(points[active].value)}</div>
            <div className="text-ink-muted" dir="auto">
              {points[active].label}
              {points[active].note ? ` · ${points[active].note}` : ""}
            </div>
          </Tooltip>
        )}
      </div>
    </ChartFrame>
  );
}

// ------------------------------------------------------------------ forecast
export function ForecastChart({
  title,
  history,
  forecast,
  format,
  formatAxis,
  labels,
}: {
  title: string;
  history: { period: string; revenue: number }[];
  forecast: { period: string; forecast: number; low: number; high: number }[];
  format: (v: number) => string;
  formatAxis: (v: number) => string;
  labels: { actual: string; forecast: string; range: string; low: string; high: string };
}) {
  const [box, width] = useChartWidth();
  const height = 240;
  const pad = { top: 12, right: 16, bottom: 28, left: 56 };
  const svgRef = useRef<SVGSVGElement>(null);
  const [active, setActive] = useState<number | null>(null);
  const all = useMemo(
    () => [
      ...history.map((h) => ({ period: h.period, actual: h.revenue as number | null, f: null as number | null, low: null as number | null, high: null as number | null })),
      ...forecast.map((f) => ({ period: f.period, actual: null, f: f.forecast, low: f.low, high: f.high })),
    ],
    [history, forecast],
  );
  const max = Math.max(1, ...all.map((p) => Math.max(p.actual ?? 0, p.high ?? 0)));
  const ticks = niceTicks(max);
  const top = ticks[ticks.length - 1];
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;
  const x = (i: number) => pad.left + (all.length <= 1 ? innerW / 2 : (i / (all.length - 1)) * innerW);
  const y = (v: number) => pad.top + innerH - (v / top) * innerH;
  const h0 = history.length;
  const histPath = history.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.revenue)}`).join(" ");
  // The forecast line starts at the last actual point so the two connect.
  const fcPoints = [...(h0 ? [{ i: h0 - 1, v: history[h0 - 1].revenue }] : []), ...forecast.map((f, k) => ({ i: h0 + k, v: f.forecast }))];
  const fcPath = fcPoints.map((p, k) => `${k ? "L" : "M"}${x(p.i)},${y(p.v)}`).join(" ");
  const band =
    forecast.length > 0
      ? [
          ...(h0 ? [`M${x(h0 - 1)},${y(history[h0 - 1].revenue)}`] : []),
          ...forecast.map((f, k) => `${h0 || k ? "L" : "M"}${x(h0 + k)},${y(f.high)}`),
          ...forecast
            .slice()
            .reverse()
            .map((f, k) => `L${x(h0 + forecast.length - 1 - k)},${y(f.low)}`),
          "Z",
        ].join(" ")
      : "";
  const labelEvery = Math.ceil(all.length / Math.max(2, Math.floor(innerW / 72)));

  const onMove = (clientX: number) => {
    const svg = svgRef.current;
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    const px = ((clientX - rect.left) / rect.width) * width;
    const i = Math.round(((px - pad.left) / innerW) * (all.length - 1));
    setActive(Math.max(0, Math.min(all.length - 1, i)));
  };
  const p = active !== null ? all[active] : null;

  return (
    <ChartFrame
      title={title}
      legend={
        <ul className="mb-2 flex flex-wrap gap-4 text-xs text-ink-soft">
          <li className="flex items-center gap-1.5">
            <span aria-hidden className="inline-block h-0.5 w-4 rounded" style={{ background: "var(--series-1)" }} />
            {labels.actual}
          </li>
          <li className="flex items-center gap-1.5">
            <span aria-hidden className="inline-block h-0.5 w-4 rounded" style={{ background: "var(--series-2)" }} />
            {labels.forecast}
          </li>
          <li className="flex items-center gap-1.5">
            <span aria-hidden className="inline-block h-2.5 w-4 rounded-sm" style={{ background: "var(--series-2)", opacity: 0.18 }} />
            {labels.range}
          </li>
        </ul>
      }
      table={
        <SimpleTable
          head={["", labels.actual, labels.forecast, labels.low, labels.high]}
          rows={all.map((r) => [r.period, r.actual !== null ? format(r.actual) : "—", r.f !== null ? format(r.f) : "—", r.low !== null ? format(r.low) : "—", r.high !== null ? format(r.high) : "—"])}
        />
      }
    >
      <div
        ref={box}
        className="relative"
        dir="ltr"
        tabIndex={0}
        role="group"
        aria-label={title}
        onPointerMove={(e) => onMove(e.clientX)}
        onPointerLeave={() => setActive(null)}
        onBlur={() => setActive(null)}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") setActive((a) => Math.min(all.length - 1, (a ?? -1) + 1));
          if (e.key === "ArrowLeft") setActive((a) => Math.max(0, (a ?? all.length) - 1));
        }}
      >
        <svg ref={svgRef} viewBox={`0 0 ${width} ${height}`} className="h-auto w-full touch-none overflow-visible" aria-hidden>
          {ticks.map((tick) => (
            <g key={tick}>
              <line x1={pad.left} x2={width - pad.right} y1={y(tick)} y2={y(tick)} stroke="var(--chart-grid)" strokeWidth={1} />
              <text x={pad.left - 8} y={y(tick)} dy="0.32em" textAnchor="end" fontSize={11} fill="var(--chart-axis)">
                {formatAxis(tick)}
              </text>
            </g>
          ))}
          {all.map((pt, i) =>
            i % labelEvery === 0 ? (
              <text key={pt.period} x={x(i)} y={height - 8} textAnchor="middle" fontSize={11} fill="var(--chart-axis)">
                {pt.period}
              </text>
            ) : null,
          )}
          {band && <path d={band} fill="var(--series-2)" opacity={0.12} />}
          <path d={histPath} fill="none" stroke="var(--series-1)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          <path d={fcPath} fill="none" stroke="var(--series-2)" strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
          {h0 > 0 && <circle cx={x(h0 - 1)} cy={y(history[h0 - 1].revenue)} r={4} fill="var(--series-1)" stroke="var(--surface-raised)" strokeWidth={2} />}
          {forecast.length > 0 && (
            <circle cx={x(all.length - 1)} cy={y(forecast[forecast.length - 1].forecast)} r={4} fill="var(--series-2)" stroke="var(--surface-raised)" strokeWidth={2} />
          )}
          {active !== null && <line x1={x(active)} x2={x(active)} y1={pad.top} y2={pad.top + innerH} stroke="var(--line-strong)" strokeWidth={1} />}
        </svg>
        {p && active !== null && (
          <Tooltip x={x(active)} yPct={(y(p.actual ?? p.high ?? 0) / height) * 100} width={width}>
            <div className="mb-1 text-ink-muted">{p.period}</div>
            {p.actual !== null && (
              <div className="flex items-center gap-2">
                <span aria-hidden className="inline-block h-0.5 w-3" style={{ background: "var(--series-1)" }} />
                <span className="num font-semibold text-ink">{format(p.actual)}</span>
                <span className="text-ink-muted">{labels.actual}</span>
              </div>
            )}
            {p.f !== null && (
              <>
                <div className="flex items-center gap-2">
                  <span aria-hidden className="inline-block h-0.5 w-3" style={{ background: "var(--series-2)" }} />
                  <span className="num font-semibold text-ink">{format(p.f)}</span>
                  <span className="text-ink-muted">{labels.forecast}</span>
                </div>
                <div className="num mt-0.5 text-ink-muted">
                  {format(p.low ?? 0)} – {format(p.high ?? 0)}
                </div>
              </>
            )}
          </Tooltip>
        )}
      </div>
    </ChartFrame>
  );
}

// ------------------------------------------------------------------ ranked list
/** Horizontal ranked bars in HTML: follows the page direction, every value labelled. */
export function RankedBars({ items, format, title, max }: { items: { name: string; value: number; note?: string }[]; format: (v: number) => string; title: string; max?: number }) {
  const top = max ?? Math.max(1, ...items.map((i) => Math.abs(i.value)));
  return (
    <figure className="m-0">
      <figcaption className="mb-3 font-medium text-ink">{title}</figcaption>
      <ol className="space-y-2.5">
        {items.map((item) => (
          <li key={item.name} className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1 text-sm">
            <span className="flex min-w-0 items-baseline gap-2 text-ink-soft">
              <span className="truncate" title={item.name} dir="auto">
                {item.name}
              </span>
              {item.note && <span className="num shrink-0 text-xs text-ink-muted">{item.note}</span>}
            </span>
            <span className="num text-ink">{format(item.value)}</span>
            <span className="col-span-2 h-2 rounded-full bg-sunken" aria-hidden>
              <span
                className="block h-2 rounded-full"
                style={{ width: `${Math.max(2, (Math.abs(item.value) / top) * 100)}%`, background: item.value < 0 ? "var(--series-2)" : "var(--series-1)" }}
              />
            </span>
          </li>
        ))}
      </ol>
    </figure>
  );
}

/** A 0–100 meter for single headline percentages (readiness, plan progress). */
export function Meter({ value, label }: { value: number; label: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(clamped)} aria-label={label} className="h-2.5 w-full rounded-full bg-sunken">
      <div className="h-2.5 rounded-full bg-primary transition-[width]" style={{ width: `${clamped}%` }} />
    </div>
  );
}
