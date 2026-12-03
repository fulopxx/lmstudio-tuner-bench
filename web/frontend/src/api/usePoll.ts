// Loads a document and, while `intervalMs` is set, again after each answer (WEB-40: every 3 s while a run view is
// open). The next request starts only after the previous answer, and none is sent while the page is hidden.
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./client";

export const POLL_MS = 3000;

export type Loaded<T> = { data: T | null; error: ApiError | null; loading: boolean; reload: () => void };

export function usePoll<T>(load: () => Promise<T>, intervalMs: number | null, key = ""): Loaded<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const loadRef = useRef(load);
  loadRef.current = load;

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const run = async () => {
      if (document.hidden && intervalMs !== null) {
        timer = setTimeout(run, intervalMs); // hidden page: look again later, without a request
        return;
      }
      try {
        const doc = await loadRef.current();
        if (cancelled) return;
        setData(doc);
        setError(null);
      } catch (e) {
        if (cancelled) return;
        setError(e instanceof ApiError ? e : new ApiError(String(e), "", null, "network"));
      } finally {
        if (!cancelled) setLoading(false);
      }
      if (!cancelled && intervalMs !== null) timer = setTimeout(run, intervalMs);
    };
    void run();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [intervalMs, key, tick]);

  const reload = useCallback(() => setTick((n) => n + 1), []);
  return { data, error, loading, reload };
}
