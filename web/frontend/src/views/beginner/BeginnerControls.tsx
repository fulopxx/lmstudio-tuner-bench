// The beginner column of architecture section 11.9 (WEB-145): one sentence for the state of a run and only the
// beginner's actions; a run a beginner does not start is shown in advanced mode, with a switch to it.
import { useNavigate } from "react-router";
import { useI18n } from "../../i18n/i18n";
import { useMode } from "../../mode";
import type { Target } from "../control/actions";
import { RunControls } from "../control/RunControls";
import { beginnerOf } from "./beginner";

export function BeginnerControls({ target, onDone, reason, percent }: {
  target: Target; onDone?: () => void;
  /** the reason the core gives for a pause or an abort */
  reason?: string | null;
  /** the percentage of a running sweep */
  percent?: number | null;
}) {
  const { t } = useI18n();
  const { setMode } = useMode();
  const navigate = useNavigate();
  const view = beginnerOf(target);
  const advanced = view.text === "beginner.state.advancedOnly";
  return (
    <div className="beginner-control">
      <p className="lead" role="status">
        {t(view.text, { pct: percent === null || percent === undefined ? "–" : Math.round(percent) })}
        {view.reason && reason ? <span className="muted"> · {reason}</span> : null}
      </p>
      {advanced ? (
        <button type="button" className="btn small" onClick={() => { setMode("advanced"); navigate(`/runs/${target.run}`); }}>
          {t("beginner.toAdvanced")}
        </button>
      ) : view.actions.length > 0 && <RunControls target={target} onDone={onDone} compact only={view.actions} />}
    </div>
  );
}
