"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useI18n, type Locale } from "@/lib/i18n";
import { applyTheme, currentTheme, type Theme } from "@/lib/theme";

export function LanguageToggle({ persist = false }: { persist?: boolean }) {
  const { t, locale, setLocale } = useI18n();
  const next: Locale = locale === "ar" ? "en" : "ar";
  return (
    <button
      type="button"
      lang={next}
      aria-label={t("nav.language_label")}
      className="rounded-lg px-2.5 py-1.5 text-sm font-medium text-ink-soft hover:bg-sunken hover:text-ink"
      onClick={async () => {
        if (persist) {
          try {
            await api("/users/me", { method: "PATCH", body: { preferred_locale: next } });
          } catch {
            // The cookie still switches the interface; the account keeps its old preference.
          }
        }
        setLocale(next);
      }}
    >
      {t("nav.language")}
    </button>
  );
}

export function ThemeToggle() {
  const { t } = useI18n();
  const [theme, setTheme] = useState<Theme>("light");
  // eslint-disable-next-line react-hooks/set-state-in-effect -- read the server-rendered attribute after mount
  useEffect(() => setTheme(currentTheme()), []);
  const next: Theme = theme === "dark" ? "light" : "dark";
  return (
    <button
      type="button"
      aria-label={next === "dark" ? t("nav.theme_dark") : t("nav.theme_light")}
      title={next === "dark" ? t("nav.theme_dark") : t("nav.theme_light")}
      className="grid size-9 place-items-center rounded-lg text-ink-soft hover:bg-sunken hover:text-ink"
      onClick={() => {
        applyTheme(next);
        setTheme(next);
      }}
    >
      {theme === "dark" ? (
        <svg viewBox="0 0 24 24" className="size-5" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.8">
          <circle cx="12" cy="12" r="4.5" />
          <path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8" strokeLinecap="round" />
        </svg>
      ) : (
        <svg viewBox="0 0 24 24" className="size-5" aria-hidden fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" strokeLinejoin="round" />
        </svg>
      )}
    </button>
  );
}
