// Pure i18n helpers, safe to import from server and client code.
import { ar } from "./ar";
import { en, type MessageKey } from "./en";

export type Locale = "ar" | "en";
export const LOCALE_COOKIE = "qubico_locale";
const DICTS: Record<Locale, Record<MessageKey, string>> = { ar, en };

export function translate(locale: Locale, key: MessageKey, vars?: Record<string, string | number>): string {
  const template = DICTS[locale][key] ?? en[key] ?? key;
  if (!vars) return template;
  return template.replace(/\{(\w+)\}/g, (match, name: string) => (name in vars ? String(vars[name]) : match));
}

export function hasKey(key: string): key is MessageKey {
  return key in en;
}

/** Picks the Arabic or English variant of a bilingual record field. */
export function pick<T extends Record<string, unknown>>(record: T, base: string, locale: Locale): string {
  const value = record[`${base}_${locale}`] ?? record[`${base}_en`];
  return typeof value === "string" ? value : "";
}
