// The Measure view of a run (`/runs/:run/measure`), read only: the state of the run is asked every 3 s while the view
// is open (WEB-40), the job list of a sweep again only when a job has finished. `/runs/:run` chooses between this view
// and the Evaluate view (WEB-65, RunRoute.tsx). The controls of the run's state are here (step F3, WEB-131). A run
// that the address would open in the Evaluate view gets a note with a link to it here (WEB-80). In beginner mode the
// view shows only the percentage, the state and the beginner actions (WEB-145, BeginnerMeasure.tsx).
import { CheckCircle2, ChevronRight } from "lucide-react";
import { Link, useParams } from "react-router";
import { getDoc } from "../../api/client";
import type { StatusDoc } from "../../api/types";
import { POLL_MS, usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { useI18n } from "../../i18n/i18n";
import { progressOf } from "../overview/ActiveRun";
import { AgentMeasure } from "./AgentMeasure";
import { LogPanel } from "./LogPanel";
import { SequenceStripe, StateStripe } from "./StateStripe";
import { SweepMeasure } from "./SweepMeasure";
import { runSteps, targetOf } from "../run/RunRoute";
import { targetOfStatus } from "../control/actions";
import { RunControls } from "../control/RunControls";
import { useMode } from "../../mode";
import { BeginnerMeasure } from "../beginner/BeginnerMeasure";

export function MeasureView({ pollMs = POLL_MS }: { pollMs?: number }) {
  const { t } = useI18n();
  const { run = "" } = useParams();
  const { mode } = useMode();
  const status = usePoll(() => getDoc<StatusDoc>(`/runs/${run}/status`), pollMs, run);
  const st = status.data; // the document of the run; for a sequence, that of its current part
  const p = st ? progressOf(st) : null;
  const percent = p ? (100 * p.done) / p.total : undefined;
  const kind = st?.kind;
  const finished = !!st?.run && targetOf(st, st.run).endsWith("/evaluate");
  const title = kind ? t("measure.title", { kind }) : t("run.title", { run });
  const target = st ? targetOfStatus(st) : null;

  return (
    <>
      <StepBar active="measure" done={["machine", "models", "plan"]} percent={percent} links={mode === "beginner" ? { evaluate: `/runs/${st?.run ?? run}/result` } : runSteps(st?.run ?? run)} />
      <main className="page">
        {mode === "beginner"
          ? <PageHead title={t("beginner.measure.title")} subtitle={t("beginner.measure.subtitle")} />
          : <PageHead title={title} subtitle={t(kind === "agent" ? "measure.subtitle.agent" : "measure.subtitle.sweep")} />}
        {status.error && <ApiErrorNote error={status.error} />}
        {st && mode === "beginner" && <BeginnerMeasure status={st} onDone={status.reload} />}
        {st && mode === "advanced" && (
          <>
            {st.sequence && <SequenceStripe sequence={st.sequence} part={st.run} />}
            {st.run && <StateStripe status={st} />}
            {target && <RunControls target={target} onDone={status.reload} />}
            {finished && (
              <p className="flag info">
                <CheckCircle2 size={16} aria-hidden="true" />{t("measure.finished")}
                <Link className="btn small" to={`/runs/${st.run}/evaluate`}>
                  {t("measure.openEvaluate")} <ChevronRight size={14} aria-hidden="true" />
                </Link>
              </p>
            )}
            {kind === "sweep" && <SweepMeasure status={st} log={<LogPanel run={st.run} alive={!!st.alive} pollMs={pollMs} />} />}
            {kind === "agent" && <AgentMeasure status={st} log={<LogPanel run={st.run} alive={!!st.alive} pollMs={pollMs} />} />}
            {!st.run && <p className="lead muted">{t("measure.partNotStarted")}</p>}
            {st.alive && <p className="note">{t("measure.closeNote")}</p>}
          </>
        )}
      </main>
    </>
  );
}
