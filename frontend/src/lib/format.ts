import type { Locale } from "./i18n";

const tag = (locale: Locale) => (locale === "ar" ? "ar-EG-u-nu-latn" : "en-GB");

/** In Arabic, wraps a number in Unicode LTR isolates so signs and % keep their
 * order inside right-to-left text ("+4.5%" instead of "%4.5+"). */
export const isolate = (text: string, locale: Locale) => (locale === "ar" ? `\u2066${text}\u2069` : text);

export function fmtNumber(value: number | null | undefined, locale: Locale, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  // `+ 0` turns -0 into 0, so a rounded-away negative never shows as "-0".
  const n = new Intl.NumberFormat(tag(locale), { maximumFractionDigits: digits, minimumFractionDigits: 0, signDisplay: "auto" }).format(value + 0);
  return isolate(n === "-0" ? "0" : n, locale);
}

/** Auto-compact for axis ticks and tiles: 1,284 / 12.9K / 4.2M. */
export function fmtCompact(value: number, locale: Locale): string {
  if (Math.abs(value) < 10_000) return fmtNumber(value, locale);
  return isolate(new Intl.NumberFormat(tag(locale), { notation: "compact", maximumFractionDigits: 1 }).format(value), locale);
}

const CURRENCY_AR: Record<string, string> = { EGP: "ج.م", SAR: "ر.س", AED: "د.إ", USD: "دولار", EUR: "يورو" };

export function currencyLabel(code: string, locale: Locale): string {
  return locale === "ar" ? (CURRENCY_AR[code] ?? code) : code;
}

export function fmtMoney(value: number | null | undefined, currency: string, locale: Locale, digits = 0): string {
  if (value === null || value === undefined) return "—";
  return `${fmtNumber(value, locale, digits)} ${currencyLabel(currency, locale)}`;
}

export function fmtPct(value: number | null | undefined, locale: Locale, signed = false): string {
  if (value === null || value === undefined) return "—";
  const sign = signed && value > 0 ? "+" : "";
  const n = new Intl.NumberFormat(tag(locale), { maximumFractionDigits: 1 }).format(value);
  return isolate(`${sign}${n}%`, locale);
}

export function fmtDate(value: string | null | undefined, locale: Locale, withTime = false): string {
  if (!value) return "—";
  const date = new Date(value.length === 10 ? `${value}T00:00:00` : value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat(tag(locale), {
    year: "numeric",
    month: "short",
    day: "numeric",
    ...(withTime ? { hour: "2-digit", minute: "2-digit" } : {}),
  }).format(date);
}

export function fmtBytes(bytes: number, locale: Locale): string {
  const fmt = (v: number, d: number) => new Intl.NumberFormat(tag(locale), { maximumFractionDigits: d }).format(v);
  if (bytes < 1024) return isolate(`${bytes} B`, locale);
  if (bytes < 1024 * 1024) return isolate(`${fmt(bytes / 1024, 0)} KB`, locale);
  return isolate(`${fmt(bytes / (1024 * 1024), 1)} MB`, locale);
}
