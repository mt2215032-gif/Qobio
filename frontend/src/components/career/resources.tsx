"use client";

import { useI18n } from "@/lib/i18n";
import type { Resource } from "@/lib/types";

export function ResourceLinks({ resources }: { resources: Resource[] }) {
  const { t } = useI18n();
  if (!resources.length) return null;
  return (
    <div className="mt-2">
      <span className="text-xs font-medium text-ink-muted">{t("career.resources")}: </span>
      <ul className="inline-flex flex-wrap gap-x-3 gap-y-1">
        {resources.map((r) => (
          <li key={r.url}>
            <a href={r.url} target="_blank" rel="noopener noreferrer" className="text-xs text-primary underline-offset-2 hover:underline">
              {r.title}
              <span className="text-ink-muted"> · {r.provider}</span> <span aria-hidden>↗</span>
              <span className="sr-only">({t("common.external")})</span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
