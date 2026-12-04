"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";

/** Tabs backed by the `?tab=` query parameter, so every tab is linkable. */
export function UrlTabs({ tabs, current, label }: { tabs: { key: string; label: string }[]; current: string; label: string }) {
  const pathname = usePathname();
  const params = useSearchParams();
  return (
    <nav aria-label={label} className="mb-6 overflow-x-auto border-b border-line">
      <ul className="flex min-w-max gap-1">
        {tabs.map((tab) => {
          const next = new URLSearchParams(params.toString());
          next.set("tab", tab.key);
          const active = tab.key === current;
          return (
            <li key={tab.key}>
              <Link
                href={`${pathname}?${next.toString()}`}
                aria-current={active ? "page" : undefined}
                className={`-mb-px inline-block border-b-2 px-4 py-2.5 text-sm font-medium transition-colors ${
                  active ? "border-primary text-primary" : "border-transparent text-ink-muted hover:text-ink"
                }`}
              >
                {tab.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
