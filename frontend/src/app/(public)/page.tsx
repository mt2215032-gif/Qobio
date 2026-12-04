import Link from "next/link";
import { PublicHeader } from "@/components/shell/public-header";
import { buttonClass } from "@/components/ui/button";
import { CubeMark } from "@/components/ui/card";
import { serverI18n } from "@/lib/server-i18n";

export default async function Landing() {
  const { t } = await serverI18n();
  const modules = [
    { title: t("landing.career_title"), body: t("landing.career_body"), face: "var(--primary)" },
    { title: t("landing.business_title"), body: t("landing.business_body"), face: "var(--accent)" },
    { title: t("landing.assistant_title"), body: t("landing.assistant_body"), face: "var(--highlight)" },
  ];
  const principles = [
    { title: t("landing.p1_title"), body: t("landing.p1_body") },
    { title: t("landing.p2_title"), body: t("landing.p2_body") },
    { title: t("landing.p3_title"), body: t("landing.p3_body") },
  ];
  return (
    <div className="min-h-dvh">
      <PublicHeader />
      <main id="main">
        <section className="relative overflow-hidden">
          <div aria-hidden className="lattice absolute inset-0 opacity-50 [mask-image:radial-gradient(ellipse_at_top,black_30%,transparent_75%)]" />
          <div className="relative mx-auto grid max-w-6xl items-center gap-10 px-4 pb-16 pt-12 sm:px-6 md:grid-cols-[1.2fr_1fr] md:pt-20">
            <div>
              <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-line bg-raised px-3 py-1 text-sm text-ink-soft">
                <span aria-hidden className="size-2 rounded-full bg-highlight" />
                {t("landing.eyebrow")}
              </p>
              <h1 className="text-4xl text-ink sm:text-5xl md:text-[3.4rem]">{t("landing.title")}</h1>
              <p className="mt-5 max-w-xl text-lg text-ink-soft">{t("landing.lead")}</p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link href="/register" className={buttonClass("primary", "md", "h-12 px-6 text-base")}>
                  {t("landing.cta")}
                </Link>
                <Link href="/login" className={buttonClass("secondary", "md", "h-12 px-6 text-base")}>
                  {t("landing.cta_secondary")}
                </Link>
              </div>
            </div>
            <div aria-hidden className="relative mx-auto hidden aspect-square w-full max-w-sm md:block">
              <CubeMark className="absolute inset-[12%] size-[76%] drop-shadow-[0_24px_40px_rgba(19,32,31,0.18)]" />
              <CubeMark className="absolute end-0 top-0 size-[22%] opacity-70" />
              <CubeMark className="absolute bottom-2 start-2 size-[16%] opacity-60" />
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6" aria-label={t("app.name")}>
          <ul className="grid gap-5 md:grid-cols-3">
            {modules.map((m) => (
              <li key={m.title} className="relative overflow-hidden rounded-[var(--radius-card)] border border-line bg-raised p-6 shadow-[var(--shadow-card)]">
                <span aria-hidden className="absolute inset-x-0 top-0 h-1" style={{ background: m.face }} />
                <h2 className="text-2xl text-ink">{m.title}</h2>
                <p className="mt-2 text-ink-soft">{m.body}</p>
              </li>
            ))}
          </ul>
        </section>

        <section className="border-y border-line bg-sunken/70">
          <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
            <h2 className="text-3xl text-ink">{t("landing.principles_title")}</h2>
            <ol className="mt-8 grid gap-8 md:grid-cols-3">
              {principles.map((p, i) => (
                <li key={p.title} className="flex gap-4">
                  <span aria-hidden className="num grid size-9 shrink-0 place-items-center rounded-lg bg-ink text-sm text-surface">
                    {i + 1}
                  </span>
                  <div>
                    <h3 className="text-lg text-ink">{p.title}</h3>
                    <p className="mt-1 text-ink-soft">{p.body}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>
      </main>
      <footer className="mx-auto max-w-6xl px-4 py-8 text-sm text-ink-muted sm:px-6">{t("landing.footer")}</footer>
    </div>
  );
}
