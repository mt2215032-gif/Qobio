"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { Meter } from "@/components/charts";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import { ErrorNotice, Loading, Notice } from "@/components/ui/feedback";
import { api } from "@/lib/api";
import { fmtDate, fmtNumber } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import { hasKey, pick, useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { Gap, MySkill, Profile, Skill } from "@/lib/types";
import { ResourceLinks } from "./resources";

function LevelPicker({ name, value, onChange }: { name: string; value: number; onChange: (v: number) => void }) {
  const { t } = useI18n();
  return (
    <div role="radiogroup" aria-label={name} className="inline-flex overflow-hidden rounded-lg border border-line-strong">
      {[0, 1, 2, 3].map((lvl) => (
        <label
          key={lvl}
          className={`cursor-pointer border-s border-line-strong px-2.5 py-1 text-xs first:border-s-0 has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-[var(--focus)] ${
            value === lvl ? "bg-primary text-primary-ink" : "bg-raised text-ink-soft hover:bg-sunken"
          }`}
        >
          <input type="radio" className="sr-only" name={name} checked={value === lvl} onChange={() => onChange(lvl)} />
          {t(`career.level_${lvl}` as "career.level_0")}
        </label>
      ))}
    </div>
  );
}

export function SkillsTab() {
  const { t, locale } = useI18n();
  const skills = useApi<Skill[]>("/career/skills");
  const mine = useApi<MySkill[]>("/career/my-skills");
  const profile = useApi<Profile | null>("/career/profile");
  const [levels, setLevels] = useState<Record<string, number>>({});
  const [dirty, setDirty] = useState(false);
  const gap = useApi<Gap>(profile.data?.target_role_key ? "/career/gap" : null);
  const save = useAction((body: Record<string, number>) => api<MySkill[]>("/career/my-skills", { method: "PUT", body: { levels: body } }));

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- seed levels from the server
    if (mine.data) setLevels(Object.fromEntries(mine.data.map((s) => [s.skill_key, s.level])));
  }, [mine.data]);

  const grouped = useMemo(() => {
    const out: Record<string, Skill[]> = {};
    for (const s of skills.data ?? []) (out[s.category] ??= []).push(s);
    return out;
  }, [skills.data]);

  if (skills.loading || mine.loading || profile.loading) return <Loading />;
  if (skills.error || mine.error) return <ErrorNotice error={skills.error ?? mine.error} onRetry={() => void skills.reload().then(mine.reload)} />;

  return (
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
      <Card>
        <CardHeader title={t("career.skills_title")} lead={t("career.skills_lead")} />
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const result = await save.run(levels);
            if (result) {
              mine.setData(result);
              setDirty(false);
              await gap.reload();
            }
          }}
        >
          <div className="space-y-5">
            {Object.entries(grouped).map(([category, list]) => (
              <fieldset key={category}>
                <legend className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-muted">{hasKey(`skillcat.${category}`) ? t(`skillcat.${category}` as MessageKey) : category}</legend>
                <ul className="space-y-2">
                  {list.map((s) => (
                    <li key={s.key} className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm text-ink">{pick(s, "name", locale)}</span>
                      <LevelPicker
                        name={pick(s, "name", locale)}
                        value={levels[s.key] ?? 0}
                        onChange={(v) => {
                          setDirty(true);
                          setLevels((l) => ({ ...l, [s.key]: v }));
                        }}
                      />
                    </li>
                  ))}
                </ul>
              </fieldset>
            ))}
          </div>
          <div className="sticky bottom-0 -mx-5 mt-5 flex items-center gap-3 border-t border-line bg-raised px-5 pt-4">
            <Button type="submit" pending={save.pending} disabled={!dirty}>
              {t("career.save_skills")}
            </Button>
            <ErrorNotice error={save.error} />
          </div>
        </form>
      </Card>

      <div>
        {!profile.data?.target_role_key ? (
          <Notice>
            {t("career.gap_need_role")}{" "}
            <Link href="/career?tab=profile" className="font-medium text-primary underline">
              {t("career.tab_profile")}
            </Link>
          </Notice>
        ) : gap.loading && !gap.data ? (
          <Loading />
        ) : gap.error ? (
          <ErrorNotice error={gap.error} onRetry={gap.reload} />
        ) : gap.data ? (
          <GapView gap={gap.data} />
        ) : null}
      </div>
    </div>
  );
}

function GapView({ gap }: { gap: Gap }) {
  const { t, locale } = useI18n();
  return (
    <Card>
      <CardHeader
        title={t("career.gap_title", { role: pick(gap.role, "title", locale) })}
        lead={t("career.reviewed", { date: fmtDate(gap.role.reviewed_on, locale) })}
        action={
          <Link href="/career?tab=plan" className="text-sm text-primary hover:underline">
            {t("career.tab_plan")}
          </Link>
        }
      />
      <div className="mb-5 rounded-lg bg-sunken p-4">
        <div className="mb-2 flex items-baseline justify-between">
          <span className="text-sm font-medium text-ink-soft">{t("career.readiness")}</span>
          <span className="num font-display text-3xl text-ink">{fmtNumber(gap.readiness_pct, locale, 1)}%</span>
        </div>
        <Meter value={gap.readiness_pct} label={t("career.readiness")} />
        <div className="mt-3 flex flex-wrap gap-2 text-xs">
          <Badge tone="good">
            {t("career.met")} · <span className="num">{gap.counts.met}</span>
          </Badge>
          <Badge tone="warn">
            {t("career.partial")} · <span className="num">{gap.counts.partial}</span>
          </Badge>
          <Badge tone="bad">
            {t("career.missing")} · <span className="num">{gap.counts.missing}</span>
          </Badge>
        </div>
        <p className="mt-3 text-xs text-ink-muted">{t("career.readiness_note")}</p>
      </div>
      <ol className="space-y-3">
        {gap.skills.map((s) => (
          <li key={s.skill_key} className="rounded-lg border border-line p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-medium text-ink">{pick(s, "name", locale)}</span>
              <span className="flex items-center gap-2 text-xs text-ink-muted">
                {t("career.you")} <span className="num">{s.current_level}</span> / {t("career.target")} <span className="num">{s.target_level}</span>
                <Badge tone={s.status === "met" ? "good" : s.status === "partial" ? "warn" : "bad"}>{t(`career.${s.status}`)}</Badge>
              </span>
            </div>
            <div className="mt-2 flex gap-1" aria-hidden>
              {Array.from({ length: s.target_level }, (_, i) => (
                <span key={i} className={`h-1.5 flex-1 rounded-full ${i < s.current_level ? "bg-primary" : "bg-sunken"}`} />
              ))}
            </div>
            <p className="mt-2 text-sm text-ink-soft">
              <span className="font-medium">{t("career.why")}: </span>
              {pick(s, "rationale", locale)}
            </p>
            <ResourceLinks resources={s.resources} />
          </li>
        ))}
      </ol>
      <p className="mt-4 text-xs text-ink-muted">{gap.method_note[locale]}</p>
    </Card>
  );
}
