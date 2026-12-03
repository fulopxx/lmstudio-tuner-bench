// Run list of the Overview (`bench runs`): newest first, filter by kind and state; runs of unknown state are shown
// by default and a switch hides them (web concept decision Á1). No delete (C11, separate decision).
import { ChevronRight, List } from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router";
import type { ApiError } from "../../api/client";
import type { Kind, RunRow, RunState } from "../../api/types";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { StateTag, stateLabelKey } from "../../components/StateTag";
import { useI18n } from "../../i18n/i18n";

const KINDS: readonly Kind[] = ["sweep", "agent", "sequence"];
/** WEB-58: above this many rows the list scrolls inside its panel; the height is set in components.css (.scroll.rows) */
export const RUN_LIST_ROWS = 15;

/** "2026-12-03T06:58:27" -> "12-03 06:58" */
export function shortTime(iso: string | null): string {
  return iso && iso.length >= 16 ? `${iso.slice(5, 10)} ${iso.slice(11, 16)}` : "–";
}

export function visibleRuns(runs: RunRow[], kind: Kind | "all", state: RunState | "all", showUnknown: boolean): RunRow[] {
  return [...runs]
    .reverse()
    .filter((r) => kind === "all" || r.kind === kind)
    .filter((r) => state === "all" || r.state === state)
    .filter((r) => showUnknown || r.state !== "unknown");
}

export function RunList({ runs, error }: { runs: RunRow[] | null; error: ApiError | null }) {
  const { t } = useI18n();
  const [kind, setKind] = useState<Kind | "all">("all");
  const [state, setState] = useState<RunState | "all">("all");
  const [showUnknown, setShowUnknown] = useState(true);
  const states = useMemo(() => [...new Set((runs ?? []).map((r) => r.state))].sort(), [runs]);
  const rows = runs ? visibleRuns(runs, kind, state, showUnknown) : [];

  return (
    <section className="panel">
      <div className="panel-head">
        <List size={16} aria-hidden="true" />
        <h2>{t("overview.runs")}</h2>
        <div className="actions">
          <label className="field">
            <span className="unit">{t("overview.kind")}</span>
            <select className="select" value={kind} onChange={(e) => setKind(e.target.value as Kind | "all")}>
              <option value="all">{t("overview.all")}</option>
              {KINDS.map((k) => <option key={k} value={k}>{k}</option>)}
            </select>
          </label>
          <label className="field">
            <span className="unit">{t("overview.state")}</span>
            <select className="select" value={state} onChange={(e) => setState(e.target.value as RunState | "all")}>
              <option value="all">{t("overview.all")}</option>
              {states.map((s) => <option key={s} value={s}>{t(stateLabelKey(s))}</option>)}
            </select>
          </label>
          <label className="check">
            <input type="checkbox" checked={showUnknown} onChange={(e) => setShowUnknown(e.target.checked)} />
            {t("overview.showUnknown")}
          </label>
        </div>
      </div>
      {error && <ApiErrorNote error={error} />}
      {runs && !error && (
        <div
          className={rows.length > RUN_LIST_ROWS ? "scroll rows" : undefined}
          role={rows.length > RUN_LIST_ROWS ? "region" : undefined}
          aria-label={rows.length > RUN_LIST_ROWS ? t("overview.runsScroll", { n: rows.length }) : undefined}
          tabIndex={rows.length > RUN_LIST_ROWS ? 0 : undefined}
        >
        <table className="table">
          <thead>
            <tr>
              <th>{t("overview.col.run")}</th>
              <th>{t("overview.col.kind")}</th>
              <th>{t("overview.col.state")}</th>
              <th className="num">{t("overview.col.progress")}</th>
              <th>{t("overview.col.started")}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.run}>
                <td className="mono">
                  <Link className="open" to={`/runs/${r.run}`}>{r.run}<ChevronRight size={14} aria-hidden="true" /></Link>
                </td>
                <td>
                  {r.kind}
                  {r.parent && <span className="muted"> · {t("overview.partOf", { run: r.parent })}</span>}
                </td>
                <td><StateTag state={r.state} /></td>
                <td className="num">{r.total ? `${r.done} / ${r.total}` : r.done ? String(r.done) : "–"}</td>
                <td>{shortTime(r.started)}</td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={5} className="muted">{t("overview.noRuns")}</td></tr>
            )}
          </tbody>
        </table>
        </div>
      )}
      <p className="note">{t("overview.runsNote")}</p>
    </section>
  );
}
