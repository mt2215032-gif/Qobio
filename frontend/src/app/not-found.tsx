import Link from "next/link";
import { buttonClass } from "@/components/ui/button";
import { CubeMark } from "@/components/ui/card";
import { serverI18n } from "@/lib/server-i18n";

export default async function NotFound() {
  const { t } = await serverI18n();
  return (
    <main id="main" className="mx-auto flex min-h-dvh max-w-md flex-col items-center justify-center gap-4 px-4 text-center">
      <CubeMark className="size-14" />
      <h1 className="text-3xl text-ink">{t("common.not_found_title")}</h1>
      <p className="text-ink-muted">{t("common.not_found_body")}</p>
      <Link href="/dashboard" className={buttonClass()}>
        {t("common.go_home")}
      </Link>
    </main>
  );
}
