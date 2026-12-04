// Measure view of a sweep, read only: progress with the current job and its phase, the job list and the latest
// results. `bench status --jobs` gives only the status of each job, so the decode speed and VRAM of the last six jobs
// come from `last_results` in a second table (requirements section 12, deviations from the visual reference).
import { Activity, Gauge, List } from "lucide-react";
import type { ReactNode } from "react";
import { getDoc } from "../../api/client";
import type { StatusDoc } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { duration, NONE, num } from "../../format";
import { useI18n } from "../../i18n/i18n";
import { JobTag } from "./JobTag";

export function SweepMeasure({ status, log }: { status: StatusDoc; log: ReactNode }) {
  const { t } = useI18n();
  const run = status.run ?? "";
  // the job list again only when a job has finished or the state has changed
  const jobs = usePoll(() => getDoc<StatusDoc>(`/runs/${run}/status`, { jobs: true }), null,
    `${run}:${status.finished_jobs ?? ""}:${status.state ?? ""}:${status.current?.n ?? ""}`);
  const total = status.total ?? 0;
  const done = status.finished_jobs ?? 0;
  const pct = total ? Math.round((100 * done) / total) : null;
  const c = status.alive ? status.current : null;
  const latest = [...(status.last_results ?? [])].reverse();

  return (
    <div className="cols c-1-1">
      <div className="stack">
        <section className="panel">
          <div className="panel-head"><Activity size={16} aria-hidden="true" /><h2>{t("measure.progress")}</h2></div>
          <p className="lead">
            {pct !== null && <span className="big">{pct}<small> %</small></span>}
            <span className="muted">
              {total ? t("overview.jobs", { done, total }) : t("measure.noJobList")}
              {status.failed ? ` · ${t("measure.failed", { n: status.failed })}` : ""}
              {status.alive && status.remaining_s ? ` · ${t("measure.left", { time: duration(status.remaining_s) })}` : ""}
            </span>
          </p>
          {pct !== null && (
            <div className="progress" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100}>
              <div style={{ width: `${pct}%` }} />
            </div>
          )}
          {c && (
            <p className="current">
              <span className="mono">#{c.n} {c.model} / {c.config}</span>
              <span className="muted"> · {duration(c.elapsed_s)}</span>
              {c.phase && <span className="phase">{c.phase}</span>}
            </p>
          )}
        </section>
        {log}
      </div>
      <div className="stack">
        <section className="panel">
          <div className="panel-head"><List size={16} aria-hidden="true" /><h2>{t("measure.jobs")}</h2></div>
          {jobs.error && <ApiErrorNote error={jobs.error} />}
          {jobs.data?.jobs?.length === 0 && <p className="muted">{t("measure.noJobList")}</p>}
          {!!jobs.data?.jobs?.length && (
            <div className="scroll">
              <table className="table">
                <thead>
                  <tr><th className="num">#</th><th>{t("measure.col.state")}</th><th>{t("measure.col.modelConfig")}</th></tr>
                </thead>
                <tbody>
                  {jobs.data.jobs.map((j) => {
                    const running = !!c && c.n === j.n && !j.status;
                    return (
                      <tr key={j.n} aria-current={running ? "true" : undefined}>
                        <td className="num">{j.n}</td>
                        <td><JobTag status={running ? "running" : j.status} /></td>
                        <td className="mono">{j.model} / {j.config}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
        <section className="panel">
          <div className="panel-head">
            <Gauge size={16} aria-hidden="true" /><h2>{t("measure.latest")}</h2>
            <span className="sub">{t("measure.latestSub")}</span>
          </div>
          {latest.length === 0 ? <p className="muted">{t(status.alive ? "measure.noResults" : "measure.noFinishedJobs")}</p> : (
            <table className="table">
              <thead>
                <tr>
                  <th>{t("measure.col.modelConfig")}</th><th>{t("measure.col.state")}</th>
                  <th className="num">{t("measure.col.decode")}</th><th className="num">{t("measure.col.vram")}</th>
                </tr>
              </thead>
              <tbody>
                {latest.map((r) => (
                  <tr key={r.job_id}>
                    <td className="mono">{r.model} / {r.config}</td>
                    <td><JobTag status={r.status} /></td>
                    <td className="num">{num(r.decode_tok_s)}</td>
                    <td className="num">
                      {r.vram_delta_mib ?? NONE}
                      {r.near_vram_limit && <span title={t("measure.nearLimit")} aria-label={t("measure.nearLimit")}> ▲</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </div>
  );
}
