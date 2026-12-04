import { cookies } from "next/headers";
import { LOCALE_COOKIE, translate, type Locale } from "./i18n/core";
import type { MessageKey } from "./i18n/en";

export async function serverI18n() {
  const locale: Locale = (await cookies()).get(LOCALE_COOKIE)?.value === "en" ? "en" : "ar";
  return { locale, t: (key: MessageKey, vars?: Record<string, string | number>) => translate(locale, key, vars) };
}
