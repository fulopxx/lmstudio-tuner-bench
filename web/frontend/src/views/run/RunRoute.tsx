// `/runs/:run` chooses the view of a run (WEB-65, web concept section 7): an active run, and a sweep that can be
// resumed, open in the Measure view; every other run opens in the Evaluate view. A sequence opens its current part.
// Both views stay reachable through the Measure and Evaluate steps of the step bar.
import { Navigate, useParams } from "react-router";
import { getDoc } from "../../api/client";
import type { StatusDoc } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import type { StepId } from "../../components/StepBar";
import { useMode, type Mode } from "../../mode";

/** States of a sweep that `bench resume` accepts: they open the Measure view (web concept 8.2). */
const RESUMABLE = ["starting", "running", "paused", "stopped", "aborted"];

/** The address of the view a run opens in; in beginner mode a finished sweep opens its result cards (WEB-146). */
export function targetOf(st: StatusDoc, run: string, mode: Mode = "advanced"): string {
  if (mode === "beginner" && st.kind === "sweep" && !st.sequence && st.state === "done" && st.run) {
    return `/runs/${st.run}/result`;
  }
  const part = st.sequence?.run === run ? st.run : run; // a sequence: its current part
  if (!part) return `/runs/${run}/measure`; // the part of this phase has not started yet
  const measure = st.alive || st.gone && st.kind === "sweep" || st.kind === "sweep" && RESUMABLE.includes(st.state ?? "");
  return `/runs/${part}/${measure ? "measure" : "evaluate"}`;
}

/** The step bar links of a run: Measure and Evaluate of the same run. */
export function runSteps(run: string): Partial<Record<StepId, string>> {
  return { measure: `/runs/${run}/measure`, evaluate: `/runs/${run}/evaluate`, export: `/export?run=${run}` };
}

export function RunRoute() {
  const { run = "" } = useParams();
  const { mode } = useMode();
  const status = usePoll(() => getDoc<StatusDoc>(`/runs/${run}/status`), null, run);
  if (status.data) return <Navigate to={targetOf(status.data, run, mode)} replace />;
  return <main className="page">{status.error && <ApiErrorNote error={status.error} />}</main>;
}
