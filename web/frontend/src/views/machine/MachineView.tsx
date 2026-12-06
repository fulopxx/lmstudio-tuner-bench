// The Machine view (`/machine`, web concept H1, step E7): every finding of `bench check` (WEB-92), run when the view
// opens unless a run is active, because the check samples the GPU (WEB-93); the thresholds of the check (WEB-94); the
// environment as far as the command line gives it (WEB-95). Read only: the run gets its thresholds with the Plan step.
import { ChevronRight, Cpu, Gauge, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router";
import { ApiError, getDoc } from "../../api/client";
import type { CheckDoc, Environment, StatusDoc } from "../../api/types";
import { POLL_MS, usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { NONE } from "../../format";
import { useI18n, type TextKey } from "../../i18n/i18n";
import { isActive } from "../overview/ActiveRun";

const LEVEL: Record<string, { cls: string; key: TextKey }> = {
  ok: { cls: "done", key: "machine.level.ok" },
  warn: { cls: "pause", key: "machine.level.warn" },
  fail: { cls: "fail", key: "machine.level.fail" },
};

/** A threshold as typed: a whole number within [min, max], otherwise null. */
export function threshold(text: string, min: number, max = Number.MAX_SAFE_INTEGER): number | null {
  if (!/^\d+$/.test(text.trim())) return null;
  const n = Number(text.trim());
  return n >= min && n <= max ? n : null;
}

type Thresholds = { min_free_mib?: number; max_util?: number };

/** The fields of the environment panel in the order of the wireframe (WEB-118) */
export const ENV_FIELDS: readonly { key: keyof Environment; label: TextKey; mono?: boolean }[] = [
  { key: "gpu", label: "machine.env.gpu" },
  { key: "vram_total_mib", label: "machine.env.vram" },
  { key: "driver", label: "machine.env.driver", mono: true },
  { key: "lmstudio_app", label: "machine.env.lmstudio", mono: true },
  { key: "runtime", label: "machine.runtime", mono: true },
  { key: "sdk", label: "machine.env.sdk", mono: true },
  { key: "harness", label: "machine.env.harness", mono: true },
  { key: "os", label: "machine.env.os", mono: true },
  { key: "python", label: "machine.env.python", mono: true },
  { key: "node", label: "machine.env.node", mono: true },
];

export function MachineView({ pollMs = POLL_MS }: { pollMs?: number }) {
  const { t, lang } = useI18n();
  const status = usePoll(() => getDoc<StatusDoc>("/runs/current"), pollMs);
  const runActive = isActive(status.data);
  const [check, setCheck] = useState<CheckDoc | null>(null);
  const [checkedAt, setCheckedAt] = useState<Date | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [vramText, setVram] = useState<string | null>(null);
  const [utilText, setUtil] = useState<string | null>(null);
  const started = useRef(false);

  const run = useCallback(async (params: Thresholds) => {
    setBusy(true);
    try {
      setCheck(await getDoc<CheckDoc>("/machine/check", params));
      setCheckedAt(new Date());
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(String(e), "/machine/check", null, "network"));
    } finally {
      setBusy(false);
    }
  }, []);

  // WEB-93: one check when the view opens, only once the state says that no run is active
  useEffect(() => {
    if (started.current || !status.data || runActive) return;
    started.current = true;
    void run({});
  }, [status.data, runActive, run]);

  // WEB-94: the fields start from the thresholds the last check used
  const shownVram = vramText ?? String(check?.min_free_mib ?? "");
  const shownUtil = utilText ?? String(check?.max_util ?? "");
  const vram = threshold(shownVram, 1);
  const util = threshold(shownUtil, 0, 100);
  const canCheck = !busy && !runActive && !!status.data;
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (!canCheck || vram === null || util === null) return;
    void run({ min_free_mib: vram, max_util: util });
  };
  const runtime = check?.findings.find((f) => f.check === "runtime");
  const env = check?.environment;

  return (
    <>
      <StepBar active="machine" links={{ models: "/models" }} />
      <main className="page">
        <PageHead title={t("machine.title")} subtitle={t("machine.subtitle")} />
        {status.error && <ApiErrorNote error={status.error} />}
        <div className="cols c-3-2 machine-cols">
          <section className="panel">
            <div className="panel-head">
              <Cpu size={16} aria-hidden="true" />
              <h2>{t("machine.check")}</h2>
              {checkedAt && <span className="sub">{t("machine.last", { time: checkedAt.toLocaleTimeString(lang === "hu" ? "hu-HU" : "en-GB", { hour12: false }) })}</span>}
              <div className="actions">
                <button type="submit" form="thresholds" className="btn small" disabled={!canCheck || vram === null || util === null}>
                  <RefreshCw size={14} aria-hidden="true" /> {t(busy ? "machine.checking" : "machine.recheck")}
                </button>
              </div>
            </div>
            {error && <ApiErrorNote error={error} />}
            {runActive && <p className="flag info" role="status">{t("machine.whileRun")}</p>}
            {check && !error && (
              <>
                <p className="lead">
                  <span className={`tag ${check.ready ? "done" : "fail"}`}>{t(check.ready ? "machine.ready" : "machine.notReady")}</span>
                  <span className="muted">
                    {t("machine.usedThresholds", { vram: check.min_free_mib ?? NONE, util: check.max_util ?? NONE })}
                  </span>
                </p>
                <table className="table">
                  <thead>
                    <tr><th>{t("machine.col.check")}</th><th>{t("machine.col.result")}</th><th>{t("machine.col.detail")}</th></tr>
                  </thead>
                  <tbody>
                    {check.findings.map((f) => {
                      const level = LEVEL[f.level];
                      return (
                        <tr key={f.check}>
                          <td className="mono">{f.check}</td>
                          <td><span className={`tag ${level?.cls ?? "closed"}`}>{level ? t(level.key) : f.level}</span></td>
                          <td>{f.detail}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </>
            )}
          </section>

          <div className="stack">
            <section className="panel">
              <div className="panel-head"><Gauge size={16} aria-hidden="true" /><h2>{t("machine.thresholds")}</h2></div>
              <form id="thresholds" className="thresholds" onSubmit={submit}>
                <label className="field">
                  <span>{t("machine.minFree")}</span>
                  <input className="input" inputMode="numeric" value={shownVram} onChange={(e) => setVram(e.target.value)}
                    aria-invalid={vramText !== null && vram === null} />
                  <span className="unit">{t("unit.mib")}</span>
                </label>
                <label className="field">
                  <span>{t("machine.maxUtil")}</span>
                  <input className="input" inputMode="numeric" value={shownUtil} onChange={(e) => setUtil(e.target.value)}
                    aria-invalid={utilText !== null && util === null} />
                  <span className="unit">%</span>
                </label>
              </form>
              {(vram === null && vramText !== null) || (util === null && utilText !== null)
                ? <p className="note" role="alert">{t("machine.thresholdInvalid")}</p> : null}
              <p className="note">{t("machine.thresholdsNote")}</p>
            </section>

            <section className="panel">
              <div className="panel-head"><h2>{t("machine.environment")}</h2></div>
              {env ? (
                <>
                  {/* WEB-118: every field of IF-64; a value the core cannot read is "unknown", never guessed */}
                  <dl className="facts env">
                    {ENV_FIELDS.map((f) => {
                      const value = env[f.key];
                      return (
                        <div key={f.key} className="fact-row">
                          <dt>{t(f.label)}</dt>
                          <dd className={value === null ? "muted" : f.mono ? "mono" : undefined}>
                            {value === null ? t("machine.env.unknown")
                              : f.key === "vram_total_mib" ? `${value} ${t("unit.mib")}` : String(value)}
                            {f.key === "lmstudio_app" && value === null && <span className="note-inline">{t("machine.env.lmstudioNote")}</span>}
                          </dd>
                        </div>
                      );
                    })}
                  </dl>
                  <p className="note">{t("machine.env.source")}</p>
                </>
              ) : check ? (
                <>
                  {/* an older core without IF-64: the runtime of the findings, as before (WEB-118) */}
                  <dl className="facts">
                    <dt>{t("machine.runtime")}</dt>
                    <dd className="mono">{typeof runtime?.value === "string" ? runtime.value : NONE}</dd>
                  </dl>
                  <p className="note">{t("machine.environmentNote")}</p>
                </>
              ) : (
                <p className="note">{t("machine.env.afterCheck")}</p>
              )}
            </section>
          </div>
        </div>
        <div className="btn-row end">
          <Link className="btn" to="/models">{t("machine.next")} <ChevronRight size={14} aria-hidden="true" /></Link>
        </div>
      </main>
    </>
  );
}
