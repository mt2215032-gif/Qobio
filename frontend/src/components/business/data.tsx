"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { Spinner } from "@/components/ui/button";
import { Badge, Card, CardHeader, EmptyState } from "@/components/ui/card";
import { ConfirmButton, ErrorNotice, Notice } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { fmtBytes, fmtDate, fmtNumber } from "@/lib/format";
import { useI18n } from "@/lib/i18n";
import type { Dataset, Workspace } from "@/lib/types";

export function DataTab({ ws, datasets, onChanged }: { ws: Workspace; datasets: Dataset[]; onChanged: () => Promise<void> }) {
  const { t, locale } = useI18n();
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<ApiError>();
  const [done, setDone] = useState<{ text: string; id: string }>();
  const [over, setOver] = useState(false);
  const canEdit = ws.role !== "viewer";

  const upload = async (file: File | undefined) => {
    if (!file || uploading) return;
    setUploading(true);
    setError(undefined);
    setDone(undefined);
    const form = new FormData();
    form.append("file", file);
    try {
      const ds = await api<Dataset>(`/business/workspaces/${ws.id}/datasets`, { method: "POST", form });
      if (ds.status === "needs_mapping") {
        router.push(`/business/${ws.id}/datasets/${ds.id}`);
        return;
      }
      // Keep the Data tab in the URL so the confirmation stays visible once files exist.
      router.replace(`/business/${ws.id}?tab=data`, { scroll: false });
      setDone({ text: t("biz.uploaded", { rows: fmtNumber(ds.row_count, locale) }), id: ds.id });
      await onChanged();
    } catch (err) {
      setError(err instanceof ApiError ? err : new ApiError(0, "unknown", String(err)));
    } finally {
      setUploading(false);
      if (input.current) input.current.value = "";
    }
  };

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
      {canEdit && (
        <Card>
          <CardHeader title={t("biz.upload_title")} lead={t("biz.upload_lead")} level={3} />
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setOver(true);
            }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setOver(false);
              void upload(e.dataTransfer.files[0]);
            }}
            className={`lattice flex flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed px-4 py-10 text-center transition-colors ${
              over ? "border-primary bg-primary-wash" : "border-line-strong"
            }`}
          >
            {uploading ? (
              <p className="flex items-center gap-2 text-ink-soft" role="status">
                <Spinner /> {t("biz.uploading")}
              </p>
            ) : (
              <>
                <label className="cursor-pointer rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-ink hover:bg-primary-hover focus-within:ring-2 focus-within:ring-primary/40">
                  {t("biz.upload_choose")}
                  <input
                    ref={input}
                    type="file"
                    accept=".csv,.xlsx,text/csv,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    className="sr-only"
                    onChange={(e) => upload(e.target.files?.[0])}
                  />
                </label>
                <span className="text-sm text-ink-muted">{t("biz.upload_drop")}</span>
              </>
            )}
          </div>
          <ErrorNotice error={error} className="mt-3" />
          {done && (
            <Notice tone="good" className="mt-3">
              {done.text}{" "}
              <Link href={`/business/${ws.id}?tab=analysis&ds=${done.id}`} className="font-medium underline">
                {t("ds.go_analyse")}
              </Link>
            </Notice>
          )}
        </Card>
      )}
      <Card>
        <CardHeader title={t("biz.datasets")} level={3} />
        {datasets.length === 0 ? (
          <EmptyState title={t("biz.datasets_empty")} />
        ) : (
          <ul className="divide-y divide-line">
            {datasets.map((d) => (
              <li key={d.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="min-w-0">
                  <Link href={`/business/${ws.id}/datasets/${d.id}`} className="font-medium text-ink hover:text-primary hover:underline" dir="auto">
                    {d.original_filename}
                  </Link>
                  <p className="text-sm text-ink-muted">
                    {t("biz.rows_cols", { rows: fmtNumber(d.row_count, locale), cols: d.column_count })} · {fmtBytes(d.size_bytes, locale)} · {fmtDate(d.created_at, locale)}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone={d.status === "ready" ? "good" : "warn"}>{d.status === "ready" ? t("biz.status_ready") : t("biz.status_needs_mapping")}</Badge>
                  {canEdit && (
                    <ConfirmButton
                      label={t("common.delete")}
                      confirmText={t("biz.dataset_delete_confirm")}
                      onConfirm={async () => {
                        await api(`/business/datasets/${d.id}`, { method: "DELETE" });
                        await onChanged();
                      }}
                    />
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
