// The parts of the command line documents the views read. The documents are those of `bench <command> --json`
// (schema_version 1); fields not listed here are passed through unused.

export type Kind = "sweep" | "agent" | "sequence";
export type RunState =
  | "starting" | "running" | "paused" | "stopped" | "done" | "aborted" | "closed" | "gone" | "unknown";

/** `bench runs` */
export type RunRow = {
  run: string;
  kind: Kind;
  state: RunState;
  alive: boolean;
  started: string | null;
  done: number;
  total: number | null;
  closed_from: string | null;
  parent: string | null;
  phase?: string | null;
  sweep_run?: string | null;
  agent_run?: string | null;
};
export type RunsDoc = { schema_version: number; runs: RunRow[] };

/** `bench status` (the active run, otherwise the latest sweep) */
export type SequenceInfo = { run: string; state: RunState; phase: string | null; alive: boolean; gone: boolean };
export type StatusDoc = {
  schema_version: number;
  run: string | null;
  kind: Kind | null;
  state?: RunState | "?";
  alive?: boolean;
  gone?: boolean;
  finished: boolean;
  reason?: string | null;
  total?: number | null;          // sweep: jobs; agent: models
  finished_jobs?: number;         // sweep
  attempts_done?: number | null;  // agent
  attempts_total?: number | null; // agent
  current?: { model?: string; n?: number } | null;
  sequence?: SequenceInfo;
};

/** `bench check` */
export type Finding = { check: string; level: "ok" | "warn" | "fail" | string; detail: string };
export type CheckDoc = { schema_version: number; ready: boolean; findings: Finding[] };
