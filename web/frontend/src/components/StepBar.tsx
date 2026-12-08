// Step bar (web concept section 6): six steps in both modes; a finished step gets a tick, the active one the accent,
// and Measure may show its percentage. The beginner calls step 6 "Set up"; a beginner page covers several steps at
// once (wireframes K1 and K3 of the concept: steps 1 to 3, and 5 and 6), so `active` may name more than one.
import { Check } from "lucide-react";
import { Link } from "react-router";
import { useI18n, type TextKey } from "../i18n/i18n";
import { useMode } from "../mode";

export type StepId = "machine" | "models" | "plan" | "measure" | "evaluate" | "export";
export const STEPS: readonly StepId[] = ["machine", "models", "plan", "measure", "evaluate", "export"];

export function StepBar({ active, done = [], percent, links = {} }: {
  active: StepId | readonly StepId[]; done?: readonly StepId[]; percent?: number;
  /** steps that open a view, e.g. Measure and Evaluate of the same run (WEB-66) */
  links?: Partial<Record<StepId, string>>;
}) {
  const { t } = useI18n();
  const { mode } = useMode();
  // WEB-116: in advanced mode the Export step opens the Export view, without a run unless a view gives its own
  const all: Partial<Record<StepId, string>> = mode === "advanced" ? { export: "/export", ...links } : links;
  const name = (step: StepId): string =>
    t(mode === "beginner" && step === "export" ? "steps.setup"
      : mode === "beginner" && step === "evaluate" ? "steps.result" : (`steps.${step}` as TextKey));
  return (
    <ol className="steps" aria-label={t("steps.label")}>
      {STEPS.map((step, i) => {
        const isDone = done.includes(step);
        const isActive = typeof active === "string" ? step === active : active.includes(step);
        const label = name(step);
        return (
          <li
            key={step}
            className={`step${isDone ? " done" : ""}${isActive ? " active" : ""}`}
            aria-current={isActive ? "step" : undefined}
            title={isDone ? t("steps.done", { name: label }) : isActive ? t("steps.current", { name: label }) : undefined}
          >
            <span className="n" aria-hidden="true">{isDone ? <Check size={12} strokeWidth={3} /> : i + 1}</span>
            {all[step] && !isActive ? <Link to={all[step]}>{label}</Link> : <span>{label}</span>}
            {isActive && step === "measure" && percent !== undefined && <span className="pct">{Math.round(percent)} %</span>}
          </li>
        );
      })}
    </ol>
  );
}
