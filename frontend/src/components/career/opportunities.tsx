"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, EmptyState } from "@/components/ui/card";
import { ConfirmButton, ErrorNotice, Loading, Notice, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextArea, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import { useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Opportunity, OpportunityKind, OpportunityStatus } from "@/lib/types";

const KINDS: OpportunityKind[] = ["job", "internship", "scholarship", "training"];
const STATUSES: OpportunityStatus[] = ["saved", "applied", "interviewing", "offer", "rejected", "archived"];
const blank = { title: "", organization: "", kind: "job" as OpportunityKind, source_url: "", deadline: "", location: "", notes: "" };

export function OpportunitiesTab() {
  const { t } = useI18n();
  const list = useApi<Opportunity[]>("/career/opportunities");
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState(blank);
  const add = useAction((body: Record<string, unknown>) => api<Opportunity>("/career/opportunities", { method: "POST", body }));
  const fields = useFieldErrors(add.error);
  const set = (k: keyof typeof blank) => (e: { target: { value: string } }) => setForm((f) => ({ ...f, [k]: e.target.value }));

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
      <Card>
        <CardHeader
          title={t("career.opps_title")}
          action={
            !adding && (
              <Button size="sm" onClick={() => setAdding(true)}>
                {t("career.opp_add")}
              </Button>
            )
          }
        />
        <Notice className="mb-4">{t("career.opps_lead")}</Notice>
        {list.loading ? (
          <Loading />
        ) : list.error ? (
          <ErrorNotice error={list.error} onRetry={list.reload} />
        ) : !list.data?.length ? (
          <EmptyState title={t("career.opps_empty")} />
        ) : (
          <ul className="divide-y divide-line">
            {list.data.map((o) => (
              <OpportunityRow key={o.id} opp={o} onChanged={list.reload} />
            ))}
          </ul>
        )}
      </Card>

      {adding && (
        <Card>
          <CardHeader title={t("career.opp_add")} level={3} />
          <form
            className="flex flex-col gap-3.5"
            onSubmit={async (e) => {
              e.preventDefault();
              const body = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v === "" ? null : v]));
              if (await add.run(body)) {
                setForm(blank);
                setAdding(false);
                await list.reload();
              }
            }}
          >
            {add.error?.code !== "validation_error" && <ErrorNotice error={add.error} />}
            <TextField label={t("career.opp_title")} required minLength={2} maxLength={200} value={form.title} onChange={set("title")} error={fields.title} />
            <TextField label={t("career.opp_org")} required minLength={2} maxLength={200} value={form.organization} onChange={set("organization")} error={fields.organization} />
            <SelectField label={t("career.opp_kind")} value={form.kind} onChange={set("kind")} options={KINDS.map((k) => ({ value: k, label: t(`career.kind_${k}` as MessageKey) }))} />
            <TextField
              label={t("career.opp_url")}
              type="url"
              required
              placeholder="https://"
              hint={t("career.opp_url_hint")}
              value={form.source_url}
              onChange={set("source_url")}
              error={fields.source_url}
              dir="ltr"
            />
            <TextField label={t("career.opp_deadline")} type="date" value={form.deadline} onChange={set("deadline")} error={fields.deadline} optional={t("common.optional")} />
            <TextField label={t("career.opp_location")} value={form.location} onChange={set("location")} optional={t("common.optional")} />
            <TextArea label={t("career.opp_notes")} value={form.notes} onChange={set("notes")} optional={t("common.optional")} maxLength={3000} />
            <div className="flex gap-2">
              <Button type="submit" pending={add.pending}>
                {t("common.save")}
              </Button>
              <Button variant="ghost" onClick={() => setAdding(false)}>
                {t("common.cancel")}
              </Button>
            </div>
          </form>
        </Card>
      )}
    </div>
  );
}

function OpportunityRow({ opp, onChanged }: { opp: Opportunity; onChanged: () => Promise<void> }) {
  const { t, locale } = useI18n();
  const update = useAction((status: OpportunityStatus) => api<Opportunity>(`/career/opportunities/${opp.id}`, { method: "PATCH", body: { status } }));
  const deadline = opp.is_expired ? (
    <Badge tone="neutral">{t("career.expired")}</Badge>
  ) : opp.deadline ? (
    <Badge tone={(opp.days_to_deadline ?? 99) <= 14 ? "warn" : "primary"}>
      {fmtDate(opp.deadline, locale)} · {t("career.days_left", { n: opp.days_to_deadline ?? 0 })}
    </Badge>
  ) : (
    <Badge>{t("career.no_deadline")}</Badge>
  );
  return (
    <li className="py-3.5">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <a href={opp.source_url} target="_blank" rel="noopener noreferrer" className="font-medium text-ink hover:text-primary hover:underline">
            {opp.title} <span aria-hidden>↗</span>
            <span className="sr-only">({t("common.external")})</span>
          </a>
          <p className="text-sm text-ink-muted">
            {opp.organization} · {t(`career.kind_${opp.kind}` as MessageKey)}
            {opp.location ? ` · ${opp.location}` : ""}
          </p>
        </div>
        {deadline}
      </div>
      {opp.notes && <p className="mt-1 text-sm text-ink-soft">{opp.notes}</p>}
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <label className="sr-only" htmlFor={`os-${opp.id}`}>
          {t("career.opp_status")}
        </label>
        <select
          id={`os-${opp.id}`}
          value={opp.status}
          onChange={async (e) => {
            if (await update.run(e.target.value as OpportunityStatus)) await onChanged();
          }}
          className="rounded-md border border-line-strong bg-raised px-2 py-1 text-sm"
        >
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {t(`career.os_${s}` as MessageKey)}
            </option>
          ))}
        </select>
        <ConfirmButton
          label={t("common.delete")}
          confirmText={t("common.confirm_delete")}
          onConfirm={async () => {
            await api(`/career/opportunities/${opp.id}`, { method: "DELETE" });
            await onChanged();
          }}
        />
      </div>
      <ErrorNotice error={update.error} className="mt-2" />
    </li>
  );
}
