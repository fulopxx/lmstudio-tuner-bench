// WEB-156: a page of one mode opened in the other mode goes to the matching page of that mode (owner, 2026-12-07,
// step F6). One table, tested row by row: the pages the beginner start covers (Plan, Machine, Models, Export) lead
// to the beginner start; the Evaluate view of a finished sweep of its own leads to its result cards, and the result
// cards lead to the Evaluate view in advanced mode. Every other page stays and is shown as it is.
import type { StatusDoc } from "../../api/types";
import type { Mode } from "../../mode";

export type PageId = "plan" | "machine" | "models" | "export" | "evaluate" | "result";

/** The address a page goes to in `mode`, or null when it stays. `st` is the status of the page's run, if any. */
export function modeTarget(page: PageId, mode: Mode, run?: string, st?: StatusDoc | null): string | null {
  if (mode === "beginner") {
    if (page === "plan" || page === "machine" || page === "models" || page === "export") return "/";
    if (page === "evaluate" && run && st && beginnerResult(st)) return `/runs/${run}/result`;
    return null;
  }
  return page === "result" && run ? `/runs/${run}/evaluate` : null;
}

/** A run whose result the beginner sees as cards: a finished sweep that is not part of a sequence. */
export function beginnerResult(st: StatusDoc): boolean {
  return st.kind === "sweep" && !st.sequence && st.state === "done";
}
