// State tag (T5): colour, dot and text, never colour alone. "gone" is shown as interrupted (web concept 8.2).
import type { RunState } from "../api/types";
import { useI18n, type TextKey } from "../i18n/i18n";

const STYLE: Record<RunState, string> = {
  starting: "run", running: "run", paused: "pause", stopped: "stop", done: "done", aborted: "fail", gone: "fail",
  closed: "closed", unknown: "stop",
};

export function stateLabelKey(state: RunState): TextKey {
  return `state.${state}` as TextKey;
}

export function StateTag({ state }: { state: RunState | "?" | undefined }) {
  const { t } = useI18n();
  const s: RunState = state && state !== "?" && state in STYLE ? state : "unknown";
  return <span className={`tag ${STYLE[s]}`}>{t(stateLabelKey(s))}</span>;
}
