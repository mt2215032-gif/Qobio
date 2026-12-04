"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { Button, ButtonLink } from "@/components/ui/button";
import { Badge, Card, CardHeader, PageHeader } from "@/components/ui/card";
import { ConfirmButton, ErrorNotice, Loading, Notice } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { fmtBytes, fmtDate, fmtNumber } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Dataset, MappingRoles, Preview, QualityIssue } from "@/lib/types";

const SEV_TONE = { error: "bad", warning: "warn", info: "neutral" } as const;

export default function DatasetPage() {
  const { t, locale } = useI18n();
  const router = useRouter();
  const { ws, id } = useParams<{ ws: string; id: string }>();
  const ds = useApi<Dataset>(`/business/datasets/${id}`);
  const preview = useApi<Preview>(`/business/datasets/${id}/preview?limit=20`);
  const roles = useApi<MappingRoles>("/business/mapping-roles");
  const workspace = useApi<{ role: string }>(`/business/workspaces/${ws}`);

  if (ds.loading || roles.loading) return <Loading />;
  if (ds.error) return <ErrorNotice error={ds.error} onRetry={ds.reload} />;
  if (!ds.data) return null;
  const d = ds.data;
  const report = d.quality_report;
  const canEdit = workspace.data?.role !== "viewer";

  return (
    <>
      <nav className="mb-2 text-sm">
        <Link href={`/business/${ws}?tab=data`} className="text-ink-muted hover:text-primary">
          ← {t("biz.datasets")}
        </Link>
      </nav>
      <PageHeader
        title={<span dir="auto">{d.original_filename}</span>}
        lead={`${t("biz.rows_cols", { rows: fmtNumber(d.row_count, locale), cols: d.column_count })} · ${fmtBytes(d.size_bytes, locale)} · ${fmtDate(d.created_at, locale)}`}
        action={
          <div className="flex items-center gap-2">
            <Badge tone={d.status === "ready" ? "good" : "warn"}>{d.status === "ready" ? t("biz.status_ready") : t("biz.status_needs_mapping")}</Badge>
            {canEdit && (
              <ConfirmButton
                label={t("common.delete")}
                confirmText={t("biz.dataset_delete_confirm")}
                onConfirm={async () => {
                  await api(`/business/datasets/${id}`, { method: "DELETE" });
                  router.push(`/business/${ws}?tab=data`);
                }}
              />
            )}
          </div>
        }
      />

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        {roles.data && report && (
          <MappingForm dataset={d} roles={roles.data} readOnly={!canEdit} onSaved={(next) => ds.setData({ ...next, quality_report: next.quality_report ?? report })} wsId={ws} />
        )}
        <Card>
          <CardHeader title={t("ds.quality")} level={3} />
          {!report?.issues.length ? (
            <Notice tone="good">{t("ds.quality_ok")}</Notice>
          ) : (
            <ul className="space-y-2">
              {report.issues.map((issue, i) => (
                <IssueRow key={`${issue.code}-${issue.column ?? ""}-${i}`} issue={issue} />
              ))}
            </ul>
          )}
          {report && (
            <>
              <h4 className="mb-2 mt-5 text-sm font-medium text-ink">{t("ds.columns")}</h4>
              <div className="overflow-x-auto rounded-lg border border-line">
                <table className="w-full text-sm">
                  <thead className="bg-sunken text-ink-muted">
                    <tr>
                      <th className="px-3 py-1.5 text-start font-medium">{t("col.name")}</th>
                      <th className="px-3 py-1.5 text-start font-medium">{t("ds.col_type")}</th>
                      <th className="px-3 py-1.5 text-end font-medium">{t("ds.col_missing")}</th>
                      <th className="px-3 py-1.5 text-end font-medium">{t("ds.col_distinct")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {report.columns.map((c) => (
                      <tr key={c.position} className="border-t border-line">
                        <td className="px-3 py-1.5 text-ink" dir="auto">
                          {c.name}
                        </td>
                        <td className="px-3 py-1.5 text-ink-soft">{t(`ds.type_${c.inferred_type}` as MessageKey)}</td>
                        <td className="num px-3 py-1.5 text-end text-ink-soft">{fmtNumber(c.null_count, locale)}</td>
                        <td className="num px-3 py-1.5 text-end text-ink-soft">{fmtNumber(c.distinct_count, locale)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </Card>
      </div>

      <Card className="mt-5">
        <CardHeader title={t("ds.preview")} level={3} lead={preview.data ? t("ds.rows_shown", { n: preview.data.rows.length, total: fmtNumber(preview.data.total_rows, locale) }) : undefined} />
        {preview.error ? (
          <ErrorNotice error={preview.error} onRetry={preview.reload} />
        ) : !preview.data ? (
          <Loading />
        ) : (
          <div className="max-h-[420px] overflow-auto rounded-lg border border-line">
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-sunken text-ink-muted">
                <tr>
                  {preview.data.columns.map((c) => (
                    <th key={c} className="whitespace-nowrap px-3 py-1.5 text-start font-medium" dir="auto">
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {preview.data.rows.map((row, i) => (
                  <tr key={i} className="border-t border-line">
                    {row.map((cell, j) => (
                      <td key={j} className="whitespace-nowrap px-3 py-1 text-ink-soft" dir="auto">
                        {cell ?? <span className="text-ink-muted">—</span>}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}

function IssueRow({ issue }: { issue: QualityIssue }) {
  const { t } = useI18n();
  const key = `ds.issue_${issue.code}`;
  const text = hasKey(key) ? t(key as MessageKey, { column: issue.column ?? "", count: issue.count ?? "" }) : issue.code;
  return (
    <li className="flex items-start gap-2 text-sm">
      <Badge tone={SEV_TONE[issue.severity]}>{t(`ds.sev_${issue.severity}` as MessageKey)}</Badge>
      <div className="min-w-0">
        <p className="text-ink">{text}</p>
        {issue.examples && issue.examples.length > 0 && (
          <p className="text-xs text-ink-muted" dir="auto">
            {t("ds.examples", { list: issue.examples.slice(0, 5).join("، ") })}
          </p>
        )}
      </div>
    </li>
  );
}

type Problem = { role: string; code: string; column_type?: string; other_role?: string };

function MappingForm({ dataset, roles, readOnly, onSaved, wsId }: { dataset: Dataset; roles: MappingRoles; readOnly: boolean; onSaved: (d: Dataset) => void; wsId: string }) {
  const { t, locale } = useI18n();
  const report = dataset.quality_report!;
  const suggestion = report.mapping_suggestion;
  const initial = dataset.mapping_confirmed_at ? dataset.column_mapping : (suggestion?.mapping ?? dataset.column_mapping);
  const [mapping, setMapping] = useState<Record<string, string>>(initial);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError>();
  const [saved, setSaved] = useState(false);
  const ambiguous = new Set(dataset.mapping_confirmed_at ? [] : (suggestion?.ambiguous_roles ?? []));
  const problems = ((error?.details as { problems?: Problem[] } | undefined)?.problems ?? []) as Problem[];
  const roleLabel = (r: string) => (hasKey(`ds.mp_${r}`) ? t(`ds.mp_${r}` as MessageKey) : r);
  const problemText = (p: Problem) =>
    hasKey(`ds.p_${p.code}`)
      ? t(`ds.p_${p.code}` as MessageKey, { type: p.column_type ? t(`ds.type_${p.column_type}` as MessageKey) : "", other: p.other_role ? roleLabel(p.other_role) : "" })
      : p.code;
  const general = problems.filter((p) => p.code === "required" && !roles.roles.some((r) => r.key === p.role));

  return (
    <Card>
      <CardHeader
        title={t("ds.mapping")}
        lead={dataset.mapping_confirmed_at ? t("ds.mapping_confirmed", { date: fmtDate(dataset.mapping_confirmed_at, locale, true) }) : t("ds.mapping_lead")}
        level={3}
      />
      {ambiguous.size > 0 && (
        <Notice tone="warn" className="mb-3">
          {t("ds.mapping_ambiguous")}
        </Notice>
      )}
      <form
        className="space-y-3"
        onSubmit={async (e) => {
          e.preventDefault();
          setPending(true);
          setError(undefined);
          setSaved(false);
          try {
            const next = await api<Dataset>(`/business/datasets/${dataset.id}/mapping`, { method: "PUT", body: { mapping } });
            onSaved(next);
            setSaved(true);
          } catch (err) {
            setError(err as ApiError);
          } finally {
            setPending(false);
          }
        }}
      >
        {roles.roles.map((role) => {
          const options = report.columns.filter((c) => role.types.includes(c.inferred_type));
          const own = problems.filter((p) => p.role === role.key);
          const id = `map-${role.key}`;
          return (
            <div key={role.key} className="grid items-center gap-1 sm:grid-cols-[150px_minmax(0,1fr)]">
              <label htmlFor={id} className="text-sm text-ink">
                {roleLabel(role.key)}
                {ambiguous.has(role.key) && <Badge tone="warn" className="ms-2">{t("ds.check")}</Badge>}
              </label>
              <div>
                <select
                  id={id}
                  disabled={readOnly}
                  value={mapping[role.key] ?? ""}
                  onChange={(e) => {
                    const next = { ...mapping };
                    if (e.target.value) next[role.key] = e.target.value;
                    else delete next[role.key];
                    setMapping(next);
                  }}
                  aria-invalid={own.length > 0}
                  className={`w-full rounded-md border bg-raised px-2 py-1.5 text-sm text-ink ${own.length ? "border-bad" : "border-line-strong"}`}
                >
                  <option value="">{t("ds.not_used")}</option>
                  {options.map((c) => (
                    <option key={c.position} value={c.name}>
                      {c.name}
                    </option>
                  ))}
                </select>
                {own.map((p, i) => (
                  <p key={i} className="mt-1 text-xs text-bad">
                    {problemText(p)}
                  </p>
                ))}
              </div>
            </div>
          );
        })}
        {general.map((p) => (
          <Notice key={p.role} tone="bad">
            {problemText({ ...p, code: p.role })}
          </Notice>
        ))}
        {error && error.code !== "mapping_invalid" && <ErrorNotice error={error} />}
        {error?.code === "mapping_invalid" && general.length === 0 && problems.length === 0 && <ErrorNotice error={error} />}
        {saved && (
          <Notice tone="good">
            {t("ds.saved_ready")}{" "}
            <Link href={`/business/${wsId}?tab=analysis&ds=${dataset.id}`} className="font-medium underline">
              {t("ds.go_analyse")}
            </Link>
          </Notice>
        )}
        {!readOnly && (
          <div className="flex gap-2 pt-1">
            <Button type="submit" pending={pending}>
              {t("ds.mapping_save")}
            </Button>
            {dataset.status === "ready" && !saved && (
              <ButtonLink href={`/business/${wsId}?tab=analysis&ds=${dataset.id}`} variant="ghost">
                {t("ds.go_analyse")}
              </ButtonLink>
            )}
          </div>
        )}
      </form>
    </Card>
  );
}
