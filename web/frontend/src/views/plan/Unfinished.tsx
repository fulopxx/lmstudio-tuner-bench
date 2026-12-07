// WEB-128: before a new measurement, the runs that ended unfinished (stopped, aborted, unknown, process gone) with the
// actions of their state (architecture section 11.9), and a control that goes on without them. Nothing is removed
// automatically (web concept section 8.3); the list asks `bench runs` again after each action.
import { ChevronRight, TriangleAlert } from "lucide-react";
import type { RunRow } from "../../api/types";
import { StateTag } from "../../components/StateTag";
import { useI18n } from "../../i18n/i18n";
import { targetOfRow } from "../control/actions";
import { RunControls } from "../control/RunControls";
import { BeginnerControls } from "../beginner/BeginnerControls";

export const UNFINISHED: readonly string[] = ["stopped", "aborted", "unknown", "gone"];

/** The unfinished runs: a part of a sequence is listed with its sequence, not on its own. */
export function unfinished(runs: readonly RunRow[]): RunRow[] {
  return runs.filter((r) => !r.parent && UNFINISHED.includes(r.state));
}

export function Unfinished({ runs, onChanged, onSkip, beginner = false }: {
  runs: RunRow[]; onChanged: () => void; onSkip: () => void;
  /** the beginner start (step F4): the beginner text and actions of section 11.9 */
  beginner?: boolean;
}) {
  const { t } = useI18n();
  return (
    <section className="panel" aria-labelledby="unfinished-head">
      <div className="panel-head">
        <TriangleAlert size={16} aria-hidden="true" />
        <h2 id="unfinished-head">{t("plan.unfinished")}</h2>
        <span className="sub">{t("plan.unfinishedNote")}</span>
      </div>
      <ul className="unfinished">
        {runs.map((r) => (
          <li key={r.run}>
            <p className="lead">
              <StateTag state={r.state} />
              <span>{r.kind} <span className="mono">{r.run}</span>{r.phase ? ` · ${t("measure.phase", { phase: r.phase })}` : ""}</span>
            </p>
            {beginner ? <BeginnerControls target={targetOfRow(r)} onDone={onChanged} />
              : <RunControls target={targetOfRow(r)} onDone={onChanged} compact />}
          </li>
        ))}
      </ul>
      <div className="btn-row end">
        <button type="button" className="btn primary" onClick={onSkip}>
          {t("plan.withoutThem")} <ChevronRight size={14} aria-hidden="true" />
        </button>
      </div>
    </section>
  );
}
