"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { ErrorNotice, Loading, Notice, useFieldErrors } from "@/components/ui/feedback";
import { SelectField, TextArea, TextField } from "@/components/ui/field";
import { api } from "@/lib/api";
import { useAction, useApi } from "@/lib/hooks";
import { pick, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Profile, Role } from "@/lib/types";

const EDU = ["secondary", "diploma", "undergraduate", "bachelor", "postgraduate", "other"];
const ENG = ["basic", "intermediate", "advanced", "fluent"];
const WORK = ["onsite", "remote", "hybrid", "any"];

const empty: Profile = {
  education_level: null,
  field_of_study: null,
  target_role_key: null,
  experience_summary: null,
  interests: [],
  preferred_industries: [],
  learning_goals: null,
  english_level: null,
  work_preference: null,
  location: null,
  weekly_hours: null,
};

export function ProfileTab() {
  const { t, locale } = useI18n();
  const profile = useApi<Profile | null>("/career/profile");
  const roles = useApi<Role[]>("/career/roles");
  const [form, setForm] = useState<Profile>(empty);
  const [interests, setInterests] = useState("");
  const [saved, setSaved] = useState(false);
  const save = useAction((body: Profile) => api<Profile>("/career/profile", { method: "PUT", body }));
  const fields = useFieldErrors(save.error);

  useEffect(() => {
    if (profile.data) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- seed the form once the profile loads
      setForm({ ...empty, ...profile.data });
      setInterests(profile.data.interests.join(", "));
    }
  }, [profile.data]);

  if (profile.loading || roles.loading) return <Loading />;
  if (profile.error) return <ErrorNotice error={profile.error} onRetry={profile.reload} />;

  const opt = (prefix: string, values: string[]) => [{ value: "", label: "—" }, ...values.map((v) => ({ value: v, label: t(`${prefix}${v}` as MessageKey) }))];
  const set = <K extends keyof Profile>(key: K, value: Profile[K]) => {
    setSaved(false);
    setForm((f) => ({ ...f, [key]: value }));
  };
  const text = (key: keyof Profile) => (e: { target: { value: string } }) => set(key, (e.target.value || null) as never);

  return (
    <Card>
      <CardHeader title={t("career.profile_title")} />
      <form
        className="grid gap-4 md:grid-cols-2"
        onSubmit={async (e) => {
          e.preventDefault();
          const body = { ...form, interests: interests.split(/[,،]/).map((s) => s.trim()).filter(Boolean) };
          const result = await save.run(body);
          if (result) {
            profile.setData(result);
            setSaved(true);
          }
        }}
      >
        {save.error && save.error.code !== "validation_error" && <ErrorNotice error={save.error} className="md:col-span-2" />}
        <SelectField
          label={t("career.target_role")}
          value={form.target_role_key ?? ""}
          onChange={text("target_role_key")}
          options={[{ value: "", label: t("career.choose_role") }, ...(roles.data ?? []).map((r) => ({ value: r.key, label: pick(r, "title", locale) }))]}
          error={fields.target_role_key}
        />
        <SelectField label={t("career.education")} value={form.education_level ?? ""} onChange={text("education_level")} options={opt("career.edu_", EDU)} optional={t("common.optional")} />
        <TextField label={t("career.field")} value={form.field_of_study ?? ""} onChange={text("field_of_study")} maxLength={160} optional={t("common.optional")} />
        <TextField label={t("career.location")} value={form.location ?? ""} onChange={text("location")} maxLength={120} optional={t("common.optional")} />
        <SelectField label={t("career.english")} value={form.english_level ?? ""} onChange={text("english_level")} options={opt("career.eng_", ENG)} optional={t("common.optional")} />
        <SelectField label={t("career.work_pref")} value={form.work_preference ?? ""} onChange={text("work_preference")} options={opt("career.wp_", WORK)} optional={t("common.optional")} />
        <TextField
          label={t("career.hours")}
          type="number" dir="ltr"
          min={1}
          max={80}
          inputMode="numeric"
          value={form.weekly_hours ?? ""}
          onChange={(e) => set("weekly_hours", e.target.value ? Number(e.target.value) : null)}
          error={fields.weekly_hours}
          optional={t("common.optional")}
        />
        <TextField label={t("career.interests")} value={interests} onChange={(e) => setInterests(e.target.value)} optional={t("common.optional")} />
        <TextArea className="md:col-span-2" label={t("career.experience")} value={form.experience_summary ?? ""} onChange={text("experience_summary")} maxLength={3000} optional={t("common.optional")} />
        <TextArea className="md:col-span-2" label={t("career.goals")} value={form.learning_goals ?? ""} onChange={text("learning_goals")} maxLength={2000} optional={t("common.optional")} />
        <div className="flex items-center gap-3 md:col-span-2">
          <Button type="submit" pending={save.pending}>
            {t("common.save")}
          </Button>
          {saved && <Notice tone="good">{t("common.saved")}</Notice>}
        </div>
      </form>
    </Card>
  );
}
