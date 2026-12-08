// The controls of a run (step F3; WEB-131 to WEB-135, WEB-137): the actions of architecture section 11.9 for its state,
// a confirmation for the ones that cannot be undone, every control disabled while a request is being sent, and the
// core's answer or refusal as it is. Used by the Measure view and by the unfinished runs of the Plan step (WEB-128).
// After an accepted request the controls stay disabled until the run reacts, at most REACTION_MS (WEB-154), and the
// control that sent it shows an hourglass (WEB-155); in advanced mode a line says so as well.
import { Modal } from "@mantine/core";
import { ChartColumn, Hourglass, Pause, Play, RotateCcw, Square, X } from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router";
import { ApiError, postDoc } from "../../api/client";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { useI18n, type TextKey } from "../../i18n/i18n";
import { useMode } from "../../mode";
import { actionsOf, needsConfirmation, reactionKey, requestOf, validFromJob, type ActionId, type Target } from "./actions";

/** WEB-154: how long the controls wait for the run to react to an accepted request */
export const REACTION_MS = 20_000;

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

export function RunControls({ target, onDone, compact = false, only, reactionMs = REACTION_MS }: {
  target: Target; onDone?: () => void;
  /** in a list: no heading, the answer next to the buttons */
  compact?: boolean;
  /** the actions of the beginner column of section 11.9 (step F4) instead of the advanced ones */
  only?: ActionId[];
  reactionMs?: number;
}) {
  const { t } = useI18n();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const [answer, setAnswer] = useState<string | null>(null);
  const [asking, setAsking] = useState<ActionId | null>(null);
  const [reason, setReason] = useState("");
  const [fromText, setFromText] = useState("");
  const { mode } = useMode();
  // WEB-154, WEB-155: the accepted request the run has not reacted to yet, and whether the wait ran out
  const [awaiting, setAwaiting] = useState<{ action: ActionId; key: string } | null>(null);
  const [lateNote, setLateNote] = useState(false);
  const key = reactionKey(target);
  useEffect(() => {
    if (awaiting && key !== awaiting.key) setAwaiting(null);
  }, [key, awaiting]);
  useEffect(() => {
    if (!awaiting) return;
    const timer = setTimeout(() => { setAwaiting(null); setLateNote(true); }, reactionMs);
    return () => clearTimeout(timer);
  }, [awaiting, reactionMs]);
  const locked = busy || awaiting !== null;
  const actions = only ?? actionsOf(target);
  const fromJob = validFromJob(fromText, target.total);

  const send = async (a: ActionId) => {
    const req = requestOf(target, a, fromJob, reason);
    if (!req || locked) return;
    setAsking(null);
    setBusy(true); // WEB-134
    setError(null);
    setAnswer(null);
    setLateNote(false);
    const before = key;
    try {
      const { doc } = await postDoc<Answer>(req.route, req.body);
      setAwaiting({ action: a, key: before });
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
      <div className="btn-row control-row" aria-busy={locked || undefined}>
        {plain.map((a) =>
          a === "partial" || a === "evaluate" ? (
            <Link key={a} className="btn small" to={`/runs/${target.run}/evaluate`}>{ICON[a]} {label(a)}</Link>
          ) : (
            <button key={a} type="button" className={`btn small${a === "stop" || a === "stopNow" || a === "close" ? " danger" : ""}`}
              disabled={locked} onClick={() => click(a)}>
              {awaiting?.action === a ? <Hourglass size={14} className="waiting" aria-hidden="true" /> : ICON[a]} {label(a)}
            </button>
          ))}
        {from && (
          <span className="control-from">
            <label className="field">
              <span>{t("control.fromJob")}</span>
              <input className="input" type="number" min={1} max={target.total ?? undefined} step={1} value={fromText}
                disabled={locked || !target.total} aria-invalid={fromText !== "" && fromJob === null ? true : undefined}
                onChange={(e) => setFromText(e.target.value)} />
            </label>
            <button type="button" className="btn small" disabled={locked || fromJob === null} onClick={() => click(from)}>
              {awaiting?.action === from ? <Hourglass size={14} className="waiting" aria-hidden="true" />
                : <Play size={14} aria-hidden="true" />} {label(from)}
            </button>
            <span className="note">
              {target.total ? t("control.fromRange", { total: target.total }) : t("control.fromUnknown")}
            </span>
          </span>
        )}
        {!actions.length && <span className="note">{t("control.none")}</span>}
        {busy && <span className="note" role="status">{t("control.sending")}</span>}
        {awaiting && (
          <span className={mode === "beginner" ? "sr-only" : "note"} role="status">{t("control.awaiting")}</span>
        )}
      </div>
      {answer && <p className="note" role="status">{answer}</p>}
      {lateNote && <p className="note" role="status">{t("control.late", { s: Math.round(reactionMs / 1000) })}</p>}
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
