// The controls of a run (step F3; WEB-131 to WEB-135, WEB-137): the actions of architecture section 11.9 for its state,
// a confirmation for the ones that cannot be undone, every control disabled while a request is being sent, and the
// core's answer or refusal as it is. Used by the Measure view and by the unfinished runs of the Plan step (WEB-128).
import { Modal } from "@mantine/core";
import { ChartColumn, Pause, Play, RotateCcw, Square, X } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link } from "react-router";
import { ApiError, postDoc } from "../../api/client";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { useI18n, type TextKey } from "../../i18n/i18n";
import { actionsOf, needsConfirmation, requestOf, validFromJob, type ActionId, type Target } from "./actions";

type Answer = { schema_version: number; run?: string | null; message?: string | null };

const ICON: Partial<Record<ActionId, ReactNode>> = {
  pause: <Pause size={14} aria-hidden="true" />, pauseNow: <Pause size={14} aria-hidden="true" />,
  keepPaused: <Pause size={14} aria-hidden="true" />, stop: <Square size={14} aria-hidden="true" />,
  stopNow: <Square size={14} aria-hidden="true" />, cancel: <X size={14} aria-hidden="true" />,
  resume: <Play size={14} aria-hidden="true" />, resumeEnv: <Play size={14} aria-hidden="true" />,
  redoFailed: <RotateCcw size={14} aria-hidden="true" />, partial: <ChartColumn size={14} aria-hidden="true" />,
  evaluate: <ChartColumn size={14} aria-hidden="true" />,
};

/** The text of the confirmation that names the consequence (WEB-132). */
function confirmKey(t: Target, a: ActionId): TextKey {
  if (a === "close") return "control.confirm.close";
  return t.sequence ? "control.confirm.stopSequence" : "control.confirm.stopAgent";
}

export function RunControls({ target, onDone, compact = false, only }: {
  target: Target; onDone?: () => void;
  /** in a list: no heading, the answer next to the buttons */
  compact?: boolean;
  /** the actions of the beginner column of section 11.9 (step F4) instead of the advanced ones */
  only?: ActionId[];
}) {
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [answer, setAnswer] = useState<string | null>(null);
  const [asking, setAsking] = useState<ActionId | null>(null);
  const [reason, setReason] = useState("");
  const [fromText, setFromText] = useState("");
  const actions = only ?? actionsOf(target);
  const fromJob = validFromJob(fromText, target.total);

  const send = async (a: ActionId) => {
    const req = requestOf(target, a, fromJob, reason);
    if (!req || busy) return;
    setAsking(null);
    setBusy(true); // WEB-134
    setError(null);
    setAnswer(null);
    try {
      const { doc } = await postDoc<Answer>(req.route, req.body);
      setAnswer(doc.message ?? t("control.sent", { action: t(`control.${a}` as TextKey) }));
      setReason("");
      setFromText("");
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(String(e), req.route, null, "network")); // WEB-135
    } finally {
      setBusy(false);
      onDone?.();
    }
  };
  const click = (a: ActionId) => (needsConfirmation(target, a) ? setAsking(a) : void send(a));

  const plain = actions.filter((a) => a !== "resumeFrom" && a !== "againFrom");
  const from = actions.find((a) => a === "resumeFrom" || a === "againFrom");
  const label = (a: ActionId) => t(`control.${a}` as TextKey);

  const body = (
    <>
      <div className="btn-row control-row" aria-busy={busy || undefined}>
        {plain.map((a) =>
          a === "partial" || a === "evaluate" ? (
            <Link key={a} className="btn small" to={`/runs/${target.run}/evaluate`}>{ICON[a]} {label(a)}</Link>
          ) : (
            <button key={a} type="button" className={`btn small${a === "stop" || a === "stopNow" || a === "close" ? " danger" : ""}`}
              disabled={busy} onClick={() => click(a)}>
              {ICON[a]} {label(a)}
            </button>
          ))}
        {from && (
          <span className="control-from">
            <label className="field">
              <span>{t("control.fromJob")}</span>
              <input className="input" type="number" min={1} max={target.total ?? undefined} step={1} value={fromText}
                disabled={busy || !target.total} aria-invalid={fromText !== "" && fromJob === null ? true : undefined}
                onChange={(e) => setFromText(e.target.value)} />
            </label>
            <button type="button" className="btn small" disabled={busy || fromJob === null} onClick={() => click(from)}>
              <Play size={14} aria-hidden="true" /> {label(from)}
            </button>
            <span className="note">
              {target.total ? t("control.fromRange", { total: target.total }) : t("control.fromUnknown")}
            </span>
          </span>
        )}
        {!actions.length && <span className="note">{t("control.none")}</span>}
        {busy && <span className="note" role="status">{t("control.sending")}</span>}
      </div>
      {answer && <p className="note" role="status">{answer}</p>}
      {error && <ApiErrorNote error={error} />}
      <Modal opened={asking !== null} onClose={() => setAsking(null)} title={asking ? label(asking) : ""} centered>
        {asking && (
          <>
            <p>{t(confirmKey(target, asking), { run: target.control })}</p>
            {asking === "close" && (
              <label className="field stacked">
                <span>{t("control.reason")}</span>
                <input className="input wide" value={reason} maxLength={200} onChange={(e) => setReason(e.target.value)} />
              </label>
            )}
            <div className="btn-row end">
              <button type="button" className="btn" onClick={() => setAsking(null)}>{t("control.keep")}</button>
              <button type="button" className="btn primary danger" onClick={() => void send(asking)}>{label(asking)}</button>
            </div>
          </>
        )}
      </Modal>
    </>
  );
  if (compact) return body;
  return (
    <section className="panel control">
      <div className="panel-head"><h2>{t("control.title")}</h2><span className="sub">{t("control.source")}</span></div>
      {body}
    </section>
  );
}
