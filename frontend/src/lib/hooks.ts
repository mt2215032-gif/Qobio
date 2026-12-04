"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "./api";

export type Resource<T> = {
  data: T | undefined;
  error: ApiError | undefined;
  /** True only while there is nothing to show yet (first load or a new path). */
  loading: boolean;
  /** True during any request, including background reloads of data already shown. */
  refreshing: boolean;
  reload: () => Promise<void>;
  setData: (value: T | undefined) => void;
};

/** Loads `path` on mount and when it changes. `null` skips loading. */
export function useApi<T>(path: string | null): Resource<T> {
  const [data, setData] = useState<T | undefined>(undefined);
  const [error, setError] = useState<ApiError | undefined>(undefined);
  const [loading, setLoading] = useState(path !== null);
  const latest = useRef(path);
  const loadedPath = useRef<string | null>(null);

  const load = useCallback(async () => {
    if (path === null) return;
    setLoading(true);
    // Never show data that belongs to a different path while the new one loads.
    if (loadedPath.current !== path) setData(undefined);
    try {
      const result = await api<T>(path);
      if (latest.current === path) {
        loadedPath.current = path;
        setData(result);
        setError(undefined);
      }
    } catch (err) {
      if (latest.current === path) setError(err instanceof ApiError ? err : new ApiError(0, "unknown", String(err)));
    } finally {
      if (latest.current === path) setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    latest.current = path;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- data fetching on mount/param change
    void load();
  }, [load, path]);

  return { data, error, loading: loading && data === undefined, refreshing: loading, reload: load, setData };
}

/** Wraps an async action with pending + error state for buttons and forms.
 * `run` resolves to `undefined` on failure (API successes are never undefined). */
export function useAction<A extends unknown[], R>(fn: (...args: A) => Promise<R>) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<ApiError | undefined>(undefined);
  const run = useCallback(
    async (...args: A): Promise<R | undefined> => {
      setPending(true);
      setError(undefined);
      try {
        return await fn(...args);
      } catch (err) {
        setError(err instanceof ApiError ? err : new ApiError(0, "unknown", String(err)));
        return undefined;
      } finally {
        setPending(false);
      }
    },
    [fn],
  );
  return { run, pending, error, setError };
}
