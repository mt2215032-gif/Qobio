"use client";

import Link from "next/link";
import { useState } from "react";
import { Meter } from "@/components/charts";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, EmptyState } from "@/components/ui/card";
import { ConfirmButton, ErrorNotice, Loading, Notice } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import { pick, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Plan, PlanItem, Profile } from "@/lib/types";
import { ResourceLinks } from "./resources";

const ITEM_STATUSES = ["todo", "in_progress", "done"] as const;

export function PlanTab() {
  const { t, locale } = useI18n();
  const plan = useApi<Plan | null>("/career/plans/active");
  const profile = useApi<Profile | null>("/career/profile");
  const [askReplace, setAskReplace] = useState(false);
  const create = useAction((replace: boolean) => api<Plan>("/career/plans", { method: "POST", body: { replace_active: replace } }));
  const setStatus = useAction((status: Plan["status"]) => api<Plan>(`/career/plans/${plan.data!.id}`, { method: "PATCH", body: { status } }));

  const createPlan = async (replace: boolean) => {
    const result = await create.run(replace);
    if (result) {
      plan.setData(result);
      setAskReplace(false);
    }
  };

  if (plan.loading || profile.loading) return <Loading />;
  if (plan.error) return <ErrorNotice error={plan.error} onRetry={plan.reload} />;

  const needsRole = !profile.data?.target_role_key;
  const conflict = create.error?.code === "active_plan_exists";
  const current = plan.data;
  const targetDiffers = current && profile.data?.target_role_key && current.role.key !== profile.data.target_role_key;

  return (
    <div className="space-y-5">
      {create.error && !conflict && <ErrorNotice error={create.error} />}
      {(conflict || askReplace) && (
        <Notice tone="warn">
          <p>{t("career.plan_replace_confirm")}</p>
          <div className="mt-2 flex gap-2">
            <Button size="sm" pending={create.pending} onClick={() => createPlan(true)}>
              {t("career.plan_replace")}
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setAskReplace(false);
                create.setError(undefined);
              }}
            >
              {t("common.cancel")}
            </Button>
          </div>
        </Notice>
      )}

      {!current ? (
        needsRole ? (
          <EmptyState
            title={t("career.plan_empty")}
            body={t("career.gap_need_role")}
            action={
              <Link href="/career?tab=profile" className="text-sm font-medium text-primary hover:underline">
                {t("career.tab_profile")}
              </Link>
            }
          />
        ) : (
          <EmptyState
            title={t("career.plan_empty")}
            action={
              <Button pending={create.pending} onClick={() => createPlan(false)}>
                {t("career.plan_create")}
              </Button>
            }
          />
        )
      ) : (
        <Card>
          <CardHeader
            title={pick(current.role, "title", locale)}
            lead={t("common.updated", { date: fmtDate(current.updated_at, locale) })}
            action={
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={current.status === "active" ? "primary" : "neutral"}>{t(`career.plan_status_${current.status}` as MessageKey)}</Badge>
                {current.status === "active" && (
                  <Button size="sm" variant="secondary" pending={setStatus.pending} onClick={async () => plan.setData((await setStatus.run("paused")) ?? current)}>
                    {t("career.plan_pause")}
                  </Button>
                )}
                {current.status === "paused" && (
                  <Button size="sm" variant="secondary" pending={setStatus.pending} onClick={async () => plan.setData((await setStatus.run("active")) ?? current)}>
                    {t("career.plan_resume")}
                  </Button>
                )}
                {current.progress.done === current.progress.total && current.status !== "completed" && (
                  <Button size="sm" pending={setStatus.pending} onClick={async () => plan.setData((await setStatus.run("completed")) ?? current)}>
                    {t("career.plan_complete")}
                  </Button>
                )}
                {targetDiffers && (
                  <Button size="sm" variant="secondary" onClick={() => setAskReplace(true)}>
                    {t("career.plan_replace")}
                  </Button>
                )}
                <ConfirmButton
                  label={t("common.delete")}
                  confirmText={t("common.confirm_delete")}
                  onConfirm={async () => {
                    await api(`/career/plans/${current.id}`, { method: "DELETE" });
                    plan.setData(null);
                  }}
                />
              </div>
            }
          />
          <ErrorNotice error={setStatus.error} className="mb-3" />
          <div className="mb-6">
            <Meter value={current.progress.pct} label={t("dash.plan_progress", { done: current.progress.done, total: current.progress.total })} />
            <p className="mt-1.5 text-sm text-ink-muted">{t("dash.plan_progress", { done: current.progress.done, total: current.progress.total })}</p>
          </div>
          {[1, 2, 3].map((stage) => {
            const items = current.items.filter((i) => i.stage === stage);
            if (!items.length) return null;
            return (
              <section key={stage} className="relative mb-6 border-s-2 border-line ps-5 last:mb-0">
                <span aria-hidden className="absolute -start-[7px] top-1 size-3 rounded-full border-2 border-raised bg-highlight" />
                <h3 className="mb-3 text-lg text-ink">
                  {t("career.stage", { n: stage })} · <span className="text-ink-muted">{t(`career.stage_${stage}` as MessageKey)}</span>
                </h3>
                <ol className="space-y-3">
                  {items.map((item) => (
                    <PlanItemRow key={item.id} item={item} onChange={(p) => plan.setData(p)} disabled={current.status !== "active"} />
                  ))}
                </ol>
              </section>
            );
          })}
        </Card>
      )}
    </div>
  );
}

function PlanItemRow({ item, onChange, disabled }: { item: PlanItem; onChange: (p: Plan) => void; disabled: boolean }) {
  const { t, locale } = useI18n();
  const [note, setNote] = useState(item.note ?? "");
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState<ApiError>();
  const update = async (body: { status?: PlanItem["status"]; note?: string }) => {
    try {
      setError(undefined);
      onChange(await api<Plan>(`/career/plan-items/${item.id}`, { method: "PATCH", body }));
    } catch (err) {
      setError(err as ApiError);
    }
  };
  return (
    <li className={`rounded-lg border p-3 ${item.status === "done" ? "border-good/30 bg-good-wash/40" : "border-line"}`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className={`font-medium ${item.status === "done" ? "text-ink-soft line-through decoration-good/60" : "text-ink"}`}>{pick(item, "name", locale)}</p>
          <p className="mt-0.5 text-sm text-ink-soft">{pick(item, "milestone", locale)}</p>
        </div>
        <label className="sr-only" htmlFor={`st-${item.id}`}>
          {pick(item, "name", locale)}
        </label>
        <select
          id={`st-${item.id}`}
          value={item.status}
          disabled={disabled}
          onChange={(e) => update({ status: e.target.value as PlanItem["status"] })}
          className="rounded-md border border-line-strong bg-raised px-2 py-1 text-sm text-ink"
        >
          {ITEM_STATUSES.map((s) => (
            <option key={s} value={s}>
              {t(`career.item_${s}` as MessageKey)}
            </option>
          ))}
        </select>
      </div>
      <ResourceLinks resources={item.resources} />
      <div className="mt-2">
        {editing ? (
          <form
            className="flex flex-wrap gap-2"
            onSubmit={async (e) => {
              e.preventDefault();
              await update({ note });
              setEditing(false);
            }}
          >
            <label className="sr-only" htmlFor={`note-${item.id}`}>
              {t("career.note")}
            </label>
            <input
              id={`note-${item.id}`}
              value={note}
              maxLength={1000}
              onChange={(e) => setNote(e.target.value)}
              className="min-w-0 flex-1 rounded-md border border-line-strong bg-raised px-2 py-1 text-sm"
            />
            <Button size="sm" type="submit">
              {t("common.save")}
            </Button>
          </form>
        ) : (
          <button type="button" className="text-xs text-ink-muted hover:text-primary" onClick={() => setEditing(true)} disabled={disabled}>
            {item.note ? `${t("career.note")}: ${item.note}` : `+ ${t("career.note")}`}
          </button>
        )}
      </div>
      <ErrorNotice error={error} className="mt-2" />
    </li>
  );
}
