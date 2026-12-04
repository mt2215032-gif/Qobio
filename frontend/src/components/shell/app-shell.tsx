"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { CubeMark } from "@/components/ui/card";
import { useAuth } from "@/lib/auth";
import { useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import { LanguageToggle, ThemeToggle } from "./controls";

const NAV: { href: string; key: MessageKey; icon: ReactNode }[] = [
  { href: "/dashboard", key: "nav.dashboard", icon: <path d="M4 13h6V4H4zM14 20h6v-9h-6zM4 20h6v-4H4zM14 4v4h6V4z" /> },
  { href: "/assistant", key: "nav.assistant", icon: <path d="M5 5h14v10H9l-4 4z" /> },
  { href: "/career", key: "nav.career", icon: <path d="M4 18 9 12l4 3 7-9M14 6h6v6" /> },
  { href: "/business", key: "nav.business", icon: <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /> },
];

function NavIcon({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" className="size-[18px] shrink-0" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      {children}
    </svg>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  // eslint-disable-next-line react-hooks/set-state-in-effect -- close the mobile menu after navigation
  useEffect(() => setOpen(false), [pathname]);

  const links = (
    <ul className="flex flex-col gap-1 md:flex-row md:items-center">
      {NAV.map((item) => {
        const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
        return (
          <li key={item.href}>
            <Link
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                active ? "bg-primary-wash text-primary" : "text-ink-soft hover:bg-sunken hover:text-ink"
              }`}
            >
              <NavIcon>{item.icon}</NavIcon>
              {t(item.key)}
            </Link>
          </li>
        );
      })}
    </ul>
  );

  return (
    <div className="min-h-dvh">
      <a href="#main" className="skip-link">
        {t("a11y.skip")}
      </a>
      <header className="no-print sticky top-0 z-30 border-b border-line bg-surface/90 backdrop-blur">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-4 px-4 sm:px-6">
          <Link href="/dashboard" className="flex items-center gap-2.5">
            <CubeMark className="size-8" />
            <span className="font-display text-xl text-ink">{t("app.name")}</span>
          </Link>
          <nav aria-label={t("a11y.menu")} className="hidden flex-1 md:block">
            {links}
          </nav>
          <div className="ms-auto flex items-center gap-1 md:ms-0">
            <LanguageToggle persist />
            <ThemeToggle />
            <Link
              href="/settings"
              aria-current={pathname === "/settings" ? "page" : undefined}
              className="hidden items-center gap-2 rounded-lg px-2 py-1.5 text-sm text-ink-soft hover:bg-sunken sm:flex"
              title={t("nav.settings")}
            >
              <span aria-hidden className="grid size-7 place-items-center rounded-full bg-highlight-wash font-display text-sm text-ink">
                {user.full_name.trim().charAt(0).toUpperCase()}
              </span>
              <span className="sr-only">{t("nav.settings")}</span>
            </Link>
            <button type="button" onClick={logout} className="hidden rounded-lg px-2.5 py-1.5 text-sm text-ink-soft hover:bg-sunken hover:text-ink sm:block">
              {t("nav.logout")}
            </button>
            <button
              type="button"
              className="grid size-9 place-items-center rounded-lg text-ink hover:bg-sunken md:hidden"
              aria-expanded={open}
              aria-controls="mobile-nav"
              aria-label={open ? t("a11y.close") : t("a11y.menu")}
              onClick={() => setOpen((v) => !v)}
            >
              <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden>
                {open ? <path d="M6 6l12 12M18 6 6 18" strokeLinecap="round" /> : <path d="M4 7h16M4 12h16M4 17h16" strokeLinecap="round" />}
              </svg>
            </button>
          </div>
        </div>
        {open && (
          <nav id="mobile-nav" aria-label={t("a11y.menu")} className="border-t border-line bg-surface px-4 pb-4 pt-2 md:hidden">
            {links}
            <div className="mt-2 flex gap-2 border-t border-line pt-2">
              <Link href="/settings" className="rounded-lg px-3 py-2 text-sm text-ink-soft hover:bg-sunken">
                {t("nav.settings")}
              </Link>
              <button type="button" onClick={logout} className="rounded-lg px-3 py-2 text-sm text-ink-soft hover:bg-sunken">
                {t("nav.logout")}
              </button>
            </div>
          </nav>
        )}
      </header>
      <main id="main" className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {children}
      </main>
    </div>
  );
}
