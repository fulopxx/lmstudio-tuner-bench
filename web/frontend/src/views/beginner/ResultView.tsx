// The result of a beginner sweep (`/runs/:run/result`, web concept K3; WEB-146, WEB-147, WEB-151): one card per model
// in alphabetical order, without ranking (K2), with the recommendation of `bench evaluate` per context length and
// how to set it in LM Studio (the `setup` rows of the core, IF-67 to IF-71; nothing is written into LM Studio, K1).
// "Details" switches to advanced mode and opens the Evaluate view of the same run.
import { ChartColumn, ChevronRight, Plus, TriangleAlert } from "lucide-react";
import { Link, Navigate, useNavigate, useParams } from "react-router";
import { getDoc } from "../../api/client";
import type { EvaluateDoc, Recommendation, SetupRow } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { useI18n, type Lang } from "../../i18n/i18n";
import { useMode } from "../../mode";
import { cardsOf, flagKey, type Card } from "./beginner";
import { modeTarget } from "./modeRoute";

/** The value of a setup row as the beginner sets it: on and off for a switch, "not set" for none. */
export function setupValue(v: unknown, t: (key: "beginner.on" | "beginner.off" | "beginner.notSet") => string): string {
  if (v === true) return t("beginner.on");
  if (v === false) return t("beginner.off");
  if (v === null || v === undefined) return t("beginner.notSet");
  return String(v);
}

function Setup({ rows, lang }: { rows: SetupRow[]; lang: Lang }) {
  const { t } = useI18n();
  return (
    <details className="detail setup">
      <summary>{t("beginner.howTo")}</summary>
      <p className="note">{t("beginner.howToPath")}</p>
      <table className="table">
        <thead><tr><th>{t("beginner.col.setting")}</th><th>{t("beginner.col.value")}</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.key}>
              <td>
                {r.label ? <strong>{r.label}</strong> : <span className="muted">{t("beginner.noLabel", { key: r.key })}</span>}
                {lang === "hu" && <span className="note"> · {r.label_hu}</span>}
              </td>
              <td className="mono">{setupValue(r.value, t)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="note">{t("beginner.nothingWritten")}</p>
    </details>
  );
}

function RecommendationRow({ r }: { r: Recommendation }) {
  const { t, lang } = useI18n();
  return (
    <li className="result-row">
      <p>
        {t("beginner.recommended", { ctx: r.ctx ?? "–", s: r.est_s ?? "–", config: r.config })}
      </p>
      {r.flags.map((f) => {
        const key = flagKey(f);
        return (
          <p key={f} className="note warn-note">
            <TriangleAlert size={14} aria-hidden="true" /> {key ? t(key) : f}
          </p>
        );
      })}
      {r.alternative && <p className="note">{t("beginner.alternative", { config: r.alternative })}</p>}
      {r.setup?.length ? <Setup rows={r.setup} lang={lang} /> : null}
    </li>
  );
}

function ResultCard({ card }: { card: Card }) {
  const { t } = useI18n();
  const none = !card.recommendations.length;
  return (
    <section className={`panel result-card${none ? " none" : ""}`} aria-label={card.model}>
      <div className="panel-head"><h2 className="mono">{card.model}</h2></div>
      {none ? <p>{t("beginner.notMeasured")}</p> : (
        <ul className="result-rows">
          {card.recommendations.map((r) => <RecommendationRow key={`${r.ctx}/${r.config}`} r={r} />)}
        </ul>
      )}
    </section>
  );
}

export function ResultView() {
  const { t } = useI18n();
  const { mode, setMode } = useMode();
  const navigate = useNavigate();
  const { run = "" } = useParams();
  const doc = usePoll(() => getDoc<EvaluateDoc>(`/runs/${run}/evaluation`), null, run);
  const to = modeTarget("result", mode, run); // WEB-156: the advanced user sees the Evaluate view
  const d = doc.data;
  const cards = d ? cardsOf(d) : [];
  const found = cards.filter((c) => c.recommendations.length).length;
  const details = () => { setMode("advanced"); navigate(`/runs/${run}/evaluate`); }; // WEB-147
  if (to) return <Navigate to={to} replace />;

  return (
    <>
      <StepBar active={["evaluate", "export"]} done={["machine", "models", "plan", "measure"]} links={{ measure: `/runs/${run}/measure` }} />
      <main className="page">
        <PageHead title={t("beginner.result.title")} subtitle={t("beginner.result.subtitle")} />
        {doc.error && <ApiErrorNote error={doc.error} />}
        {d && (
          <>
            <p className="lead">{t("beginner.found", { found, n: cards.length })}</p>
            <p className="note">{t("beginner.resultNote", { in: d.in_tokens, out: d.out_tokens })}</p>
            <div className="cards">
              {cards.map((c) => <ResultCard key={c.model} card={c} />)}
            </div>
          </>
        )}
        <div className="btn-row end">
          <button type="button" className="btn" onClick={details}>
            <ChartColumn size={14} aria-hidden="true" /> {t("beginner.details")} <ChevronRight size={14} aria-hidden="true" />
          </button>
          <Link className="btn primary" to="/"><Plus size={14} aria-hidden="true" /> {t("overview.newMeasurement")}</Link>
        </div>
      </main>
    </>
  );
}
