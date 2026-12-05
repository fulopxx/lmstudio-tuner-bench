// Machine in short: the summary of `bench check`, refreshed on request only and not while a run is active, because
// the check samples the GPU (web concept, Overview).
import { ChevronRight, RefreshCw, TriangleAlert } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { ApiError, getDoc } from "../../api/client";
import type { CheckDoc, Finding } from "../../api/types";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { useI18n } from "../../i18n/i18n";

/** The failed checks, then the warnings, each with the core's own text; the full list is in the Machine view (WEB-92),
 *  linked from the panel (WEB-99).
 *  A deviation from the visual reference, which shows the counts only (requirements section 12). */
export function problems(check: CheckDoc): Finding[] {
  return [...check.findings.filter((f) => f.level === "fail"), ...check.findings.filter((f) => f.level === "warn")];
}

export function MachineShort({ runActive }: { runActive: boolean }) {
  const { t } = useI18n();
  const [check, setCheck] = useState<CheckDoc | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);

  const run = async () => {
    setBusy(true);
    try {
      setCheck(await getDoc<CheckDoc>("/machine/check"));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(String(e), "/machine/check", null, "network"));
    } finally {
      setBusy(false);
    }
  };

  const count = (level: string) => check?.findings.filter((f) => f.level === level).length ?? 0;
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>{t("overview.machine")}</h2>
        <div className="actions">
          <Link className="btn small" to="/machine">{t("overview.machineDetails")} <ChevronRight size={14} aria-hidden="true" /></Link>
          <button type="button" className="btn small" onClick={run} disabled={busy || runActive}>
            <RefreshCw size={14} aria-hidden="true" /> {t(busy ? "overview.checking" : "overview.check")}
          </button>
        </div>
      </div>
      {error && <ApiErrorNote error={error} />}
      {check && !error && (
        <>
          <p className="lead">
            {count("fail") > 0 && <span className="tag fail">{t("overview.fails", { n: count("fail") })}</span>}
            {count("warn") > 0 && (
              <span className="tag pause"><TriangleAlert size={12} aria-hidden="true" /> {t("overview.warnings", { n: count("warn") })}</span>
            )}
            <span className="tag done">{t("overview.oks", { n: count("ok") })}</span>
          </p>
          <p>{t(check.ready ? "overview.ready" : "overview.notReady")}</p>
          {problems(check).length > 0 && (
            <ul className="findings" aria-label={t("overview.problems")}>
              {problems(check).map((f) => (
                <li key={f.check} className={f.level}>
                  <span className="mono">{f.check}</span> {f.detail}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
      <p className="note">
        {runActive ? t("overview.checkWhileRun") : <>{t("overview.checkNote")} <code>bench check</code></>}
      </p>
    </section>
  );
}
