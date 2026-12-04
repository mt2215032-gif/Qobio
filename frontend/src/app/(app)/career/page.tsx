"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { OpportunitiesTab } from "@/components/career/opportunities";
import { PlanTab } from "@/components/career/plan";
import { ProfileTab } from "@/components/career/profile";
import { SkillsTab } from "@/components/career/skills";
import { PageHeader } from "@/components/ui/card";
import { Loading } from "@/components/ui/feedback";
import { UrlTabs } from "@/components/ui/tabs";
import { useI18n } from "@/lib/i18n";

const TABS = ["profile", "skills", "plan", "opportunities"] as const;
type Tab = (typeof TABS)[number];

export default function CareerPage() {
  return (
    <Suspense fallback={<Loading />}>
      <Career />
    </Suspense>
  );
}

function Career() {
  const { t } = useI18n();
  const requested = useSearchParams().get("tab");
  const tab: Tab = (TABS as readonly string[]).includes(requested ?? "") ? (requested as Tab) : "skills";
  return (
    <>
      <PageHeader title={t("career.title")} lead={t("career.lead")} />
      <UrlTabs
        label={t("career.title")}
        current={tab}
        tabs={[
          { key: "profile", label: t("career.tab_profile") },
          { key: "skills", label: t("career.tab_skills") },
          { key: "plan", label: t("career.tab_plan") },
          { key: "opportunities", label: t("career.tab_opportunities") },
        ]}
      />
      {tab === "profile" && <ProfileTab />}
      {tab === "skills" && <SkillsTab />}
      {tab === "plan" && <PlanTab />}
      {tab === "opportunities" && <OpportunitiesTab />}
    </>
  );
}
