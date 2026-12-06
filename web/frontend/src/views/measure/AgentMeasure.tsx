// Measure view of an agent run, read only: progress by model, task and repeat (IF-28, IF-29) and the latest finished
// attempts (IF-30). During the run only the harness status of an attempt is known: pass or fail and the failure
// category are judged after the model, so they are not shown here. The link to the attempt detail comes with step E6.
import { Activity, List } from "lucide-react";
import type { ReactNode } from "react";
import type { StatusDoc } from "../../api/types";
import { duration, NONE, num } from "../../format";
import { useI18n } from "../../i18n/i18n";
import { JobTag } from "./JobTag";

export function AgentMeasure({ status, log }: { status: StatusDoc; log: ReactNode }) {
  const { t } = useI18n();
  const total = status.attempts_total ?? null;
  const done = status.attempts_done ?? 0;
  const pct = total ? Math.round((100 * done) / total) : null;
  const c = status.alive ? status.current : null;
  const latest = [...(status.last_attempts ?? [])].reverse();

  return (
    <div className="cols c-1-1">
      <div className="stack">
        <section className="panel">
          <div className="panel-head"><Activity size={16} aria-hidden="true" /><h2>{t("measure.progress")}</h2></div>
          <p className="lead">
            {pct !== null && <span className="big">{pct}<small> %</small></span>}
            <span className="muted">{total !== null ? t("overview.attempts", { done, total }) : t("measure.noAttempts")}</span>
          </p>
          {pct !== null && (
            <div className="progress" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
              <div style={{ width: `${pct}%` }} />
            </div>
          )}
          {c && (
            <>
              <p className="current">
                {t("measure.agentWhere", {
                  n: c.n ?? NONE, models: status.total ?? NONE, model: c.model ?? NONE,
                  task: c.task ?? NONE, repeat: c.repeat ?? NONE,
                })}
                <span className="muted"> · {duration(c.elapsed_s)}</span>
                {c.phase && <span className="phase">{c.phase}</span>}
              </p>
              {c.attempts_total ? (
                <p className="note">{t("measure.modelAttempts", { done: c.attempts_done ?? 0, total: c.attempts_total })}</p>
              ) : null}
            </>
          )}
        </section>
        {log}
      </div>
      <section className="panel">
        <div className="panel-head"><List size={16} aria-hidden="true" /><h2>{t("measure.latestAttempts")}</h2>
          {latest.length > 0 && <span className="sub">{t("measure.latestAttemptsSub", { n: latest.length })}</span>}</div>
        {latest.length === 0 ? <p className="muted">{t(status.alive ? "measure.noResults" : "measure.noFinishedAttempts")}</p> : (
          <table className="table">
            <thead>
              <tr>
                <th>{t("measure.col.model")}</th><th>{t("measure.col.taskRepeat")}</th><th>{t("measure.col.harness")}</th>
                <th className="num">{t("measure.col.rounds")}</th><th className="num">{t("measure.col.seconds")}</th>
              </tr>
            </thead>
            <tbody>
              {latest.map((a) => (
                <tr key={`${a.model}|${a.task}|${a.repeat}`}>
                  <td className="mono">{a.model}</td>
                  <td className="mono">{a.task}#{a.repeat}</td>
                  <td><JobTag status={a.status} /></td>
                  <td className="num">{a.rounds ?? NONE}</td>
                  <td className="num">{num(a.seconds)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        <p className="note">{t("measure.attemptsNote")}</p>
      </section>
    </div>
  );
}
