// The Evaluate view of a run (`/runs/:run/evaluate`). Its documents do not change while the view is open, so it reads
// them once and again on "Refresh" (WEB-70; WEB-40 applies to the Measure view): SweepEvaluate for a sweep,
// AgentEvaluate for an agent run.
import { Download, Info, RefreshCw } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useParams } from "react-router";
import { getDoc } from "../../api/client";
import type { StatusDoc } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { useI18n } from "../../i18n/i18n";
import { useMode } from "../../mode";
import { modeTarget } from "../beginner/modeRoute";
import { SequenceStripe, StateStripe } from "../measure/StateStripe";
import { runSteps } from "../run/RunRoute";
import { AgentEvaluate } from "./AgentEvaluate";
import { SweepEvaluate } from "./SweepEvaluate";

export function EvaluateView() {
  const { t } = useI18n();
  const { run = "" } = useParams();
  const [refresh, setRefresh] = useState(0);
  const status = usePoll(() => getDoc<StatusDoc>(`/runs/${run}/status`), null, `${run}:${refresh}`);
  const st = status.data;
  const kind = st?.kind;
  const title = kind ? t("evaluate.title", { kind }) : t("run.title", { run });
  const { mode } = useMode();
  const to = modeTarget("evaluate", mode, run, st); // WEB-156: a beginner sees its own sweep as result cards
  if (to) return <Navigate to={to} replace />;

  return (
    <>
      <StepBar active="evaluate" done={["machine", "models", "plan", "measure"]} links={runSteps(run)} />
      <main className="page">
        <PageHead title={title} subtitle={t(kind === "agent" ? "evaluate.subtitle.agent" : "evaluate.subtitle.sweep")} />
        {status.error && <ApiErrorNote error={status.error} />}
        {mode === "beginner" && st && (
          <p className="flag info"><Info size={16} aria-hidden="true" />{t("beginner.advancedView")}</p>
        )}
        {st && (
          <>
            {st.sequence && <SequenceStripe sequence={st.sequence} part={st.run} />}
            <StateStripe status={st} />
            <div className="btn-row">
              <button type="button" className="btn small" onClick={() => setRefresh((n) => n + 1)}>
                <RefreshCw size={14} aria-hidden="true" /> {t("evaluate.refresh")}
              </button>
              <Link className="btn small" to={`/export?run=${run}`}>
                <Download size={14} aria-hidden="true" /> {t("evaluate.export")}
              </Link>
            </div>
            {kind === "sweep" && <SweepEvaluate run={run} refresh={refresh} />}
            {kind === "agent" && <AgentEvaluate run={run} refresh={refresh} />}
          </>
        )}
      </main>
    </>
  );
}
