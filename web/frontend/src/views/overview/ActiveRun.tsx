// Active run panel of the Overview: state, kind, id and progress of the run `bench status` names, with the note
// that the page may be closed (WEB-41). Control buttons come in step F.
import { ChevronRight } from "lucide-react";
import { Link } from "react-router";
import type { ApiError } from "../../api/client";
import type { StatusDoc } from "../../api/types";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { StateTag } from "../../components/StateTag";
import { useI18n } from "../../i18n/i18n";

export function progressOf(st: StatusDoc): { done: number; total: number } | null {
  if (st.kind === "sweep" && st.total) return { done: st.finished_jobs ?? 0, total: st.total };
  if (st.kind === "agent" && st.attempts_total) return { done: st.attempts_done ?? 0, total: st.attempts_total };
  return null;
}

export function isActive(st: StatusDoc | null): boolean {
  return !!st && !!st.run && !st.finished;
}

export function ActiveRun({ status, error }: { status: StatusDoc | null; error: ApiError | null }) {
  const { t } = useI18n();
  const active = isActive(status);
  const p = status && active ? progressOf(status) : null;
  const pct = p ? Math.round((100 * p.done) / p.total) : null;
  return (
    <section className="panel">
      <div className="panel-head"><h2>{t("overview.active")}</h2></div>
      {error && <ApiErrorNote error={error} />}
      {!error && status && !active && <p className="lead muted">{t("overview.noActive")}</p>}
      {!error && status && active && (
        <>
          {status.sequence && (
            <p className="note">{t("overview.inSequence", { run: status.sequence.run, phase: status.sequence.phase ?? "-" })}</p>
          )}
          <p className="lead">
            <StateTag state={status.gone ? "gone" : status.state} />
            <span>
              {status.kind} · <span className="mono">{status.run}</span>
              {status.current?.model ? ` · ${status.current.model}` : ""}
              {p ? ` · ${t(status.kind === "agent" ? "overview.attempts" : "overview.jobs", { done: p.done, total: p.total })} · ${pct} %` : ""}
            </span>
          </p>
          {pct !== null && (
            <div className="progress" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
              <div style={{ width: `${pct}%` }} />
            </div>
          )}
          <div className="btn-row">
            <Link className="btn small" to={`/runs/${status.run}/measure`}>
              {t("overview.openMeasurement")} <ChevronRight size={14} aria-hidden="true" />
            </Link>
          </div>
          <p className="note">{t("poll.closeNote")}</p>
        </>
      )}
    </section>
  );
}
