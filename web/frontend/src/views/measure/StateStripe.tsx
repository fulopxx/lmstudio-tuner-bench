// The state stripe of a Measure view (web concept 8.2): state, kind and id, the reason or warning of the core, a late
// heartbeat, and a pending request as a flag with its source and time (IF-14, Mealy style: a flag, not a state).
// Read only in step E4: the buttons of each state come with step F (WEB-47).
import { Clock, Flag, Layers, TriangleAlert } from "lucide-react";
import { Link } from "react-router";
import type { SequenceInfo, StatusDoc } from "../../api/types";
import { StateTag } from "../../components/StateTag";
import { clock, duration } from "../../format";
import { useI18n, type TextKey } from "../../i18n/i18n";

/** The text key of a pending request: pause or stop, after the current job or now. */
export function requestKey(cmd: string, now: boolean): TextKey | null {
  if (cmd === "pause") return now ? "measure.request.pauseNow" : "measure.request.pause";
  if (cmd === "stop") return now ? "measure.request.stopNow" : "measure.request.stop";
  return null;
}

export function StateStripe({ status }: { status: StatusDoc }) {
  const { t, lang } = useI18n();
  const state = status.gone ? "gone" : status.state;
  const req = status.requested;
  const reqKey = req ? requestKey(req.cmd, req.now) : null;
  const last = status.last_request;
  return (
    <>
      <div className={`stripe ${state ?? "unknown"}`} role="status">
        <StateTag state={state} />
        <span>
          {status.kind} <span className="mono">{status.run}</span>
        </span>
        {status.reason && <span className="muted">· {status.reason}</span>}
      </div>
      {status.warning && (
        <p className="flag warn"><TriangleAlert size={16} aria-hidden="true" /> {status.warning}</p>
      )}
      {status.heartbeat_late_s ? (
        <p className="flag warn">
          <Clock size={16} aria-hidden="true" /> {t("measure.heartbeatLate", { time: duration(status.heartbeat_late_s) })}
        </p>
      ) : null}
      {reqKey && (
        <p className="flag request">
          <Flag size={16} aria-hidden="true" />
          <span className="tag run">{t("measure.request")}</span>
          <span>
            {t(reqKey)}
            {last?.source ? ` · ${t("measure.requestedBy", { source: last.source, time: clock(last.ts, lang) })}` : ""}
          </span>
        </p>
      )}
      {!reqKey && last?.cmd && last.source && last.source !== "runner" && (
        <p className="note">{t("measure.lastRequest", { cmd: last.cmd, source: last.source, time: clock(last.ts, lang) })}</p>
      )}
    </>
  );
}

/** A run that is part of a sequence: the sequence, its phase, its reason (WEB-160) and a link to its other part (IF-40). */
export function SequenceStripe({ sequence, part }: { sequence: SequenceInfo; part: string | null }) {
  const { t } = useI18n();
  const other = part === sequence.sweep_run ? sequence.agent_run : part === sequence.agent_run ? sequence.sweep_run : null;
  const otherKind = other === sequence.sweep_run ? "sweep" : "agent";
  return (
    <div className="stripe sequence">
      <Layers size={16} aria-hidden="true" />
      <span>{t("measure.sequence")}</span>
      <Link className="mono" to={`/runs/${sequence.run}`}>{sequence.run}</Link>
      <StateTag state={sequence.gone ? "gone" : sequence.state} />
      {sequence.phase && <span className="muted">{t("measure.phase", { phase: sequence.phase })}</span>}
      {sequence.reason && <span className="muted">· {sequence.reason}</span>}
      {other && (
        <Link className="open" to={`/runs/${other}`}>{t("measure.otherPart", { kind: otherKind, run: other })}</Link>
      )}
    </div>
  );
}
