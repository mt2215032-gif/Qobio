"use client";

import { useState, type ReactNode } from "react";
import { ApiError } from "@/lib/api";
import { hasKey, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import { Button, Spinner } from "./button";

export function useErrorText() {
  const { t } = useI18n();
  return (error: ApiError | undefined): string | undefined => {
    if (!error) return undefined;
    const key = `error.${error.code}`;
    if (hasKey(key)) return t(key);
    if (error.code.endsWith("_not_found") || error.status === 404) return t("error.not_found");
    if (error.status === 401) return t("error.not_authenticated");
    if (error.status === 403) return t("error.forbidden");
    if (error.status === 422) return t("error.validation_error");
    return t("error.unknown");
  };
}

const FIELD_TYPES: Record<string, MessageKey> = {
  missing: "field.required",
  string_too_short: "field.too_short",
  string_too_long: "field.too_long",
  value_error: "field.invalid",
  url_parsing: "field.invalid_url",
  url_scheme: "field.invalid_url",
  greater_than_equal: "field.out_of_range",
  less_than_equal: "field.out_of_range",
  greater_than: "field.out_of_range",
  less_than: "field.out_of_range",
  int_parsing: "field.not_number",
  float_parsing: "field.not_number",
  date_from_datetime_parsing: "field.invalid_date",
  date_parsing: "field.invalid_date",
};

/** Translated field-level messages from a 422 validation error, keyed by field name. */
export function useFieldErrors(error: ApiError | undefined): Record<string, string> {
  const { t } = useI18n();
  const out: Record<string, string> = {};
  if (error?.code !== "validation_error") return out;
  const fields = (error.details?.fields ?? []) as { loc?: string[]; type?: string; msg?: string }[];
  for (const f of fields) {
    const name = f.loc?.[f.loc.length - 1];
    if (!name) continue;
    const key = (f.msg?.toLowerCase().includes("email") ? "field.invalid_email" : FIELD_TYPES[f.type ?? ""]) ?? "field.invalid";
    out[name] = t(key);
  }
  return out;
}

type Tone = "info" | "good" | "warn" | "bad";
const tones: Record<Tone, string> = {
  info: "border-line-strong bg-sunken text-ink-soft",
  good: "border-good/30 bg-good-wash text-good",
  warn: "border-warn/30 bg-warn-wash text-warn",
  bad: "border-bad/30 bg-bad-wash text-bad",
};
const icons: Record<Tone, string> = { info: "i", good: "✓", warn: "!", bad: "×" };

export function Notice({ tone = "info", children, className = "" }: { tone?: Tone; children: ReactNode; className?: string }) {
  return (
    <div role={tone === "bad" ? "alert" : "status"} className={`flex items-start gap-2.5 rounded-lg border px-3.5 py-2.5 text-sm ${tones[tone]} ${className}`}>
      <span aria-hidden className="mt-0.5 grid size-4 shrink-0 place-items-center rounded-full bg-current text-[10px] font-bold leading-none">
        <span className="text-raised">{icons[tone]}</span>
      </span>
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}

export function ErrorNotice({ error, onRetry, className }: { error: ApiError | undefined; onRetry?: () => void; className?: string }) {
  const { t } = useI18n();
  const text = useErrorText()(error);
  if (!error) return null;
  return (
    <Notice tone="bad" className={className}>
      <p>{text}</p>
      {error.requestId && <p className="mt-1 text-xs opacity-80">{t("common.request_id", { id: error.requestId.slice(0, 12) })}</p>}
      {onRetry && (
        <Button variant="secondary" size="sm" className="mt-2" onClick={onRetry}>
          {t("common.retry")}
        </Button>
      )}
    </Notice>
  );
}

export function Loading({ label }: { label?: string }) {
  const { t } = useI18n();
  return (
    <div role="status" className="flex items-center gap-2 py-8 text-sm text-ink-muted">
      <Spinner /> {label ?? t("common.loading")}
    </div>
  );
}

/** Two-step inline confirmation for destructive actions (no browser dialogs).
 * A failed action keeps the user where they were and shows why. */
export function ConfirmButton({
  label,
  confirmText,
  onConfirm,
  size = "sm",
  variant = "ghost",
}: {
  label: string;
  confirmText: string;
  onConfirm: () => Promise<unknown> | void;
  size?: "sm" | "md";
  variant?: "ghost" | "secondary" | "danger";
}) {
  const { t } = useI18n();
  const errorText = useErrorText();
  const [asking, setAsking] = useState(false);
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState<ApiError>();
  const error = failed && (
    <span role="alert" className="text-xs text-bad">
      {errorText(failed)}
    </span>
  );
  if (!asking)
    return (
      <span className="inline-flex flex-wrap items-center gap-2">
        <Button
          variant={variant}
          size={size}
          onClick={() => {
            setFailed(undefined);
            setAsking(true);
          }}
        >
          {label}
        </Button>
        {error}
      </span>
    );
  return (
    <span className="inline-flex flex-wrap items-center gap-2 rounded-lg bg-bad-wash px-2 py-1 text-sm text-bad" role="group" aria-label={confirmText}>
      <span>{confirmText}</span>
      <Button
        variant="danger"
        size="sm"
        pending={pending}
        onClick={async () => {
          setPending(true);
          try {
            await onConfirm();
          } catch (err) {
            setFailed(err instanceof ApiError ? err : new ApiError(0, "unknown", String(err)));
          } finally {
            setPending(false);
            setAsking(false);
          }
        }}
      >
        {t("common.delete")}
      </Button>
      <Button variant="ghost" size="sm" onClick={() => setAsking(false)}>
        {t("common.cancel")}
      </Button>
    </span>
  );
}
