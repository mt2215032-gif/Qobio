import type { ReactNode } from "react";
import { PublicHeader } from "@/components/shell/public-header";

export function AuthFrame({ title, lead, children, footer }: { title: string; lead?: string; children: ReactNode; footer?: ReactNode }) {
  return (
    <div className="min-h-dvh">
      <PublicHeader showAuthLinks={false} />
      <main id="main" className="mx-auto flex max-w-md flex-col px-4 pb-16 pt-8">
        <div className="rounded-[var(--radius-card)] border border-line bg-raised p-7 shadow-[var(--shadow-card)]">
          <h1 className="text-3xl text-ink">{title}</h1>
          {lead && <p className="mt-1.5 text-ink-muted">{lead}</p>}
          <div className="mt-6">{children}</div>
        </div>
        {footer && <div className="mt-5 text-center text-sm text-ink-muted">{footer}</div>}
      </main>
    </div>
  );
}
