import type { ReactNode } from "react";

export function Card({ children, className = "", as: Tag = "section" }: { children: ReactNode; className?: string; as?: "section" | "div" | "article" }) {
  return <Tag className={`rounded-[var(--radius-card)] border border-line bg-raised p-5 shadow-[var(--shadow-card)] ${className}`}>{children}</Tag>;
}

export function CardHeader({ title, lead, action, level = 2 }: { title: ReactNode; lead?: ReactNode; action?: ReactNode; level?: 2 | 3 }) {
  const H = level === 2 ? "h2" : "h3";
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <H className={level === 2 ? "text-xl text-ink" : "text-lg text-ink"}>{title}</H>
        {lead && <p className="mt-1 text-sm text-ink-muted">{lead}</p>}
      </div>
      {action}
    </div>
  );
}

type Tone = "neutral" | "primary" | "good" | "warn" | "bad" | "accent";
const tones: Record<Tone, string> = {
  neutral: "bg-sunken text-ink-soft",
  primary: "bg-primary-wash text-primary",
  good: "bg-good-wash text-good",
  warn: "bg-warn-wash text-warn",
  bad: "bg-bad-wash text-bad",
  accent: "bg-accent-wash text-accent",
};

export function Badge({ tone = "neutral", children, className = "" }: { tone?: Tone; children: ReactNode; className?: string }) {
  return <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${tones[tone]} ${className}`}>{children}</span>;
}

export function PageHeader({ title, lead, action }: { title: ReactNode; lead?: ReactNode; action?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="text-3xl text-ink sm:text-4xl">{title}</h1>
        {lead && <p className="mt-2 text-ink-muted">{lead}</p>}
      </div>
      {action}
    </header>
  );
}

export function EmptyState({ title, body, action }: { title: ReactNode; body?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-[var(--radius-card)] border border-dashed border-line-strong bg-sunken/60 px-6 py-10 text-center">
      <CubeMark className="size-10 opacity-80" />
      <p className="font-medium text-ink">{title}</p>
      {body && <p className="max-w-md text-sm text-ink-muted">{body}</p>}
      {action}
    </div>
  );
}

/** The Qubico mark: an isometric cube built from three faces. */
export function CubeMark({ className = "size-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden focusable="false">
      <path d="M16 2 29 9.5 16 17 3 9.5Z" fill="var(--highlight)" />
      <path d="M3 9.5 16 17v14L3 23.5Z" fill="var(--primary)" />
      <path d="M29 9.5 16 17v14l13-7.5Z" fill="var(--accent)" />
    </svg>
  );
}
