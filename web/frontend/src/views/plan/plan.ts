// The logic of the Plan step (step F2) without React: the option fields taken from `bench commands --json` (WEB-42),
// the request body of a plan and of a start, and the reason that keeps the start disabled. The core keeps every rule
// and default; the view only asks it and repeats what it says.
import type { CommandNode, CommandOption, CommandsDoc, GridRow, Kind } from "../../api/types";

/** The command of each kind, as `bench commands` names it */
export const COMMAND: Record<Kind, string> = { sweep: "bench run", agent: "bench agent run", sequence: "bench sequence" };
/** The routes of the dry-run and of the detached start (WEB-10, WEB-125) */
export const PLAN_ROUTE: Record<Kind, string> = { sweep: "/plans", agent: "/agent-plans", sequence: "/sequence-plans" };
export const START_ROUTE: Record<Kind, string> = { sweep: "/runs", agent: "/agent-runs", sequence: "/sequences" };

/** Options the view offers with its own controls (grid, models, task set, tasks) or never (WEB-12: --scripted; the
 *  dry-run and --json are added by the routes). --model is covered by --models. */
const OWN = new Set(["grid", "models", "model", "tasks", "only", "scripted", "dry-run", "json"]);

export function findCommand(node: CommandNode, path: string): CommandNode | undefined {
  return node.path === path ? node : node.commands.map((c) => findCommand(c, path)).find(Boolean);
}

/** The option of a command by its long name, e.g. "--grid". */
export function optionOf(doc: CommandsDoc | null, kind: Kind, name: string): CommandOption | undefined {
  return doc ? findCommand(doc, COMMAND[kind])?.options.find((o) => o.name === name) : undefined;
}

/** A field of the option list: its option, the body key of the route and whether it belongs to the agent part. */
export type Field = { option: CommandOption; key: string; stem: string; agentPart: boolean };

/** The body key of an option: "--agent-load-timeout" -> "agent_load_timeout" (the names of the route table). */
export function bodyKey(name: string): string {
  return name.replace(/^--/, "").replace(/-/g, "_");
}

/** The fields of a kind: every option of its command the view has no own control for. */
export function fieldsOf(doc: CommandsDoc | null, kind: Kind): Field[] {
  const node = doc ? findCommand(doc, COMMAND[kind]) : undefined;
  const fields: Field[] = [];
  for (const option of node?.options ?? []) {
    const bare = option.name.replace(/^--/, "");
    const agentPart = kind === "agent" || (kind === "sequence" && bare.startsWith("agent-"));
    const stem = kind === "sequence" && bare.startsWith("agent-") ? bare.slice("agent-".length) : bare;
    if (!option.name.startsWith("--") || OWN.has(stem) || option.type === "flag") continue;
    fields.push({ option, key: bodyKey(option.name), stem, agentPart });
  }
  return fields;
}

/** The default an empty field stands for: the core's value, or its rule where it computes one. */
export function defaultText(option: CommandOption | undefined): string {
  if (!option) return "";
  if (option.default !== null && option.default !== undefined) return String(option.default);
  return option.default_rule ?? "";
}

/** The placeholder of a field: only a default value, never a rule text (it would be cut off; shown below instead). */
export function valueDefault(option: CommandOption): string {
  return option.default !== null && option.default !== undefined ? String(option.default) : "";
}

const NUMBER_TYPES = new Set(["int", "float", "at_least_one"]);
export function isNumber(option: CommandOption): boolean {
  return NUMBER_TYPES.has(option.type);
}

/** The value of a field for the body: undefined when empty, null when it cannot be a value of the option. */
export function fieldValue(option: CommandOption, text: string): string | number | undefined | null {
  const s = text.trim();
  if (!s) return undefined;
  if (!isNumber(option)) return s;
  const n = Number(s);
  if (!Number.isFinite(n) || n < 0) return null;
  if (option.type !== "float" && !Number.isInteger(n)) return null;
  return n;
}

/** What the user chose; values are kept per kind, because e.g. --repeats means jobs or attempts. */
export type Choice = {
  grid: string;                 // "" = the core's default grid
  models: string[];             // sweep, agent run, the sweep part of a sequence
  agentModels: string[];        // the agent part of a sequence
  tasks: string;                // "" = the core's default task set
  only: string[];               // [] = every task of the set
  values: Record<Kind, Record<string, string>>;
};

export const EMPTY_CHOICE: Choice = {
  grid: "", models: [], agentModels: [], tasks: "", only: [],
  values: { sweep: {}, agent: {}, sequence: {} },
};

/** The request body of the plan and of the start of a kind, or the keys of the fields that cannot be values. */
export function bodyOf(kind: Kind, choice: Choice, fields: Field[]): { body: Record<string, unknown>; invalid: string[] } {
  const body: Record<string, unknown> = {};
  const invalid: string[] = [];
  const prefix = kind === "sequence" ? "agent_" : "";
  if (kind !== "agent" && choice.grid) body.grid = choice.grid;
  if (choice.models.length) body.models = choice.models;
  if (kind === "sequence" && choice.agentModels.length) body.agent_models = choice.agentModels;
  if (kind !== "sweep") {
    if (choice.tasks) body[`${prefix}tasks`] = choice.tasks;
    if (choice.tasks && choice.only.length) body[`${prefix}only`] = choice.only;
  }
  for (const f of fields) {
    const v = fieldValue(f.option, choice.values[kind][f.key] ?? "");
    if (v === null) invalid.push(f.key);
    else if (v !== undefined) body[f.key] = v;
  }
  return { body, invalid };
}

/** The grid a sweep uses: the chosen one, or the one the core marks as its default. */
export function gridOf(grids: GridRow[] | null, chosen: string): GridRow | undefined {
  return grids?.find((g) => (chosen ? g.file === chosen : g.default));
}

export type Missing = "sweepModels" | "agentModels" | null;

/** Why the start needs models (WEB-124, decision D1 of step F2): a sweep without chosen models measures the models of
 *  its grid, so only a grid without a model list needs them; an agent run always does. A --where filter of the same
 *  part is a choice of models as well. The core decides in the end; its refusal of the dry-run is shown (WEB-126). */
export function missingModels(kind: Kind, choice: Choice, grids: GridRow[] | null): Missing {
  const v = choice.values[kind];
  if (kind !== "agent") {
    const grid = gridOf(grids, choice.grid);
    if (grid && grid.models === null && !choice.models.length && !v.where?.trim()) return "sweepModels";
  }
  if (kind === "agent" && !choice.models.length && !v.where?.trim()) return "agentModels";
  if (kind === "sequence" && !choice.agentModels.length && !v.agent_where?.trim()) return "agentModels";
  return null;
}
