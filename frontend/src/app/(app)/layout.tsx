"use client";

import type { ReactNode } from "react";
import { AppShell } from "@/components/shell/app-shell";
import { CubeMark } from "@/components/ui/card";
import { AuthGate } from "@/lib/auth";

function Splash() {
  return (
    <div className="grid min-h-dvh place-items-center" role="status" aria-live="polite">
      <CubeMark className="size-12 animate-pulse" />
    </div>
  );
}

export default function AppLayout({ children }: { children: ReactNode }) {
  return (
    <AuthGate fallback={<Splash />}>
      <AppShell>{children}</AppShell>
    </AuthGate>
  );
}
