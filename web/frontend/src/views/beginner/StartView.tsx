// The beginner start (`/` in beginner mode, web concept K1; WEB-141 to WEB-144): the machine, the models and the start
// on one page. The machine is checked when the page opens and on request, never while a run is active (the check
// samples the GPU); every finding that is not ok is shown with the core's text, and the start waits for a ready
// machine. Every model starts ticked; the start runs the beginner grid with 3 repeats, a sweep only. While a run is
// active the page opens its Measure view instead (web concept section 7: K1, Start, K2). Unfinished sweeps of the
// beginner are listed first with the beginner's actions (WEB-128); other unfinished runs only as a count with a way to
// advanced mode (owner, 2026-12-07).
import { CheckCircle2, Play, RefreshCw, TriangleAlert, XCircle } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Navigate, useNavigate } from "react-router";
import { ApiError, getDoc, postDoc } from "../../api/client";
import type { CheckDoc, ModelsDoc, RunsDoc, StartDoc, StatusDoc, SweepPlanDoc } from "../../api/types";
import { POLL_MS, usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { useI18n, type TextKey } from "../../i18n/i18n";
import { useMode } from "../../mode";
import { problems } from "../overview/MachineShort";
import { isActive } from "../overview/ActiveRun";
import { modelFacts } from "../plan/PlanParts";
import { unfinished, Unfinished } from "../plan/Unfinished";
import { PREVIEW_MS } from "../plan/PlanView";
import { BEGINNER_REPEATS, beginnerUnfinished, startBody } from "./beginner";

function apiError(e: unknown, route: string): ApiError {
  return e instanceof ApiError ? e : new ApiError(String(e), route, null, "network");
}

type Preview = { key: string; plan: SweepPlanDoc | null; error: ApiError | null };

export function StartView({ pollMs = POLL_MS, previewMs = PREVIEW_MS }: { pollMs?: number; previewMs?: number }) {
  const { t } = useI18n();
  const navigate = useNavigate();
  const status = usePoll(() => getDoc<StatusDoc>("/runs/current"), pollMs);
  const runs = usePoll(() => getDoc<RunsDoc>("/runs"), null);
  const models = usePoll(() => getDoc<ModelsDoc>("/models"), null);
  const [check, setCheck] = useState<CheckDoc | null>(null);
  const [checkError, setCheckError] = useState<ApiError | null>(null);
  const [checking, setChecking] = useState(false);
  const [chosen, setChosen] = useState<string[] | null>(null); // null: every model, until the first change (WEB-143)
  const [skipped, setSkipped] = useState(false);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [busy, setBusy] = useState(false);
  const [startError, setStartError] = useState<ApiError | null>(null);

  const st = status.data;
  const active = isActive(st);
  const { setMode } = useMode();
  const open = beginnerUnfinished(runs.data?.runs ?? []);
  const others = unfinished(runs.data?.runs ?? []).length - open.length;
  const listing = !skipped && open.length > 0;
  const all = useMemo(() => models.data?.models ?? [], [models.data]);
  const picked = chosen ?? all.map((m) => m.key);


  const runCheck = async () => {
    setChecking(true);
    try {
      setCheck(await getDoc<CheckDoc>("/machine/check"));
      setCheckError(null);
    } catch (e) {
      setCheckError(apiError(e, "/machine/check"));
    } finally {
      setChecking(false);
    }
  };
  // WEB-142: checked once the page knows that no run is active
  const statusKnown = !!st || !!status.error;
  useEffect(() => {
    if (statusKnown && !active && !check && !checking && !checkError) void runCheck();
  }, [statusKnown, active]); // once, when the state of the active run is first known

  const body = useMemo(() => startBody(picked), [picked.join(",")]);
  const key = JSON.stringify(body);
  const blocked = !picked.length || listing || !models.data;
  useEffect(() => {
    if (blocked) return;
    let cancelled = false;
    const timer = setTimeout(() => {
      postDoc<SweepPlanDoc>("/plans", body)
        .then(({ doc }) => { if (!cancelled) setPreview({ key, plan: doc, error: null }); })
        .catch((e: unknown) => { if (!cancelled) setPreview({ key, plan: null, error: apiError(e, "/plans") }); });
    }, previewMs);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [key, blocked, previewMs]);
  const current = preview?.key === key ? preview : null;

  const reason: TextKey | null =
    active ? "beginner.reason.active"
      : !picked.length ? "beginner.reason.noModels"
        : !check ? "beginner.reason.check"
          : !check.ready ? "beginner.reason.notReady"
            : !current ? "beginner.reason.preview"
              : current.error ? "beginner.reason.refused" : null;
  const canStart = !busy && reason === null;

  const start = async () => {
    if (!canStart) return;
    setBusy(true);
    setStartError(null);
    try {
      const { doc } = await postDoc<StartDoc>("/runs", body);
      if (doc.run) navigate(`/runs/${doc.run}/measure`);
      else setStartError(new ApiError(t("plan.noRun"), "/runs", null, "error"));
    } catch (e) {
      setStartError(apiError(e, "/runs"));
    } finally {
      setBusy(false);
      status.reload();
    }
  };

  const toggle = (k: string, on: boolean) => setChosen(on ? [...picked, k] : picked.filter((x) => x !== k));
  const issues = check ? problems(check) : [];
  const oks = check ? check.findings.filter((f) => f.level === "ok").length : 0;
  const jobs = current?.plan?.jobs.length ?? null;

  if (active && st?.run) return <Navigate to={`/runs/${st.run}/measure`} replace />; // K2 while a run is active

  return (
    <>
      <StepBar active={["machine", "models", "plan"]} />
      <main className="page">
        <PageHead title={t("beginner.start.title")} subtitle={t("beginner.start.subtitle")} />
        {status.error && <ApiErrorNote error={status.error} />}
        {runs.error && <ApiErrorNote error={runs.error} />}
        {listing && <Unfinished runs={open} onChanged={runs.reload} onSkip={() => setSkipped(true)} beginner />}
        {others > 0 && (
          <p className="note">
            {t("beginner.otherRuns", { n: others })}{" "}
            <button type="button" className="btn small" onClick={() => { setMode("advanced"); navigate("/"); }}>
              {t("beginner.openAdvanced")}
            </button>
          </p>
        )}
        {!listing && (<>
          {/* WEB-141, WEB-142: the machine */}
          <section className="panel" aria-labelledby="k1-machine">
            <div className="panel-head">
              <h2 id="k1-machine">{t("beginner.machine")}</h2>
              <div className="actions">
                <button type="button" className="btn small" onClick={() => void runCheck()} disabled={checking || active}>
                  <RefreshCw size={14} aria-hidden="true" /> {t(checking ? "overview.checking" : "beginner.checkAgain")}
                </button>
              </div>
            </div>
            {checkError && <ApiErrorNote error={checkError} />}
            {active && <p className="note">{t("overview.checkWhileRun")}</p>}
            {checking && !check && <p className="note" role="status">{t("overview.checking")}</p>}
            {check && (
              <>
                <p className="lead">
                  {check.ready
                    ? <><CheckCircle2 size={16} aria-hidden="true" /> {t("beginner.ready")}</>
                    : <><XCircle size={16} aria-hidden="true" /> {t("beginner.notReady")}</>}
                  <span className="muted"> · {t("beginner.oks", { n: oks })}</span>
                </p>
                {issues.length > 0 && (
                  <ul className="findings" aria-label={t("beginner.todo")}>
                    {issues.map((f) => (
                      <li key={f.check} className={f.level}>
                        {f.level === "fail" ? <XCircle size={14} aria-hidden="true" /> : <TriangleAlert size={14} aria-hidden="true" />}
                        {" "}{f.detail}
                      </li>
                    ))}
                  </ul>
                )}
              </>
            )}
          </section>

          {/* WEB-141, WEB-143: the models, all ticked at first */}
          <section className="panel" aria-labelledby="k1-models">
            <div className="panel-head">
              <h2 id="k1-models">{t("beginner.models", { n: all.length })}</h2>
              <div className="actions">
                <button type="button" className="btn small" onClick={() => setChosen(all.map((m) => m.key))}>{t("beginner.all")}</button>
                <button type="button" className="btn small" onClick={() => setChosen([])}>{t("beginner.none")}</button>
              </div>
            </div>
            {models.error && <ApiErrorNote error={models.error} />}
            {models.data && !all.length && <p className="note">{t("beginner.noModels")}</p>}
            <div className="plan-checks scroll model-box">
              {all.map((m) => {
                const on = picked.includes(m.key);
                return (
                  <label key={m.key} className={`check${on ? " on" : ""}`}>
                    <input type="checkbox" checked={on} onChange={(e) => toggle(m.key, e.target.checked)} />
                    <span className="mono">{m.key}</span>
                    <span className="muted">{modelFacts(m)}</span>
                  </label>
                );
              })}
            </div>
          </section>

          {/* WEB-144: the summary and the start */}
          <section className="panel" aria-labelledby="k1-summary">
            <div className="panel-head"><h2 id="k1-summary">{t("beginner.summary")}</h2></div>
            <p className="lead">
              {t("beginner.summaryText", { models: picked.length, repeats: BEGINNER_REPEATS })}
              {jobs !== null && <> · {t("beginner.jobs", { n: jobs })}</>}
            </p>
            {current?.error && <ApiErrorNote error={current.error} />}
            <p className="note">{t("beginner.noEstimate")}</p>
            <p className="note">{t("poll.closeNote")}</p>
            <div className="btn-row end">
              {reason && <span className="note" role="status">{t(reason)}</span>}
              <button type="button" className="btn primary" disabled={!canStart} onClick={() => void start()}>
                <Play size={14} aria-hidden="true" /> {t(busy ? "plan.starting" : "plan.start")}
              </button>
            </div>
            {startError && <ApiErrorNote error={startError} />}
          </section>
        </>)}
      </main>
    </>
  );
}
