// Loads a document and, while `intervalMs` is set, again after each answer (WEB-40: every 3 s while a run view is
// open). The next request starts only after the previous answer, and none is sent while the page is hidden. Without
// an answer from the server it keeps asking for the retry limit only (WEB-59, connection.ts); "Try again" and the
// first answer after a loss load it again (WEB-60, WEB-63).
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./client";
import { connection, useConnection } from "./connection";

export const POLL_MS = 3000;

export type Loaded<T> = { data: T | null; error: ApiError | null; loading: boolean; reload: () => void };

export function usePoll<T>(load: () => Promise<T>, intervalMs: number | null, key = ""): Loaded<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [loading, setLoading] = useState(true);
  const [tick, setTick] = useState(0);
  const { epoch } = useConnection();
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
        const err = e instanceof ApiError ? e : new ApiError(String(e), "", null, "network");
        // no answer: the page notice says so (WEB-61) and the view keeps the data it has; other errors replace it
        if (err.kind !== "network") setError(err);
      } finally {
        if (!cancelled) setLoading(false);
      }
      if (cancelled || intervalMs === null) return;
      if (connection().gaveUp) return; // WEB-59: no answer for the retry limit; "Try again" starts again
      timer = setTimeout(run, intervalMs);
    };
    void run();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [intervalMs, key, tick, epoch]);

  const reload = useCallback(() => setTick((n) => n + 1), []);
  return { data, error, loading, reload };
}
