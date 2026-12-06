// The parts of the Plan step: the model checklist, the option fields of `bench commands --json` and the plan of the
// dry-run. The option names come from the texts of the interface; the descriptions and defaults are the core's own,
// in English in both languages (decision D5 of step F2).
import { Check, TriangleAlert, X } from "lucide-react";
import { useState } from "react";
import type { AgentPlan, Kind, ModelRow, PlanDoc, SequencePlanDoc, SweepPlan } from "../../api/types";
import { duration, NONE } from "../../format";
import { TEXTS, useI18n, type TextKey } from "../../i18n/i18n";
import { defaultText, isNumber, valueDefault, type Field } from "./plan";

/** The facts of a model a choice depends on: parameters, quantization and size on disk (GB, as the Models view). */
export function modelFacts(m: ModelRow): string {
  const size = typeof m.size_bytes === "number" ? `${(m.size_bytes / 1e9).toFixed(1)} GB` : null;
  return [m.params, m.quantization, size].filter(Boolean).join(" · ");
}

/** WEB-124: the models of `bench models list` as a checklist with a search by name. The chosen models are shown as
 *  tags above the list, each with a control that removes it, and their rows stay ticked and marked in the list
 *  (owner, 2026-12-06: the search only narrows the list, it chooses nothing). */
export function ModelPick({ label, models, chosen, onChange, empty, note }: {
  label: string; models: ModelRow[] | null; chosen: string[]; onChange: (models: string[]) => void;
  /** what no chosen model means */
  empty: string; note?: string;
}) {
  const { t } = useI18n();
  const [search, setSearch] = useState("");
  const shown = (models ?? []).filter((m) => m.key.toLowerCase().includes(search.trim().toLowerCase()));
  const toggle = (key: string, on: boolean) => onChange(on ? [...chosen, key] : chosen.filter((k) => k !== key));
  return (
    <fieldset className="plan-models">
      <legend>{label}</legend>
      <div className="btn-row chosen-models" role="status">
        {chosen.length ? (
          <>
            <span className="note">{t("plan.chosen", { n: chosen.length })}</span>
            {chosen.map((key) => (
              <span key={key} className="tag chosen">
                <Check size={12} aria-hidden="true" /><span className="mono">{key}</span>
                <button type="button" className="tag-x" aria-label={t("plan.models.remove", { key })}
                  onClick={() => toggle(key, false)}>
                  <X size={12} aria-hidden="true" />
                </button>
              </span>
            ))}
            <button type="button" className="btn small" onClick={() => onChange([])}>{t("plan.clear")}</button>
          </>
        ) : <span className="note">{empty}</span>}
      </div>
      {note && <p className="note">{note}</p>}
      <div className="btn-row">
        <input className="input search" type="search" value={search} aria-label={t("plan.search")}
          placeholder={t("plan.search")} onChange={(e) => setSearch(e.target.value)} />
        <span className="note">{t("plan.models.searchNote")}</span>
      </div>
      <div className="plan-checks scroll model-box">
        {shown.map((m) => {
          const on = chosen.includes(m.key);
          return (
            <label key={m.key} className={`check${on ? " on" : ""}`}>
              <input type="checkbox" checked={on} onChange={(e) => toggle(m.key, e.target.checked)} />
              <span className="mono">{m.key}</span>
              <span className="muted">{modelFacts(m)}</span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

/** The name of an option: the interface's own text where it has one, else the option as the command line spells it. */
function nameOf(field: Field, t: (key: TextKey) => string): string {
  const key = `plan.opt.${field.stem}`;
  return key in TEXTS.en ? t(key as TextKey) : field.option.name;
}

/** WEB-42: one field per option; an empty field is the core's default, shown as the placeholder and below. */
export function Fields({ fields, values, invalid, onChange }: {
  fields: Field[]; values: Record<string, string>; invalid: string[]; onChange: (key: string, value: string) => void;
}) {
  const { t } = useI18n();
  if (!fields.length) return null;
  return (
    <div className="plan-fields">
      {fields.map((f) => {
        const def = defaultText(f.option);
        const bad = invalid.includes(f.key);
        return (
          <div key={f.key} className="plan-field">
            <label className="field stacked">
              <span>{nameOf(f, t)} <code>{f.option.name}</code></span>
              <input className={`input${bad ? " bad" : ""}`} type={isNumber(f.option) ? "number" : "text"}
                step={f.option.type === "float" ? "any" : "1"} min={isNumber(f.option) ? 0 : undefined}
                value={values[f.key] ?? ""} placeholder={valueDefault(f.option)} aria-invalid={bad || undefined}
                onChange={(e) => onChange(f.key, e.target.value)} />
            </label>
            <p className="note">
              {f.option.description}
              {def && <> · {t("plan.default", { value: def })}</>}
            </p>
            {bad && <p className="note bad" role="alert">{t("plan.badValue")}</p>}
          </div>
        );
      })}
    </div>
  );
}

function SweepSummary({ plan }: { plan: SweepPlan }) {
  const { t } = useI18n();
  const models = new Set(plan.jobs.map((j) => j.model)).size;
  return (
    <>
      <p className="lead">{t("plan.sweepSummary", { jobs: plan.jobs.length, models, grid: plan.grid })}</p>
      {plan.warning && (
        <p className="flag warn" role="note"><TriangleAlert size={16} aria-hidden="true" />{plan.warning}</p>
      )}
      <div className="scroll rows">
        <table className="table">
          <thead><tr><th className="num">{t("plan.col.n")}</th><th>{t("plan.col.model")}</th>
            <th>{t("plan.col.config")}</th><th className="num">{t("plan.col.ctx")}</th><th>{t("plan.col.kv")}</th></tr></thead>
          <tbody>
            {plan.jobs.map((j) => (
              <tr key={j.id}>
                <td className="num">{j.n}</td><td className="mono">{j.model}</td><td className="mono">{j.config}</td>
                <td className="num">{String(j.settings.context_length ?? NONE)}</td>
                <td className="mono">{String(j.settings.kv_quant ?? NONE)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

function AgentSummary({ plan }: { plan: AgentPlan }) {
  const { t } = useI18n();
  return (
    <>
      <p className="lead">{t("plan.agentSummary", { attempts: plan.attempts_total, models: plan.models.length,
        tasks: plan.tasks.length, repeats: plan.repeats, set: plan.tasks_file })}</p>
      <table className="table">
        <thead><tr><th>{t("plan.col.model")}</th><th className="num">{t("plan.col.attempts")}</th>
          <th className="num">{t("plan.col.limit")}</th></tr></thead>
        <tbody>
          {plan.models.map((m) => (
            <tr key={m.model}>
              <td className="mono">{m.model}</td><td className="num">{plan.attempts_per_model}</td>
              <td className="num">{duration(m.time_limit_s)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

/** WEB-125: the number of jobs of a sweep, of attempts of an agent run, both for a sequence. */
export function PlanPreview({ kind, doc }: { kind: Kind; doc: PlanDoc }) {
  const { t } = useI18n();
  if (kind === "sequence") {
    const seq = doc as SequencePlanDoc;
    return (
      <>
        <h3>{t("plan.sweepPart")}</h3>
        <SweepSummary plan={seq.sweep} />
        <h3>{t("plan.agentPart")}</h3>
        <AgentSummary plan={seq.agent} />
      </>
    );
  }
  return kind === "sweep" ? <SweepSummary plan={doc as SweepPlan} /> : <AgentSummary plan={doc as AgentPlan} />;
}
