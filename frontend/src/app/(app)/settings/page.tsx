"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, PageHeader } from "@/components/ui/card";
import { ErrorNotice, Notice, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useAction, useApi } from "@/lib/hooks";
import { type Locale, useI18n } from "@/lib/i18n";
import { applyTheme, currentTheme, type Theme } from "@/lib/theme";
import type { Capabilities, User } from "@/lib/types";

export default function SettingsPage() {
  const { t } = useI18n();
  return (
    <>
      <PageHeader title={t("settings.title")} />
      <div className="grid gap-5 lg:grid-cols-2">
        <AccountCard />
        <PasswordCard />
        <DataCard />
        <AiCard />
      </div>
    </>
  );
}

function AccountCard() {
  const { t, locale, setLocale } = useI18n();
  const { user, setUser } = useAuth();
  const [name, setName] = useState(user.full_name);
  const [lang, setLang] = useState<Locale>(user.preferred_locale);
  const [theme, setTheme] = useState<Theme>("light");
  const [saved, setSaved] = useState(false);
  // eslint-disable-next-line react-hooks/set-state-in-effect -- read the server-rendered attribute after mount
  useEffect(() => setTheme(currentTheme()), []);
  const save = useAction((body: { full_name: string; preferred_locale: Locale }) => api<User>("/users/me", { method: "PATCH", body }));
  const fields = useFieldErrors(save.error);
  return (
    <Card>
      <CardHeader title={t("settings.account")} lead={user.email} level={3} />
      <form
        className="flex flex-col gap-3.5"
        onSubmit={async (e) => {
          e.preventDefault();
          setSaved(false);
          const next = await save.run({ full_name: name, preferred_locale: lang });
          if (next) {
            setUser(next);
            setSaved(true);
            if (lang !== locale) setLocale(lang);
          }
        }}
      >
        {save.error?.code !== "validation_error" && <ErrorNotice error={save.error} />}
        <TextField label={t("settings.name")} required minLength={2} maxLength={120} value={name} onChange={(e) => setName(e.target.value)} error={fields.full_name} autoComplete="name" />
        <SelectField
          label={t("settings.language")}
          value={lang}
          onChange={(e) => setLang(e.target.value as Locale)}
          options={[
            { value: "ar", label: "العربية" },
            { value: "en", label: "English" },
          ]}
        />
        <SelectField
          label={t("settings.theme")}
          value={theme}
          onChange={(e) => {
            const next = e.target.value as Theme;
            applyTheme(next);
            setTheme(next);
          }}
          options={[
            { value: "light", label: t("settings.theme_light") },
            { value: "dark", label: t("settings.theme_dark") },
          ]}
        />
        {saved && <Notice tone="good">{t("common.saved")}</Notice>}
        <Button type="submit" pending={save.pending} className="self-start">
          {t("common.save")}
        </Button>
      </form>
    </Card>
  );
}

function PasswordCard() {
  const { t } = useI18n();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [done, setDone] = useState(false);
  const change = useAction((body: { current_password: string; new_password: string }) => api("/users/me/password", { method: "POST", body }));
  const fields = useFieldErrors(change.error);
  return (
    <Card>
      <CardHeader title={t("settings.password")} level={3} />
      <form
        className="flex flex-col gap-3.5"
        onSubmit={async (e) => {
          e.preventDefault();
          setDone(false);
          if ((await change.run({ current_password: current, new_password: next })) !== undefined) {
            setCurrent("");
            setNext("");
            setDone(true);
          }
        }}
      >
        {change.error?.code !== "validation_error" && <ErrorNotice error={change.error} />}
        <TextField label={t("settings.current_password")} type="password" required autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} error={fields.current_password} />
        <TextField
          label={t("settings.new_password")}
          type="password"
          required
          minLength={8}
          maxLength={128}
          autoComplete="new-password"
          hint={t("auth.password_hint")}
          value={next}
          onChange={(e) => setNext(e.target.value)}
          error={fields.new_password}
        />
        {done && <Notice tone="good">{t("settings.password_changed")}</Notice>}
        <Button type="submit" pending={change.pending} className="self-start">
          {t("common.save")}
        </Button>
      </form>
    </Card>
  );
}

function DataCard() {
  const { t } = useI18n();
  const [password, setPassword] = useState("");
  const exporter = useAction(async () => {
    const data = await api<unknown>("/users/me/export");
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = `qubico-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
    return true;
  });
  const remove = useAction((pw: string) => api("/users/me", { method: "DELETE", body: { password: pw } }));
  return (
    <Card>
      <CardHeader title={t("settings.data")} level={3} />
      <p className="mb-3 text-sm text-ink-soft">{t("settings.export_lead")}</p>
      <Button variant="secondary" pending={exporter.pending} onClick={() => exporter.run()}>
        {t("settings.export")}
      </Button>
      <ErrorNotice error={exporter.error} className="mt-3" />

      <div className="mt-6 rounded-lg border border-bad/40 bg-bad-wash/40 p-4">
        <h4 className="font-medium text-bad">{t("settings.delete")}</h4>
        <p className="mt-1 text-sm text-ink-soft">{t("settings.delete_lead")}</p>
        <form
          className="mt-3 flex flex-col gap-3"
          onSubmit={async (e) => {
            e.preventDefault();
            // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- full reload so no state from the previous session survives
            if ((await remove.run(password)) !== undefined) window.location.assign("/");
          }}
        >
          <ErrorNotice error={remove.error} />
          <TextField label={t("settings.delete_confirm")} type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
          <Button type="submit" variant="danger" pending={remove.pending} className="self-start">
            {t("settings.delete_button")}
          </Button>
        </form>
      </div>
    </Card>
  );
}

function AiCard() {
  const { t } = useI18n();
  const caps = useApi<Capabilities>("/assistant/capabilities");
  const p = caps.data?.ai_provider;
  return (
    <Card>
      <CardHeader title={t("settings.ai")} level={3} />
      <ErrorNotice error={caps.error} onRetry={caps.reload} />
      {p &&
        (p.available ? (
          <p className="text-sm text-ink">{t("settings.ai_on", { provider: p.provider, model: p.model ?? "—" })}</p>
        ) : (
          <p className="text-sm text-ink-soft">{t("settings.ai_none")}</p>
        ))}
      {p?.provider === "mock" && (
        <Notice tone="warn" className="mt-3">
          {t("assistant.ai_mock")}
        </Notice>
      )}
      {caps.data && !caps.data.web_search.available && <p className="mt-3 text-xs text-ink-muted">{t("settings.search_none")}</p>}
    </Card>
  );
}
