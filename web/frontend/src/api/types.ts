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

/** `bench status [--run <id>] [--jobs]` (without --run: the active run, otherwise the latest sweep). For a sequence
 *  it is the document of the run of its current phase, with the sequence under `sequence`. */
export type SequenceInfo = {
  run: string; state: RunState; phase: string | null; alive: boolean; gone: boolean;
  reason?: string | null; sweep_run?: string | null; agent_run?: string | null;
};
/** The job or model being worked on; only while the runner is alive. */
export type Current = {
  n?: number;
  model?: string;
  config?: string;                 // sweep
  phase?: string | null;           // the core's phase text, shown as it is
  elapsed_s?: number;
  task?: string | null;            // agent
  repeat?: number | null;          // agent
  attempts_done?: number | null;   // agent: of the current model
  attempts_total?: number | null;  // agent: of the current model
};
export type Request = { cmd: string; now: boolean };
export type LastRequest = { cmd: string | null; now: boolean; source: string | null; ts: number | null };
/** `--jobs`: every job of the sweep; status null = not measured yet */
export type JobRow = { n: number; model: string; config: string; status: string | null };
/** A result row of the sweep (results/sweep_<id>.jsonl); only the fields the view shows */
export type ResultRow = {
  job_id: string; model: string; config: string; status: string;
  decode_tok_s?: number | null; vram_delta_mib?: number | null; near_vram_limit?: boolean;
  job_s?: number | null; finished?: string; error?: string;
};
/** One finished attempt of an agent run; pass or fail is judged after the model, so only the harness status */
export type AttemptRow = {
  model: string; task: string; repeat: number; status: string; rounds: number | null; seconds: number | null;
};
export type StatusDoc = {
  schema_version: number;
  run: string | null;
  kind: Kind | null;
  state?: RunState | "?";
  alive?: boolean;
  gone?: boolean;
  finished: boolean;
  reason?: string | null;
  /** IF-74: who paused a sweep, "request" or "machine"; null when not paused; missing from an older core */
  paused_by?: "request" | "machine" | null;
  warning?: string | null;
  heartbeat_late_s?: number | null;
  requested?: Request | null;
  last_request?: LastRequest | null;
  total?: number | null;          // sweep: jobs; agent: models
  finished_jobs?: number;         // sweep
  failed?: number;                // sweep
  ok_jobs?: number;               // sweep
  remaining_s?: number | null;    // sweep
  jobs?: JobRow[];                // sweep, with --jobs
  last_results?: ResultRow[];     // sweep, without --jobs: the last six, oldest first
  attempts_done?: number | null;  // agent
  attempts_total?: number | null; // agent
  last_attempts?: AttemptRow[];   // agent, oldest first
  current?: Current | null;
  sequence?: SequenceInfo;
};
/** `bench evaluate --run <id> [--in-tokens N] [--out-tokens N]`: the ranking of a sweep's configurations for a
 *  request of in_tokens + out_tokens (est_s), and the recommendation per model and context length. */
export type EvalRow = {
  config: string; status: string; ctx: number | null; kv: string | null; offload: number | null;
  batch: number | null; flash?: boolean | null; prompt: number | null; decode: number | null;
  vram_peak: number | null; est_s: number | null; flags: string[];
  pareto?: boolean;               // on the front of peak VRAM and estimated time of its model (IF-60)
};
export type Recommendation = {
  model: string; ctx: number | null; candidates: number; alternative: string; config: string; kv: string | null;
  offload: number | null; batch: number | null; prompt: number | null; decode: number | null; est_s: number | null;
  flags: string[];
  /** IF-67: the load settings of the recommended configuration as its result row records them */
  settings?: Record<string, unknown>;
  /** IF-68: the same settings in a fixed order with the name of the row in LM Studio's load panel (null where it is
   *  not documented, IF-70) and a short Hungarian description; missing from an older core */
  setup?: SetupRow[];
};
export type SetupRow = { key: string; label: string | null; label_hu: string; value: unknown };
export type EvaluateDoc = {
  schema_version: number; run: string; in_tokens: number; out_tokens: number;
  recommendations: Recommendation[]; analysis: Record<string, EvalRow[]>;
};

/** `bench agent report --run <id> --no-write`: per model the pass rate and the failures, judged by the core (FA-43). */
export type AgentFailure = {
  task: string; attempt: number; category: string; subcode: string | null; silent: boolean; seq: number | null;
  rule: string | null;
};
export type AgentModel = {
  attempts: number; passed: number; pass_rate: number | null; wilson95: [number, number] | null;
  pass_hat_k: number | null; k: number; failed: number; silent: number; infra: number;
  median_rounds: number | null; median_seconds: number | null;
  categories: Record<string, number>; mitigations: Record<string, string>; notes: string[];
  longest_reliable_chain?: { length: number; threshold: number } | null;
  failures: AgentFailure[];
};
export type AgentReportDoc = {
  schema_version: number; runs: string[];
  data: { models: Record<string, AgentModel>; taxonomy_version?: number };
};

/** `bench agent show <run> <task-attempt> --model`: one attempt re-judged from its trace (FA-47). `row` is its result
 *  row, `mark` the sequence number of the evidence event, `events` the trace as written; fields this view does not
 *  name stay in the objects and are not shown. */
/** A further finding of an attempt next to its primary category (FA-30): category, subcode and its evidence. */
export type AttemptFinding = { category: string; subcode: string | null; seq: number | null; rule: string | null };
export type ShownAttempt = {
  model: string; task: string; attempt: number; status: string | null; passed: boolean | null;
  checks: Record<string, boolean> | null; tools_called: string[] | null; primary: string | null;
  subcode: string | null; level: string | null; evidence: { seq: number | null; rule: string | null } | null;
  secondary: AttemptFinding[] | null; silent: boolean | null; flags: string[] | null; answer: string | null;
  rounds: number | null; tool_calls: number | null; limits_hit: string[] | null; seconds: number | null;
  error: string | null;
};
export type TraceEvent = { seq: number; event: string; [field: string]: unknown };
/** A call the task expects, as written in the task file: arguments as matchers (equals, one_of, any; IF-61). */
export type ExpectedCall = { name: string; arguments?: Record<string, unknown> };
export type AttemptDoc = {
  schema_version: number; attempt: string; row: ShownAttempt; mark: number | null; events: TraceEvent[];
  expected_calls?: ExpectedCall[]; forbidden_tools?: string[]; rule_descriptions?: Record<string, string>;
};

/** GET /runs/{id}/log: complete lines of progress.log from a byte offset (WEB-08) */
export type LogDoc = { schema_version: number; run: string; offset: number; size: number; lines: string[] };

/** `bench check` */
export type Finding = { check: string; level: "ok" | "warn" | "fail" | string; detail: string; value?: unknown };
/** GET /machine/check: `bench check`, with the thresholds it used (IF-20) */
/** The environment of the machine as the result rows record it (IF-64); a value the check cannot read is null */
export type Environment = {
  gpu: string | null; vram_total_mib: number | null; driver: string | null; lmstudio_app: string | null;
  runtime: string | null; sdk: string | null; harness: string | null; os: string | null; python: string | null;
  node: string | null;
};
export type CheckDoc = {
  schema_version: number; ready: boolean; findings: Finding[]; min_free_mib?: number; max_util?: number;
  /** IF-64; missing in the answer of an older core */
  environment?: Environment;
};

/** One model of GET /models (`bench models list`, CR-20 to CR-23); own tags of `configs/models.local.json` come as
 *  further fields */
export type ModelRow = {
  key: string; type?: string; vision?: boolean; tool_use?: boolean; architecture?: string; params?: string;
  quantization?: string; max_context?: number; size_bytes?: number; first_seen?: string; baseline?: boolean;
  new?: boolean; [tag: string]: unknown;
};
export type ModelsDoc = { schema_version: number; where: string | null; new_days: number | null; models: ModelRow[] };

/** GET /commands (`bench commands`, CL-08): the command tree with every option, its default and description */
export type CommandOption = {
  name: string; type: string; default: unknown; const?: unknown; description: string;
  /** the core's text for a default it computes or reads from elsewhere (e.g. "the models of the grid") */
  default_rule?: string | null;
};
export type CommandNode = { name: string; path: string; options: CommandOption[]; commands: CommandNode[] };
export type CommandsDoc = CommandNode & { schema_version: number };

/** `bench export --list-formats` (EX-18) */
export type ExportFormat = {
  format: string;
  available: boolean;
  reason: string | null;
  install: string | null;
  /** the format takes --lang (EX-21) */
  language: boolean;
};
export type ExportFormatsDoc = { schema_version: number; formats: ExportFormat[] };

/** The manifest of `bench export` (EX-16, EX-20) */
export type ExportRun = { run: string; kind: Kind; state: RunState; done: number; total: number | null; partial: boolean };
export type ExportDoc = {
  schema_version: number;
  export_schema_version: number;
  format: string;
  language: string | null;
  partial: boolean;
  runs: ExportRun[];
  files: { path: string; table: string; bytes: number }[];
};

/** `bench rules` (IF-66): every failure rule with its English and Hungarian description */
export type RulesDoc = { schema_version: number; rules: { id: string; description: string; description_hu: string | null }[] };

/** `bench grids` (IF-30): a grid with a problem cannot be run; `models` null means it has no model list */
export type GridRow = {
  name: string; file: string; default: boolean; comment: string | null; models: number | null; configs: number | null;
  jobs: number | null; note: string | null; problem: string | null;
};
export type GridsDoc = { schema_version: number; folder: string; grids: GridRow[] };

/** `bench agent tasks` (IF-32) and `bench agent tasks <name>` */
export type TaskSetRow = { name: string; file: string; hash: string | null; tasks: number | null; comment: string | null;
  problem: string | null };
export type TaskSetsDoc = { schema_version: number; folder: string; task_sets: TaskSetRow[] };
export type TaskSetDoc = { schema_version: number; name: string; tasks: { id: string }[] };

/** The plans of `--dry-run` (IF-24, IF-39) */
export type PlannedJob = { n: number; id: string; model: string; config: string; settings: Record<string, unknown> };
export type SweepPlan = { grid: string; jobs: PlannedJob[]; warning?: string | null };
export type AgentPlan = {
  tasks_file: string; tasks: string[]; repeats: number; context: number; attempts_per_model: number;
  attempts_total: number; models: { model: string; time_limit_s: number | null }[];
};
export type SweepPlanDoc = SweepPlan & { schema_version: number };
export type AgentPlanDoc = AgentPlan & { schema_version: number };
export type SequencePlanDoc = { schema_version: number; sweep: SweepPlan; agent: AgentPlan };
export type PlanDoc = SweepPlanDoc | AgentPlanDoc | SequencePlanDoc;

/** The answer of a detached start (WEB-11): the run that took the lock; `run` is also in the document of a process
 *  that ended before the server saw its lock */
export type StartDoc = { schema_version: number; run?: string | null; kind?: Kind | null; start?: string };

/** `bench models refresh`: the registry after the refresh and what changed */
export type RefreshDoc = { schema_version: number; count: number; first_snapshot: boolean; appeared: string[];
  disappeared: string[] };
