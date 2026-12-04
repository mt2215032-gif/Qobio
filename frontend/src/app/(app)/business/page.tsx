"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, EmptyState, PageHeader } from "@/components/ui/card";
import { ErrorNotice, Loading, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import { useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Industry, Workspace } from "@/lib/types";

const INDUSTRIES: Industry[] = ["retail", "food", "wholesale", "services", "ecommerce", "manufacturing", "other"];
const CURRENCIES = ["EGP", "SAR", "AED", "USD", "EUR"];

export default function BusinessPage() {
  const { t, locale } = useI18n();
  const router = useRouter();
  const list = useApi<Workspace[]>("/business/workspaces");
  const [form, setForm] = useState({ name: "", industry: "retail" as Industry, currency: "EGP" });
  const [open, setOpen] = useState(false);
  const create = useAction((body: typeof form) => api<Workspace>("/business/workspaces", { method: "POST", body }));
  const fields = useFieldErrors(create.error);
  const showForm = open || (list.data !== undefined && list.data.length === 0);

  return (
    <>
      <PageHeader
        title={t("biz.title")}
        lead={t("biz.lead")}
        action={
          !showForm && (
            <Button onClick={() => setOpen(true)}>
              {t("biz.new_ws")}
            </Button>
          )
        }
      />
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <div>
          {list.loading ? (
            <Loading />
          ) : list.error ? (
            <ErrorNotice error={list.error} onRetry={list.reload} />
          ) : !list.data?.length ? (
            <EmptyState title={t("biz.ws_empty")} body={t("biz.upload_lead")} />
          ) : (
            <ul className="grid gap-4 sm:grid-cols-2">
              {list.data.map((w) => (
                <li key={w.id}>
                  <Link
                    href={`/business/${w.id}`}
                    className="group block h-full rounded-[var(--radius-card)] border border-line bg-raised p-5 shadow-[var(--shadow-card)] transition-colors hover:border-primary"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <h2 className="text-lg text-ink group-hover:text-primary">{w.name}</h2>
                      <Badge>{t(`biz.ws_role_${w.role}` as MessageKey)}</Badge>
                    </div>
                    <p className="mt-1 text-sm text-ink-muted">
                      {t(`biz.ind_${w.industry}` as MessageKey)} · {w.currency}
                    </p>
                    <p className="mt-4 text-sm text-ink-soft">
                      <span className="num">{w.dataset_count}</span> {t("biz.datasets")} · {fmtDate(w.created_at, locale)}
                    </p>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
        {showForm && (
          <Card>
            <CardHeader title={t("biz.new_ws")} level={3} />
            <form
              className="flex flex-col gap-3.5"
              onSubmit={async (e) => {
                e.preventDefault();
                const ws = await create.run(form);
                if (ws) router.push(`/business/${ws.id}`);
              }}
            >
              {create.error?.code !== "validation_error" && <ErrorNotice error={create.error} />}
              <TextField
                label={t("biz.ws_name")}
                required
                minLength={2}
                maxLength={160}
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                error={fields.name}
              />
              <SelectField
                label={t("biz.ws_industry")}
                value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value as Industry })}
                options={INDUSTRIES.map((i) => ({ value: i, label: t(`biz.ind_${i}` as MessageKey) }))}
              />
              <SelectField
                label={t("biz.ws_currency")}
                value={form.currency}
                onChange={(e) => setForm({ ...form, currency: e.target.value })}
                options={CURRENCIES.map((c) => ({ value: c, label: c }))}
                error={fields.currency}
              />
              <div className="flex gap-2">
                <Button type="submit" pending={create.pending}>
                  {t("biz.ws_create")}
                </Button>
                {list.data && list.data.length > 0 && (
                  <Button variant="ghost" onClick={() => setOpen(false)}>
                    {t("common.cancel")}
                  </Button>
                )}
              </div>
            </form>
          </Card>
        )}
      </div>
    </>
  );
}
