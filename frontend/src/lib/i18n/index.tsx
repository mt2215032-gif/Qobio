"use client";

import { createContext, useCallback, useContext, useMemo, type ReactNode } from "react";
import { LOCALE_COOKIE, translate, type Locale } from "./core";
import type { MessageKey } from "./en";

export { hasKey, LOCALE_COOKIE, pick, translate, type Locale } from "./core";

type I18n = {
  locale: Locale;
  dir: "rtl" | "ltr";
  t: (key: MessageKey, vars?: Record<string, string | number>) => string;
  setLocale: (locale: Locale) => void;
};

const I18nContext = createContext<I18n | null>(null);

export function setLocaleCookie(locale: Locale) {
  document.cookie = `${LOCALE_COOKIE}=${locale}; path=/; max-age=${60 * 60 * 24 * 365}; samesite=lax`;
}

export function I18nProvider({ locale, children }: { locale: Locale; children: ReactNode }) {
  const t = useCallback((key: MessageKey, vars?: Record<string, string | number>) => translate(locale, key, vars), [locale]);
  const setLocale = useCallback((next: Locale) => {
    setLocaleCookie(next);
    // The <html lang/dir> attributes are rendered on the server from the cookie.
    window.location.reload();
  }, []);
  const value = useMemo<I18n>(() => ({ locale, dir: locale === "ar" ? "rtl" : "ltr", t, setLocale }), [locale, t, setLocale]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside I18nProvider");
  return ctx;
}
