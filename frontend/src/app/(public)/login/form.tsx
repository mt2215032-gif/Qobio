"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorNotice, useFieldErrors } from "@/components/ui/feedback";
import { TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { useAction } from "@/lib/hooks";
import { setLocaleCookie, useI18n } from "@/lib/i18n";
import type { User } from "@/lib/types";
import { AuthFrame } from "../auth-frame";

/** Only same-site paths are accepted as a post-login destination. */
export function safeNext(next: string | null): string {
  return next && next.startsWith("/") && !next.startsWith("//") && !next.startsWith("/\\") ? next : "/dashboard";
}

export function LoginForm() {
  const { t } = useI18n();
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const login = useAction((body: { email: string; password: string }) => api<User>("/auth/login", { method: "POST", body }));
  const fields = useFieldErrors(login.error);

  useEffect(() => {
    // Already signed in? Skip the form.
    api<User>("/users/me")
      .then(() => router.replace(next))
      .catch(() => undefined);
  }, [router, next]);

  return (
    <AuthFrame
      title={t("auth.login_title")}
      lead={t("auth.login_lead")}
      footer={
        <>
          {t("auth.no_account")}{" "}
          <Link href="/register" className="font-medium text-primary hover:underline">
            {t("nav.register")}
          </Link>
        </>
      }
    >
      <form
        className="flex flex-col gap-4"
        onSubmit={async (e) => {
          e.preventDefault();
          const user = await login.run({ email, password });
          if (user) {
            setLocaleCookie(user.preferred_locale);
            window.location.assign(next);
          }
        }}
      >
        {login.error && login.error.code !== "validation_error" && <ErrorNotice error={login.error} />}
        <TextField label={t("auth.email")} type="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} error={fields.email} />
        <TextField
          label={t("auth.password")}
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          error={fields.password}
        />
        <Link href="/forgot-password" className="-mt-1 self-start text-sm text-primary hover:underline">
          {t("auth.forgot")}
        </Link>
        <Button type="submit" pending={login.pending} className="mt-1 h-11">
          {t("auth.submit_login")}
        </Button>
      </form>
    </AuthFrame>
  );
}
