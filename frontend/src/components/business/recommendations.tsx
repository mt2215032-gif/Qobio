"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import { ErrorNotice } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { pick, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Recommendation } from "@/lib/types";

const TONE = { proposed: "primary", accepted: "good", rejected: "neutral", modified: "accent" } as const;

export function Recommendations({ items, onChange, readOnly }: { items: Recommendation[]; onChange: (r: Recommendation) => void; readOnly: boolean }) {
  const { t } = useI18n();
  return (
    <Card>
      <CardHeader title={t("biz.recs")} level={3} />
      {items.length === 0 ? (
        <p className="text-sm text-ink-muted">{t("biz.recs_none")}</p>
      ) : (
        <ol className="space-y-3">
          {items.map((r) => (
            <RecRow key={r.id} rec={r} onChange={onChange} readOnly={readOnly} />
          ))}
        </ol>
      )}
    </Card>
  );
}

function RecRow({ rec, onChange, readOnly }: { rec: Recommendation; onChange: (r: Recommendation) => void; readOnly: boolean }) {
  const { t, locale } = useI18n();
  const [note, setNote] = useState(rec.owner_note ?? "");
  const [noting, setNoting] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError>();
  const decide = async (status: Recommendation["status"], owner_note?: string) => {
    setPending(true);
    setError(undefined);
    try {
      onChange(await api<Recommendation>(`/business/recommendations/${rec.id}`, { method: "PATCH", body: { status, owner_note } }));
      setNoting(false);
    } catch (err) {
      setError(err as ApiError);
    } finally {
      setPending(false);
    }
  };
  return (
    <li className="rounded-lg border border-line p-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h4 className="font-medium text-ink">{pick(rec, "title", locale)}</h4>
        <Badge tone={TONE[rec.status]}>{t(`biz.rec_status_${rec.status}` as MessageKey)}</Badge>
      </div>
      <p className="mt-1 text-sm text-ink-soft">{pick(rec, "body", locale)}</p>
      {rec.owner_note && !noting && <p className="mt-2 border-s-2 border-accent ps-2 text-sm text-ink">{rec.owner_note}</p>}
      <details className="mt-2 text-xs text-ink-muted">
        <summary className="cursor-pointer">{t("biz.rec_evidence")}</summary>
        <pre className="num mt-1 overflow-x-auto whitespace-pre-wrap rounded bg-sunken p-2" dir="ltr">
          {JSON.stringify(rec.evidence, null, 2)}
        </pre>
      </details>
      {!readOnly && (
        <div className="mt-3 flex flex-wrap gap-2">
          {rec.status === "proposed" ? (
            <>
              <Button size="sm" pending={pending} onClick={() => decide("accepted")}>
                {t("biz.rec_accept")}
              </Button>
              <Button size="sm" variant="secondary" disabled={pending} onClick={() => decide("rejected")}>
                {t("biz.rec_reject")}
              </Button>
            </>
          ) : (
            <Button size="sm" variant="ghost" pending={pending} onClick={() => decide("proposed")}>
              {t("biz.rec_reopen")}
            </Button>
          )}
          {!noting && (
            <Button size="sm" variant="ghost" onClick={() => setNoting(true)}>
              {t("biz.rec_note")}
            </Button>
          )}
        </div>
      )}
      {noting && (
        <form
          className="mt-2 flex flex-wrap gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            void decide("modified", note);
          }}
        >
          <label className="sr-only" htmlFor={`rn-${rec.id}`}>
            {t("biz.rec_note")}
          </label>
          <input
            id={`rn-${rec.id}`}
            value={note}
            required
            maxLength={2000}
            onChange={(e) => setNote(e.target.value)}
            className="min-w-0 flex-1 rounded-md border border-line-strong bg-raised px-2 py-1 text-sm"
          />
          <Button size="sm" type="submit" pending={pending}>
            {t("biz.rec_note_save")}
          </Button>
          <Button size="sm" variant="ghost" onClick={() => setNoting(false)}>
            {t("common.cancel")}
          </Button>
        </form>
      )}
      <ErrorNotice error={error} className="mt-2" />
    </li>
  );
}
