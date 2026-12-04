// Whether the server answers (WEB-59 to WEB-63). Every request reports here: an answer of any kind means the server is
// up; no answer (or one that is not a document of the server) means it is not. While it does not answer, polled
// views keep asking every 3 s, but only for RETRY_LIMIT_MS after the first unanswered request; then they stop and the
// notice says so. "Try again" opens a new window of asking and loads every view again; so does the first answer after
// a loss. The interface cannot start the server: a browser page has no way to start a process on the machine.
// Every answer also names the build the server serves (WEB-74); when it differs from the build of the first answer,
// this page runs older code than the server and offers a reload (WEB-75).
import { useSyncExternalStore } from "react";

export const RETRY_LIMIT_MS = 2 * 60 * 1000;

export type Connection = {
  /** time (ms) of the first unanswered request of this loss, null while the server answers */
  since: number | null;
  /** asking has stopped: no answer for the retry limit */
  gaveUp: boolean;
  /** raised on "Try again" and when the server answers again: every view loads again */
  epoch: number;
  /** the server serves another build of the interface than the one this page was loaded from (WEB-75) */
  stale: boolean;
};

let state: Connection = { since: null, gaveUp: false, epoch: 0, stale: false };
let pageBuild: string | null = null;
let windowStart: number | null = null;
let limitMs = RETRY_LIMIT_MS;
const listeners = new Set<() => void>();

function set(next: Connection) {
  state = next;
  listeners.forEach((l) => l());
}

/** An answer of the server, with the build id of its header (null without one: no build, no check). */
export function reportAnswer(build: string | null = null): void {
  if (build !== null && pageBuild === null) pageBuild = build; // the first answer: the build of this page
  const stale = state.stale || (build !== null && build !== pageBuild);
  if (state.since === null) {
    if (stale !== state.stale) set({ ...state, stale });
    return;
  }
  windowStart = null;
  set({ since: null, gaveUp: false, epoch: state.epoch + 1, stale }); // back: load the views that do not poll, too
}

export function reportNoAnswer(now = Date.now()): void {
  if (windowStart === null) windowStart = now;
  const gaveUp = now - windowStart >= limitMs;
  if (state.since === null || gaveUp !== state.gaveUp) set({ ...state, since: state.since ?? now, gaveUp });
}

/** "Try again": a new window of asking, and every view loads again now. */
export function retryNow(): void {
  windowStart = null;
  set({ ...state, gaveUp: false, epoch: state.epoch + 1 });
}

export function connection(): Connection {
  return state;
}

export function useConnection(): Connection {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    () => state,
  );
}

/** Tests only: a fresh state and, optionally, a shorter retry limit. */
export function resetConnection(limit = RETRY_LIMIT_MS): void {
  windowStart = null;
  pageBuild = null;
  limitMs = limit;
  set({ since: null, gaveUp: false, epoch: 0, stale: false });
}
