"use client";

import { Button } from "@/components/ui/button";
import { ErrorNotice } from "@/components/ui/feedback";
import { ApiError } from "@/lib/api";
import { useI18n } from "@/lib/i18n";

export default function AppError({ error, reset }: { error: Error; reset: () => void }) {
  const { t } = useI18n();
  const apiError = error instanceof ApiError ? error : new ApiError(0, "unknown", error.message);
  return (
    <div className="mx-auto max-w-lg py-16">
      <h1 className="mb-4 text-2xl text-ink">{t("common.error_title")}</h1>
      <ErrorNotice error={apiError} />
      <Button className="mt-4" onClick={reset}>
        {t("common.retry")}
      </Button>
    </div>
  );
}
