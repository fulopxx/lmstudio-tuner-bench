// The logic of beginner mode (step F4; WEB-141 to WEB-147) without React: the body of the beginner start, the beginner
// column of architecture section 11.9 (text and actions per state) and the result cards of `bench evaluate`.
import type { EvaluateDoc, Recommendation, RunRow } from "../../api/types";
import type { TextKey } from "../../i18n/i18n";
import type { ActionId, Target } from "../control/actions";

/** WEB-144: the beginner grid and its repeats (web concept K3); speed only, no agent run (K14) */
export const BEGINNER_GRID = "configs/beginner.json";
export const BEGINNER_REPEATS = 3;

/** The body of the dry-run and of the start of a beginner sweep. */
export function startBody(models: readonly string[]): Record<string, unknown> {
  return { grid: BEGINNER_GRID, repeats: BEGINNER_REPEATS, models: [...models] };
}

/** The unfinished runs a beginner can act on (Resume, Close): a sweep of its own, stopped, aborted or gone; an agent run,
 *  a sequence and a run of unknown state are left to advanced mode (owner, 2026-12-07, step F6). */
export function beginnerUnfinished(runs: readonly RunRow[]): RunRow[] {
  return runs.filter((r) => !r.parent && r.kind === "sweep" && ["stopped", "aborted", "gone"].includes(r.state));
}

/** What a beginner sees of a run: one sentence and the actions of the beginner column. */
export type BeginnerView = { text: TextKey; actions: ActionId[]; reason?: boolean };

/** Architecture 11.9, beginner column. A beginner starts sweeps only (WEB-144): an agent run, a sequence and a run of
 *  unknown state are shown in advanced mode (`text` says so, no actions). */
export function beginnerOf(t: Target): BeginnerView {
  if (t.kind === "agent" || t.sequence) return { text: "beginner.state.advancedOnly", actions: [] };
  switch (t.state) {
    case "starting":
      return { text: "beginner.state.starting", actions: ["stop"] };
    case "running":
      if (t.requested) {
        return { text: t.requested.cmd === "stop" ? "beginner.state.stopping" : "beginner.state.pausing", actions: [] };
      }
      return { text: "beginner.state.running", actions: ["pause", "stop"] };
    case "paused":
      return t.pausedBy === "machine"
        ? { text: "beginner.state.waiting", actions: ["stop"], reason: true }
        : { text: "beginner.state.paused", actions: ["resume", "stop"] };
    case "stopped":
      return { text: "beginner.state.stopped", actions: ["resume", "close"] };
    case "gone":
      return { text: "beginner.state.gone", actions: ["resume", "close"] };
    case "aborted":
      return { text: "beginner.state.aborted", actions: ["resume", "close"], reason: true };
    case "done":
      return { text: "beginner.state.done", actions: [] };
    case "closed":
      return { text: "beginner.state.closed", actions: [] };
    default:
      return { text: "beginner.state.advancedOnly", actions: [] };
  }
}

/** One result card (WEB-146, web concept K2): a model with its recommendations, one per context length. */
export type Card = { model: string; recommendations: Recommendation[] };

/** The cards of an evaluation in alphabetical order, without ranking (web concept K2); a model of the analysis
 *  without any recommendation gets a card with none ("could not be measured"). */
export function cardsOf(doc: EvaluateDoc): Card[] {
  const byModel = new Map<string, Recommendation[]>();
  for (const model of Object.keys(doc.analysis ?? {})) byModel.set(model, []);
  for (const r of doc.recommendations) byModel.set(r.model, [...(byModel.get(r.model) ?? []), r]);
  return [...byModel.entries()]
    .map(([model, recs]) => ({ model, recommendations: [...recs].sort((a, b) => (a.ctx ?? 0) - (b.ctx ?? 0)) }))
    .sort((a, b) => a.model.localeCompare(b.model, "en", { sensitivity: "base" }));
}

/** The beginner sentence of a flag of `bench evaluate`; an unknown flag is shown as the core writes it. */
export function flagKey(flag: string): TextKey | null {
  if (flag === "spill?") return "beginner.flag.spill";
  if (flag === "unstable") return "beginner.flag.unstable";
  return null;
}
