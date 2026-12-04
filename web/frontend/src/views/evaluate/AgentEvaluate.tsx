// The Evaluate view of an agent run: `bench agent report` judges every attempt in the core (FA-43); the page shows its
// numbers as they are. Per model the pass rate with its 95 % Wilson interval (WEB-77), the failure categories as a heat
// table with the count in every cell (WEB-78) and the failures, filtered by model and category (WEB-79). One run at a
// time (owner decision D-E5-4). A failure opens the attempt detail with the shown list, for its previous and next
// attempt; the filters live in the address, so "Back to the list" returns to the same filtered list (WEB-86).
import { Grid3x3, ListX, Users } from "lucide-react";
import { Link, useSearchParams } from "react-router";
import { getDoc } from "../../api/client";
import type { AgentModel, AgentReportDoc } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { NONE, num } from "../../format";
import { useI18n } from "../../i18n/i18n";
import { attemptPath, type AttemptNav } from "../attempt/AttemptView";

const pct = (v: number | null | undefined) => (v === null || v === undefined ? NONE : `${Math.round(100 * v)} %`);

/** The categories of all models, most frequent first: the columns of the heat table. */
export function categoryColumns(models: Record<string, AgentModel>): string[] {
  const total: Record<string, number> = {};
  for (const m of Object.values(models)) {
    for (const [c, n] of Object.entries(m.categories)) total[c] = (total[c] ?? 0) + n;
  }
  return Object.keys(total).sort((a, b) => total[b] - total[a] || a.localeCompare(b));
}

/** The step of the heat scale of a count: 0 for none, 1 to 4 on a logarithmic scale up to the largest count, so that
 *  one category with very many failures (format_invalid of a model whose tool calls fail) does not wash out the rest. */
export function heatStep(count: number, max: number): number {
  if (count <= 0 || max <= 0) return 0;
  return Math.min(4, Math.max(1, Math.ceil((4 * Math.log1p(count)) / Math.log1p(max))));
}

/** The pass rate on a 0 to 100 % track: the Wilson interval as a range, the rate as a point (numbers beside it). */
function Interval({ rate, wilson, label }: { rate: number | null; wilson: [number, number] | null; label: string }) {
  if (rate === null) return <>{NONE}</>;
  return (
    <span className="interval" role="img" aria-label={label}>
      <span className="track">
        {wilson && <span className="range" style={{ left: `${100 * wilson[0]}%`, width: `${100 * (wilson[1] - wilson[0])}%` }} />}
        <span className="point" style={{ left: `${100 * rate}%` }} />
      </span>
    </span>
  );
}

export function AgentEvaluate({ run, refresh }: { run: string; refresh: number }) {
  const { t } = useI18n();
  const doc = usePoll(() => getDoc<AgentReportDoc>(`/agent-runs/${run}/report`), null, `${run}:${refresh}`);
  const [search, setSearch] = useSearchParams();
  const model = search.get("model") ?? "";
  const category = search.get("category") ?? "";
  const setFilter = (next: { model?: string; category?: string }) => {
    const p = new URLSearchParams(search);
    for (const [k, v] of Object.entries(next)) if (v) p.set(k, v); else p.delete(k);
    setSearch(p, { replace: true });
  };
  const setModel = (m: string) => setFilter({ model: m });
  const setCategory = (c: string) => setFilter({ category: c });
  const models = doc.data?.data.models ?? {};
  const names = Object.keys(models);
  const columns = categoryColumns(models);
  const max = Math.max(0, ...names.flatMap((m) => Object.values(models[m].categories)));
  const failures = names
    .filter((m) => !model || m === model)
    .flatMap((m) => models[m].failures.map((f) => ({ model: m, ...f })))
    .filter((f) => !category || f.category === category);
  const nav: AttemptNav = {
    list: failures.map((f) => ({ model: f.model, attempt: `${f.task}-${f.attempt}` })),
    back: `/runs/${run}/evaluate${search.size ? `?${search}` : ""}`,
  };
  const mitigations = Object.assign({}, ...names.map((m) => models[m].mitigations)) as Record<string, string>;

  return (
    <div className="stack">
      {doc.error && <ApiErrorNote error={doc.error} />}
      {doc.data && names.length === 0 && <p className="muted">{t("agentEval.noModels")}</p>}
      {names.length > 0 && (
        <>
          <section className="panel">
            <div className="panel-head">
              <Users size={16} aria-hidden="true" /><h2>{t("agentEval.models")}</h2>
              <span className="sub">{t("agentEval.modelsSub")}</span>
            </div>
            <div className="scroll">
              <table className="table">
                <thead>
                  <tr>
                    <th>{t("measure.col.model")}</th><th className="num">{t("agentEval.col.passRate")}</th>
                    <th>{t("agentEval.col.interval")}</th><th className="num">{t("agentEval.col.passed")}</th>
                    <th className="num">{t("agentEval.col.passHatK")}</th><th className="num">{t("agentEval.col.silent")}</th>
                    <th className="num">{t("agentEval.col.infra")}</th><th className="num">{t("agentEval.col.rounds")}</th>
                    <th className="num">{t("agentEval.col.seconds")}</th><th className="num">{t("agentEval.col.chain")}</th>
                  </tr>
                </thead>
                <tbody>
                  {names.map((name) => {
                    const m = models[name];
                    const lo = m.wilson95 ? pct(m.wilson95[0]) : NONE;
                    const hi = m.wilson95 ? pct(m.wilson95[1]) : NONE;
                    return (
                      <tr key={name}>
                        <td className="mono">{name}</td>
                        <td className="num">{pct(m.pass_rate)}</td>
                        <td className="nowrap">
                          <Interval rate={m.pass_rate} wilson={m.wilson95}
                            label={t("agentEval.intervalLabel", { rate: pct(m.pass_rate), lo, hi })} />
                          <span className="muted small"> {lo} – {hi}</span>
                        </td>
                        <td className="num">{m.passed} / {m.attempts}</td>
                        <td className="num" title={t("agentEval.passHatKTitle", { k: m.k })}>{pct(m.pass_hat_k)}</td>
                        <td className="num">{m.silent}</td>
                        <td className="num">{m.infra}</td>
                        <td className="num">{num(m.median_rounds)}</td>
                        <td className="num">{num(m.median_seconds)}</td>
                        <td className="num">{m.longest_reliable_chain?.length ?? NONE}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <p className="note">{t("agentEval.modelsNote")}</p>
            {names.flatMap((n) => models[n].notes.map((note) => (
              <p key={`${n}:${note}`} className="flag warn"><span className="mono">{n}</span> {note}</p>
            )))}
          </section>

          <section className="panel">
            <div className="panel-head">
              <Grid3x3 size={16} aria-hidden="true" /><h2>{t("agentEval.categories")}</h2>
              <span className="sub">{t("agentEval.categoriesSub")}</span>
            </div>
            {columns.length === 0 ? <p className="muted">{t("agentEval.noFailures")}</p> : (
              <div className="scroll">
                <table className="table heat">
                  <thead>
                    <tr>
                      <th>{t("measure.col.model")}</th>
                      {columns.map((c) => <th key={c} className="num mono" title={mitigations[c]}>{c}</th>)}
                    </tr>
                  </thead>
                  <tbody>
                    {names.map((name) => (
                      <tr key={name}>
                        <td className="mono">{name}</td>
                        {columns.map((c) => {
                          const n = models[name].categories[c] ?? 0;
                          return (
                            <td key={c} className={`num h${heatStep(n, max)}`}>
                              <button type="button" className="cell" disabled={n === 0}
                                onClick={() => setFilter({ model: name, category: c })}
                                aria-label={t("agentEval.cellLabel", { model: name, category: c, n })}>
                                {n}
                              </button>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <p className="note">{t("agentEval.categoriesNote")}</p>
          </section>

          <section className="panel">
            <div className="panel-head">
              <ListX size={16} aria-hidden="true" /><h2>{t("agentEval.failures")}</h2>
              <span className="sub">{t("agentEval.failuresSub", { n: failures.length })}</span>
            </div>
            <div className="btn-row">
              <label className="field">
                {t("measure.col.model")}
                <select className="select" value={model} onChange={(e) => setModel(e.target.value)}>
                  <option value="">{t("agentEval.all")}</option>
                  {names.map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </label>
              <label className="field">
                {t("agentEval.col.category")}
                <select className="select" value={category} onChange={(e) => setCategory(e.target.value)}>
                  <option value="">{t("agentEval.all")}</option>
                  {columns.map((c) => <option key={c} value={c}>{c}</option>)}
                </select>
              </label>
            </div>
            {category && mitigations[category] && (
              <p className="note">{t("agentEval.mitigation", { text: mitigations[category] })}</p>
            )}
            {failures.length === 0 ? <p className="muted">{t("agentEval.noFailures")}</p> : (
              <div className="scroll">
                <table className="table">
                  <thead>
                    <tr>
                      <th>{t("measure.col.model")}</th><th>{t("measure.col.taskRepeat")}</th>
                      <th>{t("agentEval.col.category")}</th><th>{t("agentEval.col.silent")}</th>
                      <th>{t("agentEval.col.rule")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {failures.map((f) => (
                      <tr key={`${f.model}/${f.task}#${f.attempt}`}>
                        <td className="mono">{f.model}</td>
                        <td className="mono">
                          <Link to={attemptPath(run, { model: f.model, attempt: `${f.task}-${f.attempt}` })} state={nav}
                            aria-label={t("agentEval.openAttempt", { attempt: `${f.task}#${f.attempt}` })}>
                            {f.task}#{f.attempt}
                          </Link>
                        </td>
                        <td className="mono">{f.subcode && f.subcode.includes("/") ? f.subcode : f.subcode ? `${f.category}/${f.subcode}` : f.category}</td>
                        <td>{f.silent ? t("agentEval.silentYes") : NONE}</td>
                        <td className="mono">{f.rule ?? NONE}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
