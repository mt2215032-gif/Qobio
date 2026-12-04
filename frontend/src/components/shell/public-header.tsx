"use client";

import Link from "next/link";
import { CubeMark } from "@/components/ui/card";
import { useI18n } from "@/lib/i18n";
import { LanguageToggle, ThemeToggle } from "./controls";

export function PublicHeader({ showAuthLinks = true }: { showAuthLinks?: boolean }) {
  const { t } = useI18n();
  return (
    <header className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4 sm:px-6">
      <Link href="/" className="flex items-center gap-2.5">
        <CubeMark className="size-8" />
        <span className="font-display text-xl text-ink">{t("app.name")}</span>
      </Link>
      <div className="ms-auto flex items-center gap-1">
        <LanguageToggle />
        <ThemeToggle />
        {showAuthLinks && (
          <Link href="/login" className="rounded-lg px-3 py-1.5 text-sm font-medium text-ink-soft hover:bg-sunken hover:text-ink">
            {t("nav.login")}
          </Link>
        )}
      </div>
    </header>
  );
}
