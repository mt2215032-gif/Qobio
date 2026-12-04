"use client";

import Link from "next/link";
import { Meter } from "@/components/charts";
import { buttonClass } from "@/components/ui/button";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import { ErrorNotice, Loading, Notice } from "@/components/ui/feedback";
import { useAuth } from "@/lib/auth";
import { fmtDate } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import { pick, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Capabilities, Progress, Workspace } from "@/lib/types";

const EXAMPLES: MessageKey[] = ["assistant.ex1", "assistant.ex4", "assistant.ex3"];

export default function DashboardPage() {
  const { t, locale } = useI18n();
  const { user } = useAuth();
  const progress = useApi<Progress>("/career/progress");
  const workspaces = useApi<Workspace[]>("/business/workspaces");
  const caps = useApi<Capabilities>("/assistant/capabilities");

  return (
    <div>
      <header className="mb-8">
        <h1 className="text-3xl text-ink sm:text-4xl">{t("dash.hello", { name: user.full_name.split(" ")[0] })}</h1>
        <p className="mt-1 text-ink-muted">{t("dash.lead")}</p>
      </header>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader title={t("dash.career_title")} action={<Link href="/career" className="text-sm text-primary hover:underline">{t("common.open")}</Link>} />
          {progress.loading && !progress.data ? (
            <Loading />
          ) : progress.error ? (
            <ErrorNotice error={progress.error} onRetry={progress.reload} />
          ) : progress.data?.plan ? (
            <div className="space-y-4">
              <div>
                <div className="mb-1.5 flex items-baseline justify-between gap-2">
                  <span className="font-medium text-ink">{pick(progress.data.plan.role, "title", locale)}</span>
                  <span className="num text-sm text-ink-muted">{progress.data.plan.progress.pct}%</span>
                </div>
                <Meter value={progress.data.plan.progress.pct} label={t("dash.plan_progress", { done: progress.data.plan.progress.done, total: progress.data.plan.progress.total })} />
                <p className="mt-1.5 text-sm text-ink-muted">{t("dash.plan_progress", { done: progress.data.plan.progress.done, total: progress.data.plan.progress.total })}</p>
              </div>
              {progress.data.next_items.length > 0 && (
                <div>
                  <h3 className="mb-2 text-sm font-medium text-ink-soft">{t("dash.next_steps")}</h3>
                  <ul className="space-y-1.5">
                    {progress.data.next_items.map((item) => (
                      <li key={item.id} className="flex items-center gap-2 text-sm">
                        <span aria-hidden className="size-1.5 rounded-full bg-primary" />
                        {pick(item, "name", locale)}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div>
                <h3 className="mb-2 text-sm font-medium text-ink-soft">{t("dash.deadlines")}</h3>
                {progress.data.opportunities.deadlines_within_14_days.length === 0 ? (
                  <p className="text-sm text-ink-muted">{t("dash.no_deadlines")}</p>
                ) : (
                  <ul className="space-y-1.5">
                    {progress.data.opportunities.deadlines_within_14_days.map((o) => (
                      <li key={o.id} className="flex items-center justify-between gap-2 text-sm">
                        <span className="truncate">{o.title} · {o.organization}</span>
                        <Badge tone="warn">{t("career.days_left", { n: o.days_to_deadline ?? 0 })}</Badge>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <p className="text-ink-muted">{t("dash.career_empty")}</p>
              <Link href="/career?tab=profile" className={buttonClass("primary", "sm")}>
                {t("dash.career_cta")}
              </Link>
            </div>
          )}
        </Card>

        <Card>
          <CardHeader title={t("dash.business_title")} action={<Link href="/business" className="text-sm text-primary hover:underline">{t("common.open")}</Link>} />
          {workspaces.loading && !workspaces.data ? (
            <Loading />
          ) : workspaces.error ? (
            <ErrorNotice error={workspaces.error} onRetry={workspaces.reload} />
          ) : workspaces.data && workspaces.data.length > 0 ? (
            <ul className="divide-y divide-line">
              {workspaces.data.map((ws) => (
                <li key={ws.id}>
                  <Link href={`/business/${ws.id}`} className="flex items-center justify-between gap-3 py-3 hover:text-primary">
                    <span className="font-medium">{ws.name}</span>
                    <span className="text-sm text-ink-muted">
                      {t("dash.workspace_files", { n: ws.dataset_count })} · {fmtDate(ws.created_at, locale)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <div className="space-y-3">
              <p className="text-ink-muted">{t("dash.business_empty")}</p>
              <Link href="/business" className={buttonClass("primary", "sm")}>
                {t("dash.business_cta")}
              </Link>
            </div>
          )}
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader title={t("dash.ask_title")} lead={t("dash.ask_lead")} />
          <div className="flex flex-wrap gap-2">
            {EXAMPLES.map((key) => (
              <Link
                key={key}
                href={`/assistant?q=${encodeURIComponent(t(key))}`}
                className="rounded-full border border-line-strong bg-surface px-4 py-2 text-sm text-ink-soft hover:border-primary hover:text-primary"
              >
                {t(key)}
              </Link>
            ))}
          </div>
          {caps.data && !caps.data.ai_provider.available && <Notice className="mt-4">{t("dash.ai_off")}</Notice>}
        </Card>
      </div>
    </div>
  );
}
