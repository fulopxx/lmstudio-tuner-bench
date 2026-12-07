// The Measure view in beginner mode (web concept K2; WEB-145): the percentage of the run, the beginner text of its state
// and the beginner actions of architecture section 11.9, and no job list or log. A finished sweep goes on to its result
// cards (WEB-146).
import { Navigate } from "react-router";
import type { StatusDoc } from "../../api/types";
import { useI18n } from "../../i18n/i18n";
import { targetOfStatus } from "../control/actions";
import { progressOf } from "../overview/ActiveRun";
import { BeginnerControls } from "./BeginnerControls";

export function BeginnerMeasure({ status, onDone }: { status: StatusDoc; onDone: () => void }) {
  const { t } = useI18n();
  const target = targetOfStatus(status);
  if (!target) return <p className="lead muted">{t("measure.partNotStarted")}</p>;
  if (target.kind === "sweep" && !target.sequence && target.state === "done") {
    return <Navigate to={`/runs/${target.run}/result`} replace />;
  }
  const p = progressOf(status);
  const pct = p ? Math.round((100 * p.done) / p.total) : null;
  return (
    <section className="panel beginner-measure">
      {pct !== null && target.kind === "sweep" && !target.sequence && (
        <div className="progress" role="progressbar" aria-label={t("measure.progress")} aria-valuenow={pct}
          aria-valuemin={0} aria-valuemax={100}>
          <div style={{ width: `${pct}%` }} />
        </div>
      )}
      <BeginnerControls target={target} onDone={onDone} reason={status.reason} percent={pct} />
      {status.alive && <p className="note">{t("measure.closeNote")}</p>}
    </section>
  );
}
