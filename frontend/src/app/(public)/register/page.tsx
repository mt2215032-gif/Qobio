"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorNotice, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { useAction } from "@/lib/hooks";
import { setLocaleCookie, useI18n, type Locale } from "@/lib/i18n";
import type { User } from "@/lib/types";
import { AuthFrame } from "../auth-frame";

export default function RegisterPage() {
  const { t, locale } = useI18n();
  const [form, setForm] = useState({ full_name: "", email: "", password: "", preferred_locale: locale as Locale });
  const register = useAction((body: typeof form) => api<User>("/auth/register", { method: "POST", body }));
  const fields = useFieldErrors(register.error);
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) => setForm((f) => ({ ...f, [k]: e.target.value }));

  return (
    <AuthFrame
      title={t("auth.register_title")}
      lead={t("auth.register_lead")}
      footer={
        <>
          {t("auth.have_account")}{" "}
          <Link href="/login" className="font-medium text-primary hover:underline">
            {t("nav.login")}
          </Link>
        </>
      }
    >
      <form
        className="flex flex-col gap-4"
        onSubmit={async (e) => {
          e.preventDefault();
          const user = await register.run(form);
          if (user) {
            setLocaleCookie(user.preferred_locale);
            // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- full reload so no state from the previous session survives
            window.location.assign("/dashboard");
          }
        }}
      >
        {register.error && register.error.code !== "validation_error" && <ErrorNotice error={register.error} />}
        <TextField label={t("auth.full_name")} autoComplete="name" required minLength={2} value={form.full_name} onChange={set("full_name")} error={fields.full_name} />
        <TextField label={t("auth.email")} type="email" autoComplete="email" required value={form.email} onChange={set("email")} error={fields.email} />
        <TextField
          label={t("auth.password")}
          type="password"
          autoComplete="new-password"
          required
          minLength={8}
          hint={t("auth.password_hint")}
          value={form.password}
          onChange={set("password")}
          error={fields.password}
        />
        <SelectField
          label={t("auth.locale")}
          value={form.preferred_locale}
          onChange={set("preferred_locale")}
          options={[
            { value: "ar", label: "العربية" },
            { value: "en", label: "English" },
          ]}
        />
        <Button type="submit" pending={register.pending} className="mt-1 h-11">
          {t("auth.submit_register")}
        </Button>
      </form>
    </AuthFrame>
  );
}
