"use client";

import { usePathname, useRouter } from "next/navigation";
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, ApiError } from "./api";
import { setLocaleCookie, useI18n } from "./i18n";
import type { User } from "./types";

type Auth = { user: User; setUser: (u: User) => void; logout: () => Promise<void> };
const AuthContext = createContext<Auth | null>(null);

/** Loads the signed-in user; sends anonymous visitors to /login?next=… */
export function AuthGate({ children, fallback }: { children: ReactNode; fallback: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const router = useRouter();
  const pathname = usePathname();
  const { locale } = useI18n();

  useEffect(() => {
    let cancelled = false;
    api<User>("/users/me")
      .then((u) => {
        if (cancelled) return;
        // Keep the interface language in step with the account preference.
        if (u.preferred_locale !== locale) {
          setLocaleCookie(u.preferred_locale);
          window.location.reload();
          return;
        }
        setUser(u);
      })
      .catch((err: ApiError) => {
        if (cancelled) return;
        if (err.status === 401) router.replace(`/login?next=${encodeURIComponent(pathname)}`);
        else setError(err);
      });
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- load once per mount
  }, []);

  const logout = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST" });
    } finally {
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination -- full reload so no state from the previous session survives
      window.location.href = "/login";
    }
  }, []);

  if (error) throw error;
  if (!user) return <>{fallback}</>;
  return <AuthContext.Provider value={{ user, setUser, logout }}>{children}</AuthContext.Provider>;
}

export function useAuth(): Auth {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthGate");
  return ctx;
}
