"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorNotice, Notice } from "@/components/ui/feedback";
import { TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";
import { useI18n } from "@/lib/i18n";
import { AuthFrame } from "../auth-frame";

export default function ForgotPasswordPage() {
  const { t } = useI18n();
  const config = useApi<{ password_reset_enabled: boolean }>("/auth/config");
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  const request = useAction((value: string) => api("/auth/password-reset/request", { method: "POST", body: { email: value } }));
  const disabled = config.data?.password_reset_enabled === false;

  return (
    <AuthFrame
      title={t("auth.forgot_title")}
      lead={t("auth.forgot_lead")}
      footer={
        <Link href="/login" className="font-medium text-primary hover:underline">
          {t("nav.login")}
        </Link>
      }
    >
      {disabled ? (
        <Notice tone="warn">{t("auth.forgot_disabled")}</Notice>
      ) : done ? (
        <Notice tone="good">{t("auth.forgot_done")}</Notice>
      ) : (
        <form
          className="flex flex-col gap-4"
          onSubmit={async (e) => {
            e.preventDefault();
            // The same message is shown whether or not the account exists.
            if ((await request.run(email)) !== undefined) setDone(true);
          }}
        >
          <ErrorNotice error={request.error} />
          <TextField label={t("auth.email")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          <Button type="submit" pending={request.pending} className="h-11">
            {t("auth.forgot_submit")}
          </Button>
        </form>
      )}
    </AuthFrame>
  );
}
