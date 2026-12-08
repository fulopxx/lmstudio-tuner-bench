// The actions of a run for its state (step F3; architecture section 11.9, WEB-47, WEB-131), without React. The table of
// section 11.9 is the only source: one function per kind, tested row by row. The core stays the judge; a refusal is
// shown as it is (WEB-135).
import type { Kind, Request, RunRow, RunState, StatusDoc } from "../../api/types";

export type ActionId =
  | "pause" | "pauseNow" | "stop" | "stopNow" | "cancel" | "resume" | "keepPaused" | "resumeFrom" | "redoFailed"
  | "resumeEnv" | "partial" | "close" | "evaluate" | "againFrom";

/** What the actions are decided on: the run, or for a sequence the sequence with the kind of its phase. */
export type Target = {
  /** the run whose Evaluate view "Partial results" and "Evaluate" open: the run itself or the current part */
  run: string;
  /** the id that `bench resume --run` and `bench close` get: the run, or the sequence */
  control: string;
  /** sweep, or agent for an agent run and a sequence in its agent phase */
  kind: "sweep" | "agent";
  sequence: boolean;
  state: RunState | "?" | undefined;
  /** a pending pause or stop request (IF-14) */
  requested: Request | null;
  /** why a paused sweep waits (IF-74); undefined from an older core without the field */
  pausedBy?: "request" | "machine" | null;
  /** jobs of the sweep's plan, for "from job N" (WEB-137); null when not known */
  total: number | null;
  /** the reason the core gives for a pause or an abort; changes when a resume is refused for an unready machine */
  reason?: string | null;
  /** failed jobs of a sweep; "Redo failed jobs" is offered only when it is not 0 (WEB-157); null or undefined when not
   *  known (a row of the run list, a sequence), and then it is offered */
  failed?: number | null;
};

/** WEB-154: what shows that a run has reacted to a request: its state, its pending request, why it is paused and
 *  the reason the core gives. */
export function reactionKey(t: Target): string {
  return JSON.stringify([t.state, t.requested?.cmd ?? null, t.requested?.now ?? null, t.pausedBy ?? null, t.reason ?? null]);
}

/** The target of a Measure view: its status document; a sequence acts as a whole (architecture 11.9). */
export function targetOfStatus(st: StatusDoc): Target | null {
  if (!st.run) return null;
  const seq = st.sequence;
  const partState = st.gone ? "gone" : st.state;
  if (seq) {
    // a living sequence acts through its current part (pause and stop go to the active run); an ended one as a whole
    const state = seq.alive ? partState : seq.gone ? "gone" : seq.state;
    return { run: st.run, control: seq.run, kind: seq.phase === "agent" ? "agent" : "sweep", sequence: true, state,
      requested: st.requested ?? null, pausedBy: pausedByOf(st), total: st.kind === "sweep" ? st.total ?? null : null,
      reason: st.reason ?? null, failed: null };
  }
  return { run: st.run, control: st.run, kind: st.kind === "agent" ? "agent" : "sweep", sequence: false,
    state: partState, requested: st.requested ?? null, pausedBy: pausedByOf(st), total: st.kind === "sweep" ? st.total ?? null : null,
    reason: st.reason ?? null, failed: st.kind === "sweep" ? st.failed ?? null : null };
}

/** IF-74; an older core without the field: undefined, and a pause offers what a requested one does */
function pausedByOf(st: StatusDoc): Target["pausedBy"] {
  const v = st.paused_by;
  return v === "request" || v === "machine" || v === null ? v : undefined;
}

/** The target of a row of the run list (the unfinished runs of WEB-128). */
export function targetOfRow(row: RunRow): Target {
  const kind: Kind = row.kind;
  const agentPart = kind === "agent" || (kind === "sequence" && row.phase === "agent");
  return { run: kind === "sequence" ? (agentPart ? row.agent_run : row.sweep_run) ?? row.run : row.run,
    control: row.run, kind: agentPart ? "agent" : "sweep", sequence: kind === "sequence", state: row.state,
    requested: null, total: kind === "sweep" ? row.total : null };
}

/** Architecture 11.9, sweep and a sequence in its sweep phase; "Redo failed jobs" only when a job failed (WEB-157). */
function sweepActions(t: Target): ActionId[] {
  const actions = sweepStateActions(t);
  return t.failed === 0 ? actions.filter((a) => a !== "redoFailed") : actions;
}

function sweepStateActions(t: Target): ActionId[] {
  switch (t.state) {
    case "starting":
      return ["stop", "stopNow"];
    case "running":
      if (t.requested) return t.requested.cmd === "stop" && t.requested.now ? ["cancel"] : ["cancel", "stopNow"];
      return ["pause", "pauseNow", "stop", "stopNow"];
    case "paused":
      return t.pausedBy === "machine" ? ["keepPaused", "stop"] : ["resume", "stop"];
    case "stopped":
    case "gone":
      return ["resume", "resumeFrom", "redoFailed", "partial", "close"];
    case "aborted":
      return ["resume", "redoFailed", "resumeEnv", "partial", "close"];
    case "done":
      return t.sequence ? ["evaluate"] : ["evaluate", "againFrom", "redoFailed"];
    case "closed":
      return ["evaluate"];
    default:
      return ["partial", "close"];
  }
}

/** Architecture 11.9, agent run and a sequence in its agent phase: never paused or resumed. */
function agentActions(t: Target): ActionId[] {
  switch (t.state) {
    case "starting":
    case "running":
      return t.requested?.cmd === "stop" ? [] : ["stop"];
    case "done":
    case "closed":
      return ["evaluate"];
    default: // stopped, aborted, gone, unknown
      return ["partial", "close"];
  }
}

export function actionsOf(t: Target): ActionId[] {
  return t.kind === "agent" ? agentActions(t) : sweepActions(t);
}

/** WEB-132: the actions that cannot be undone and are confirmed first. */
export function needsConfirmation(t: Target, a: ActionId): boolean {
  return a === "close" || (a === "stop" && t.kind === "agent");
}

/** The route and the body of an action; null for the ones that only open a view. */
export function requestOf(t: Target, a: ActionId, fromJob: number | null, reason: string):
  { route: string; body: Record<string, unknown> } | null {
  const resume = `/runs/${encodeURIComponent(t.control)}/resume`;
  switch (a) {
    case "pause": return { route: "/runs/current/pause", body: { now: false } };
    case "pauseNow": return { route: "/runs/current/pause", body: { now: true } };
    case "keepPaused": return { route: "/runs/current/pause", body: { now: false } };
    case "stop": return { route: "/runs/current/stop", body: { now: false } };
    case "stopNow": return { route: "/runs/current/stop", body: { now: true } };
    case "cancel":
    case "resume": return { route: resume, body: {} };
    case "resumeFrom":
    case "againFrom": return { route: resume, body: { from_job: fromJob } };
    case "redoFailed": return { route: resume, body: { redo_failed: true } };
    case "resumeEnv": return { route: resume, body: { allow_env_change: true } };
    case "close": return { route: `/runs/${encodeURIComponent(t.control)}/close`, body: reason.trim() ? { reason: reason.trim() } : {} };
    default: return null;
  }
}

/** WEB-137: a whole number from 1 to the jobs of the plan. */
export function validFromJob(text: string, total: number | null): number | null {
  if (!total || !/^\d+$/.test(text.trim())) return null;
  const n = Number(text.trim());
  return n >= 1 && n <= total ? n : null;
}
