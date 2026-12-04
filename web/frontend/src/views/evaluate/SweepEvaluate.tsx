// The Evaluate view of a sweep: `bench evaluate` ranks the configurations of each model by the estimated seconds of a
// request of in_tokens + out_tokens (WEB-67) and recommends one per model and context length (WEB-68). The weighting
// is passed to the command line as it is; the page computes nothing of its own. Jobs that did not finish "ok" are
// named above the tables, because the ranking leaves them out (WEB-69).
import { Scale, TriangleAlert, Trophy } from "lucide-react";
import { lazy, Suspense, useState, type FormEvent } from "react";
import { getDoc } from "../../api/client";
import type { EvalRow, EvaluateDoc } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { NONE, num } from "../../format";
import { useI18n } from "../../i18n/i18n";
import { JobTag } from "../measure/JobTag";

// ECharts is large: its chunk is loaded only when an Evaluate view shows a chart
const ParetoChart = lazy(() => import("./ParetoChart").then((m) => ({ default: m.ParetoChart })));

export type Weighting = { in_tokens?: number; out_tokens?: number };

/** The jobs of the analysis that did not finish "ok", per model. */
export function failedJobs(analysis: Record<string, EvalRow[]>): { model: string; row: EvalRow }[] {
  return Object.entries(analysis).flatMap(([model, rows]) =>
    rows.filter((r) => r.status !== "ok").map((row) => ({ model, row })));
}

/** A token count typed in: a positive whole number, otherwise null. */
export function tokens(text: string): number | null {
  return /^\d+$/.test(text.trim()) && Number(text) > 0 ? Number(text) : null;
}

function Flags({ flags }: { flags: string[] }) {
  if (!flags.length) return <>{NONE}</>;
  return <>{flags.map((f) => <span key={f} className="tag pause">{f}</span>)}</>;
}

export function SweepEvaluate({ run, refresh }: { run: string; refresh: number }) {
  const { t } = useI18n();
  const [weighting, setWeighting] = useState<Weighting>({});
  const doc = usePoll(() => getDoc<EvaluateDoc>(`/runs/${run}/evaluation`, weighting), null,
    `${run}:${refresh}:${weighting.in_tokens ?? ""}:${weighting.out_tokens ?? ""}`);
  const d = doc.data;
  const [inText, setIn] = useState<string | null>(null);
  const [outText, setOut] = useState<string | null>(null);
  // the fields start from the values the command line used
  const shownIn = inText ?? String(d?.in_tokens ?? "");
  const shownOut = outText ?? String(d?.out_tokens ?? "");
  const inN = tokens(shownIn);
  const outN = tokens(shownOut);

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (inN !== null && outN !== null) setWeighting({ in_tokens: inN, out_tokens: outN });
  };
  const failed = d ? failedJobs(d.analysis) : [];

  return (
    <div className="stack">
      <section className="panel">
        <div className="panel-head"><Scale size={16} aria-hidden="true" /><h2>{t("evaluate.weighting")}</h2></div>
        <form className="btn-row" onSubmit={submit}>
          <label className="field">
            {t("evaluate.inTokens")}
            <input className="input" inputMode="numeric" value={shownIn} onChange={(e) => setIn(e.target.value)}
              aria-invalid={inText !== null && inN === null} />
          </label>
          <label className="field">
            {t("evaluate.outTokens")}
            <input className="input" inputMode="numeric" value={shownOut} onChange={(e) => setOut(e.target.value)}
              aria-invalid={outText !== null && outN === null} />
          </label>
          <button type="submit" className="btn small" disabled={inN === null || outN === null}>{t("evaluate.recalculate")}</button>
        </form>
        <p className="note">{t("evaluate.weightingNote")}</p>
      </section>

      {doc.error && <ApiErrorNote error={doc.error} />}
      {d && failed.length > 0 && (
        <div className="flag warn" role="status">
          <TriangleAlert size={16} aria-hidden="true" />
          <span>{t("evaluate.failedJobs", { n: failed.length })}</span>
          {failed.map(({ model, row }) => (
            <span key={`${model}/${row.config}`} className="mono">{model} / {row.config} <JobTag status={row.status} /></span>
          ))}
        </div>
      )}

      {d && (
        <section className="panel">
          <div className="panel-head">
            <Trophy size={16} aria-hidden="true" /><h2>{t("evaluate.recommendations")}</h2>
            <span className="sub">{t("evaluate.recommendationsSub", { in: d.in_tokens, out: d.out_tokens })}</span>
          </div>
          {d.recommendations.length === 0 ? <p className="muted">{t("evaluate.noRecommendations")}</p> : (
            <div className="scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>{t("measure.col.model")}</th><th className="num">{t("evaluate.col.ctx")}</th>
                    <th>{t("evaluate.col.config")}</th><th>{t("evaluate.col.kv")}</th><th className="num">{t("evaluate.col.offload")}</th>
                    <th className="num">{t("measure.col.decode")}</th><th className="num">{t("evaluate.col.est")}</th>
                    <th>{t("evaluate.col.flags")}</th><th>{t("evaluate.col.alternative")}</th>
                  </tr>
                </thead>
                <tbody>
                  {d.recommendations.map((r) => (
                    <tr key={`${r.model}/${r.ctx}`}>
                      <td className="mono">{r.model}</td>
                      <td className="num">{r.ctx ?? NONE}</td>
                      <td className="mono">{r.config}</td>
                      <td className="mono">{r.kv ?? NONE}</td>
                      <td className="num">{r.offload ?? NONE}</td>
                      <td className="num">{num(r.decode)}</td>
                      <td className="num">{num(r.est_s)}</td>
                      <td><Flags flags={r.flags} /></td>
                      <td className="mono">{r.alternative || NONE}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="note">{t("evaluate.flagsNote")}</p>
        </section>
      )}

      {d && <Suspense fallback={null}><ParetoChart analysis={d.analysis} first={d.recommendations[0]?.model} /></Suspense>}

      {d && Object.keys(d.analysis).length > 0 && (
        <section className="panel">
          <div className="panel-head"><h2>{t("evaluate.detail")}</h2><span className="sub">{t("evaluate.detailSub")}</span></div>
          {Object.entries(d.analysis).map(([model, rows]) => (
            <details key={model} className="detail">
              <summary><span className="mono">{model}</span> <span className="muted">· {t("evaluate.configs", { n: rows.length })}</span></summary>
              <table className="table">
                <thead>
                  <tr>
                    <th>{t("evaluate.col.config")}</th><th>{t("measure.col.state")}</th>
                    <th className="num">{t("evaluate.col.ctx")}</th><th>{t("evaluate.col.kv")}</th><th className="num">{t("evaluate.col.offload")}</th>
                    <th className="num">{t("evaluate.col.batch")}</th><th className="num">{t("evaluate.col.prompt")}</th>
                    <th className="num">{t("measure.col.decode")}</th><th className="num">{t("evaluate.col.vramPeak")}</th>
                    <th className="num">{t("evaluate.col.est")}</th><th>{t("evaluate.col.flags")}</th>
                    <th>{t("evaluate.col.pareto")}</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.config}>
                      <td className="mono">{r.config}</td>
                      <td><JobTag status={r.status} /></td>
                      <td className="num">{r.ctx ?? NONE}</td>
                      <td className="mono">{r.kv ?? NONE}</td>
                      <td className="num">{r.offload ?? NONE}</td>
                      <td className="num">{r.batch ?? NONE}</td>
                      <td className="num">{num(r.prompt)}</td>
                      <td className="num">{num(r.decode)}</td>
                      <td className="num">{r.vram_peak ?? NONE}</td>
                      <td className="num">{num(r.est_s)}</td>
                      <td><Flags flags={r.flags} /></td>
                      <td>{r.pareto ? t("evaluate.onFront") : NONE}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          ))}
        </section>
      )}
    </div>
  );
}
