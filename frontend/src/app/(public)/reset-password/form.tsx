"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorNotice, Notice, useFieldErrors } from "@/components/ui/feedback";
import { TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { useAction } from "@/lib/hooks";
import { useI18n } from "@/lib/i18n";
import { AuthFrame } from "../auth-frame";

export function ResetForm() {
  const { t } = useI18n();
  const token = useSearchParams().get("token");
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const confirm = useAction((new_password: string) => api("/auth/password-reset/confirm", { method: "POST", body: { token, new_password } }));
  const fields = useFieldErrors(confirm.error);

  return (
    <AuthFrame title={t("auth.reset_title")}>
      {!token ? (
        <Notice tone="warn">
          {t("auth.reset_missing_token")}{" "}
          <Link href="/forgot-password" className="font-medium underline">
            {t("auth.forgot_title")}
          </Link>
        </Notice>
      ) : done ? (
        <Notice tone="good">
          {t("auth.reset_done")}{" "}
          <Link href="/login" className="font-medium underline">
            {t("nav.login")}
          </Link>
        </Notice>
      ) : (
        <form
          className="flex flex-col gap-4"
          onSubmit={async (e) => {
            e.preventDefault();
            if ((await confirm.run(password)) !== undefined) setDone(true);
          }}
        >
          {confirm.error?.code !== "validation_error" && <ErrorNotice error={confirm.error} />}
          <TextField
            label={t("settings.new_password")}
            type="password"
            autoComplete="new-password"
            required
            minLength={8}
            hint={t("auth.password_hint")}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            error={fields.new_password}
          />
          <Button type="submit" pending={confirm.pending} className="h-11">
            {t("auth.reset_submit")}
          </Button>
        </form>
      )}
    </AuthFrame>
  );
}
