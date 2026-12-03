// The tail of a run's progress.log (GET /runs/{id}/log, WEB-08). The first read jumps to the last TAIL_BYTES of a
// long log; after that only the new lines are asked for, every `intervalMs` while the run is alive. At most MAX_LINES
// lines are kept (a value to be checked live, requirements section 12, deviations).
import { useEffect, useState } from "react";
import { ApiError, getDoc } from "./client";
import type { LogDoc } from "./types";

export const MAX_LINES = 200;
export const TAIL_BYTES = 64 * 1024;

export type LogTail = { lines: string[]; missing: boolean; error: ApiError | null };

export function keepLast(lines: string[], more: string[], max = MAX_LINES): string[] {
  const all = lines.concat(more);
  return all.length > max ? all.slice(all.length - max) : all;
}

export function useLog(run: string | null, intervalMs: number | null): LogTail {
  const [tail, setTail] = useState<LogTail>({ lines: [], missing: false, error: null });

  useEffect(() => {
    if (!run) return;
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let offset = 0;
    let first = true;
    let dropPartial = false;
    let lines: string[] = [];
    setTail({ lines: [], missing: false, error: null });

    const step = async () => {
      if (document.hidden && intervalMs !== null && !first) {
        timer = setTimeout(step, intervalMs);
        return;
      }
      let doc: LogDoc;
      try {
        doc = await getDoc<LogDoc>(`/runs/${run}/log`, { offset });
      } catch (e) {
        if (cancelled) return;
        const err = e instanceof ApiError ? e : new ApiError(String(e), `/runs/${run}/log`, null, "network");
        if (err.status === 404) {
          setTail({ lines: [], missing: true, error: null }); // a run without its own log (older than per-run state)
          return;
        }
        setTail({ lines, missing: false, error: err });
        if (intervalMs !== null) timer = setTimeout(step, intervalMs);
        return;
      }
      if (cancelled) return;
      if (first && doc.size - doc.offset > TAIL_BYTES) {
        first = false;
        offset = doc.size - TAIL_BYTES; // a long log: start near its end
        dropPartial = true;
        void step();
        return;
      }
      first = false;
      const got = dropPartial ? doc.lines.slice(1) : doc.lines; // the first line after a jump may be cut
      dropPartial = false;
      offset = doc.offset;
      lines = keepLast(lines, got);
      setTail({ lines, missing: false, error: null });
      if (doc.offset < doc.size && doc.lines.length > 0) void step(); // more to read now
      else if (intervalMs !== null) timer = setTimeout(step, intervalMs);
    };
    void step();
    return () => {
      cancelled = true;
      if (timer) clearTimeout(timer);
    };
  }, [run, intervalMs]);

  return tail;
}
