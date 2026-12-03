// The view of one run (`/runs/:run`). Step E4 shows the Measure view of every run, read only: the state of the run is
// asked every 3 s while the view is open (WEB-40), the job list of a sweep again only when a job has finished. Which
// runs open the Evaluate view instead comes with step E5 (web concept section 7); the buttons come with step F.
import { useParams } from "react-router";
import { getDoc } from "../../api/client";
import type { StatusDoc } from "../../api/types";
import { POLL_MS, usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { useI18n } from "../../i18n/i18n";
import { progressOf } from "../overview/ActiveRun";
import { AgentMeasure } from "../measure/AgentMeasure";
import { LogPanel } from "../measure/LogPanel";
import { SequenceStripe, StateStripe } from "../measure/StateStripe";
import { SweepMeasure } from "../measure/SweepMeasure";

export function RunView({ pollMs = POLL_MS }: { pollMs?: number }) {
  const { t } = useI18n();
  const { run = "" } = useParams();
  const status = usePoll(() => getDoc<StatusDoc>(`/runs/${run}/status`), pollMs, run);
  const st = status.data; // the document of the run; for a sequence, that of its current part
  const p = st ? progressOf(st) : null;
  const percent = p ? (100 * p.done) / p.total : undefined;
  const kind = st?.kind;
  const title = kind ? t("measure.title", { kind }) : t("run.title", { run });

  return (
    <>
      <StepBar active="measure" done={["machine", "models", "plan"]} percent={percent} />
      <main className="page">
        <PageHead title={title} subtitle={t(kind === "agent" ? "measure.subtitle.agent" : "measure.subtitle.sweep")} />
        {status.error && <ApiErrorNote error={status.error} />}
        {st && (
          <>
            {st.sequence && <SequenceStripe sequence={st.sequence} part={st.run} />}
            {st.run && <StateStripe status={st} />}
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
