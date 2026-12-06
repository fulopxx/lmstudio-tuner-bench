// The detail of one agent attempt (`/runs/:run/attempts/:attempt?model=`), from `bench agent show` (FA-47): the steps of
// its trace with the evidence event marked (WEB-83), why it got its category (WEB-82, WEB-85) and the way back to the
// failure list it was opened from, with the previous and next attempt of that list (WEB-86). A tool call and its result
// are paired by their call number (WEB-87); the expected calls, forbidden tools and rule texts come from the core
// (IF-61, IF-62; WEB-88, WEB-89).
import { ArrowLeft, ArrowRight, CornerDownRight, FileText, ListOrdered, Scale } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link, useLocation, useParams, useSearchParams } from "react-router";
import { getDoc } from "../../api/client";
import type { AttemptDoc, AttemptFinding, RulesDoc, TraceEvent } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { StepBar } from "../../components/StepBar";
import { NONE, num } from "../../format";
import { useI18n } from "../../i18n/i18n";
import { runSteps } from "../run/RunRoute";
import { expectedCallText, ruleTable, ruleText } from "./rules";

/** One attempt of a list the detail was opened from. */
export type AttemptRef = { model: string; attempt: string };
/** The navigation state the failure list passes (WEB-86): the list in its shown order and the address back to it. */
export type AttemptNav = { list: AttemptRef[]; back: string };

/** Texts longer than this are shortened until the reader opens them (WEB-84). */
export const SHORT_CHARS = 280;

/** The address of the detail of an attempt. */
export function attemptPath(run: string, ref: AttemptRef): string {
  return `/runs/${run}/attempts/${encodeURIComponent(ref.attempt)}?model=${encodeURIComponent(ref.model)}`;
}

/** A text shortened to SHORT_CHARS with a control that shows it in full (WEB-84). */
function LongText({ text, className = "", label }: { text: string; className?: string; label?: string }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  if (!text) return null;
  const long = text.length > SHORT_CHARS;
  return (
    <div className={`long ${className}`}>
      {label && <span className="label">{label}</span>}
      <pre className="text">{open || !long ? text : `${text.slice(0, SHORT_CHARS)}…`}</pre>
      {long && (
        <button type="button" className="link-btn" onClick={() => setOpen(!open)} aria-expanded={open}>
          {open ? t("attempt.showLess") : t("attempt.showAll", { n: text.length })}
        </button>
      )}
    </div>
  );
}

/** A category with its subcode, as the core names it: `category/subcode`. */
export const categoryName = (f: { category: string; subcode: string | null }) =>
  f.subcode ? `${f.category}/${f.subcode}` : f.category;

const str = (v: unknown): string => (v === null || v === undefined ? "" : typeof v === "string" ? v : JSON.stringify(v));
const n = (v: unknown): number | null => (typeof v === "number" && Number.isFinite(v) ? v : null);

/** The heading and body of one trace event; the fields are the core's, shown as written. */
function EventBody({ e, callStep }: { e: TraceEvent; callStep?: number | null }) {
  const { t } = useI18n();
  switch (e.event) {
    case "task_start":
      return (
        <p className="what">
          {t("attempt.ev.start", { context: n(e.contextLength) ?? NONE, tools: Array.isArray(e.tools) ? e.tools.length : NONE })}
        </p>
      );
    case "prediction": {
      const failures = Array.isArray(e.toolCallFailures) ? e.toolCallFailures.length : 0;
      return (
        <>
          <p className="what">
            {t("attempt.ev.prediction", {
              round: n(e.round) ?? NONE, stop: str(e.stopReason) || NONE, seconds: num(n(e.duration_s)),
              calls: n(e.toolCalls) ?? 0, reasoning: n(e.reasoningChars) ?? 0,
            })}
            {failures > 0 && <span className="muted"> · {t("attempt.ev.callFailures", { n: failures })}</span>}
          </p>
          {str(e.answer) && <LongText text={str(e.answer)} className="answer" label={t("attempt.answerLabel")} />}
          {str(e.text) && str(e.text) !== str(e.answer) && <LongText text={str(e.text)} className="reasoning" label={t("attempt.textLabel")} />}
        </>
      );
    }
    case "tool_call":
      return (
        <>
          <p className="what">
            {t("attempt.ev.call", { n: n(e.call_seq) ?? NONE })}{" "}
            {e.parsed === false
              ? <span className="mono">{str(e.raw)}</span>
              : <span className="mono">{str(e.name)}({str(e.arguments)})</span>}
          </p>
          {e.parsed === false && <p className="muted small">{t("attempt.ev.unparsed", { error: str(e.error) || NONE })}</p>}
          {e.known === false && <p className="muted small">{t("attempt.ev.unknownTool")}</p>}
          {Array.isArray(e.problems) && e.problems.length > 0 && (
            <p className="muted small">{t("attempt.ev.problems", { list: e.problems.map(str).join("; ") })}</p>
          )}
        </>
      );
    case "tool_result":
      return (
        <>
          <p className="what">
            <CornerDownRight size={14} aria-hidden="true" className="pair-icon" />
            {t("attempt.ev.result", { n: n(e.call_seq) ?? NONE })}{" "}
            {e.ok ? t("attempt.ev.ok") : <span className="mono">{str(e.errorKind) || t("attempt.ev.failed")}</span>}
            <span className="muted">
              {" · "}{t("attempt.ev.bytes", { n: n(e.bytes) ?? NONE })}
              {e.truncated ? ` · ${t("attempt.ev.truncated")}` : ""}
            </span>
          </p>
          {callStep !== undefined && callStep !== null && callStep !== e.seq - 1 && (
            <p className="muted small">{t("attempt.ev.toCall", { n: callStep })}</p>
          )}
          <LongText text={str(e.content)} />
        </>
      );
    case "limit_hit":
      return (
        <p className="what">
          {t("attempt.ev.limit", { limit: str(e.limit) || NONE, value: str(e.value) || NONE })}
          {str(e.name) && <span className="mono"> {str(e.name)}</span>}
        </p>
      );
    case "task_end":
      return (
        <p className="what">
          {t("attempt.ev.end", { status: str(e.status) || NONE, rounds: n(e.rounds) ?? NONE, seconds: num(n(e.seconds)) })}
        </p>
      );
    default:
      return <p className="what mono">{e.event}</p>;
  }
}

function Field({ label, children }: { label: string; children: ReactNode }) {
  return (<><dt>{label}</dt><dd>{children}</dd></>);
}

export function AttemptView() {
  const { t, lang } = useI18n();
  const { run = "", attempt = "" } = useParams();
  const [search] = useSearchParams();
  const model = search.get("model") ?? "";
  const nav = (useLocation().state ?? null) as AttemptNav | null;
  const doc = usePoll(() => getDoc<AttemptDoc>(`/agent-runs/${run}/attempts/${attempt}`, model ? { model } : undefined),
    null, `${run}:${attempt}:${model}`);
  // the rule texts of the core in both languages, once per view (WEB-89, WEB-117); without them the English text of
  // the attempt stays, so an error of this read is not shown
  const rules = usePoll(() => getDoc<RulesDoc>("/rules"), null);
  const d = doc.data;
  const r = d?.row;
  // a tool call and its result share call_seq; the result may come later than right after its call (parallel calls,
  // a limit between them), so the pair is found by call_seq, not by position
  const [pair, setPair] = useState<number | null>(null);
  const callAt = new Map<number, number>();
  for (const e of d?.events ?? []) if (e.event === "tool_call" && n(e.call_seq) !== null) callAt.set(n(e.call_seq)!, e.seq);

  const at = nav ? nav.list.findIndex((x) => x.attempt === attempt && x.model === model) : -1;
  const prev = at > 0 ? nav!.list[at - 1] : null;
  const next = at >= 0 && at < nav!.list.length - 1 ? nav!.list[at + 1] : null;
  const back = nav?.back ?? `/runs/${run}/evaluate`;
  const category = r?.primary ? (r.subcode ? `${r.primary}/${r.subcode}` : r.primary) : null;
  const start = d?.events.find((e) => e.event === "task_start");
  const offered = Array.isArray(start?.tools) ? (start.tools as unknown[]).map(str) : [];
  const rule = (id: string | null | undefined) => ruleText(id, d?.rule_descriptions, ruleTable(rules.data, lang));
  const yes = (v: boolean | null | undefined) => (v === null || v === undefined ? NONE : t(v ? "attempt.yes" : "attempt.no"));

  return (
    <>
      <StepBar active="evaluate" done={["machine", "models", "plan", "measure"]} links={runSteps(run)} />
      <main className="page">
        <PageHead title={t("attempt.title")} subtitle={t("attempt.subtitle")} />
        <div className="attempt-bar">
          <Link className="btn small" to={back}><ArrowLeft size={14} aria-hidden="true" /> {t("attempt.back")}</Link>
          <span className="mono">{r ? `${r.task}#${r.attempt}` : attempt} · {model || r?.model || NONE}</span>
          {r && r.passed !== null && (
            <span className={`tag ${r.passed ? "done" : "fail"}`}>{t(r.passed ? "attempt.passed" : "attempt.failed")}</span>
          )}
          {r && (
            <span className="muted">
              {category ? t("attempt.primary", { category }) : ""}
              {r.secondary?.length ? ` · ${t("attempt.secondary", { list: r.secondary.map(categoryName).join(", ") })}` : ""}
              {` · ${t("attempt.rounds", { n: r.rounds ?? NONE })} · ${num(r.seconds)} ${t("unit.seconds")}`}
            </span>
          )}
          {nav && at >= 0 && (
            <span className="pager">
              {prev
                ? <Link className="btn small" to={attemptPath(run, prev)} state={nav}><ArrowLeft size={14} aria-hidden="true" /> {t("attempt.prev")}</Link>
                : <button type="button" className="btn small" disabled><ArrowLeft size={14} aria-hidden="true" /> {t("attempt.prev")}</button>}
              <span className="muted small">{t("attempt.position", { i: at + 1, n: nav.list.length })}</span>
              {next
                ? <Link className="btn small" to={attemptPath(run, next)} state={nav}>{t("attempt.next")} <ArrowRight size={14} aria-hidden="true" /></Link>
                : <button type="button" className="btn small" disabled>{t("attempt.next")} <ArrowRight size={14} aria-hidden="true" /></button>}
            </span>
          )}
        </div>
        {doc.error && <ApiErrorNote error={doc.error} />}
        {d && r && (
          <div className="cols c-3-2 attempt-cols">
            <section className="panel">
              <div className="panel-head">
                <ListOrdered size={16} aria-hidden="true" /><h2>{t("attempt.steps")}</h2>
                <span className="sub">{t("attempt.stepsSub", { n: d.events.length })}</span>
              </div>
              <ol className="trace">
                {d.events.map((e) => {
                  const evidence = d.mark !== null && e.seq === d.mark;
                  const cs = e.event === "tool_call" || e.event === "tool_result" ? n(e.call_seq) : null;
                  const on = cs === null ? {} : {
                    tabIndex: 0, onMouseEnter: () => setPair(cs), onMouseLeave: () => setPair(null),
                    onFocus: () => setPair(cs), onBlur: () => setPair(null),
                  };
                  return (
                    <li key={e.seq} {...on}
                      className={`ev ${e.event}${evidence ? " evidence" : ""}${cs !== null && cs === pair ? " paired" : ""}`}
                      aria-current={evidence ? "true" : undefined}>
                      <span className="seq mono">{e.seq}</span>
                      <div className="body">
                        {evidence && <p className="ev-mark">{t("attempt.evidence", { rule: r.evidence?.rule ?? NONE })}</p>}
                        {(r.secondary ?? []).filter((f) => f.seq === e.seq).map((f, i) => (
                          <p key={i} className="ev-mark secondary">
                            {t("attempt.secondaryMark", { category: categoryName(f), rule: f.rule ?? NONE })}
                          </p>
                        ))}
                        <EventBody e={e} callStep={e.event === "tool_result" && cs !== null ? callAt.get(cs) ?? null : undefined} />
                      </div>
                    </li>
                  );
                })}
              </ol>
            </section>
            <div className="stack side">
              <section className="panel">
                <div className="panel-head"><Scale size={16} aria-hidden="true" /><h2>{t("attempt.why")}</h2></div>
                <dl className="facts">
                  <Field label={t("attempt.f.status")}><span className="mono">{r.status ?? NONE}</span></Field>
                  <Field label={t("attempt.f.category")}><span className="mono">{category ?? NONE}</span></Field>
                  <Field label={t("attempt.f.level")}><span className="mono">{r.level ?? NONE}</span></Field>
                  <Field label={t("attempt.f.rule")}>
                    <span className="mono">{r.evidence?.rule ?? NONE}</span>
                    {r.evidence?.seq !== null && r.evidence?.seq !== undefined && (
                      <span className="muted"> · {t("attempt.atStep", { n: r.evidence.seq })}</span>
                    )}
                    {rule(r.evidence?.rule) && <span className="rule-text">{rule(r.evidence?.rule)}</span>}
                  </Field>
                  <Field label={t("attempt.f.secondary")}>
                    {r.secondary?.length ? r.secondary.map((f: AttemptFinding, i) => (
                      <span key={i} className="finding">
                        <span className="mono">{categoryName(f)}</span>
                        {f.rule && <span className="muted"> · <span className="mono">{f.rule}</span></span>}
                        {f.seq !== null && <span className="muted"> · {t("attempt.atStep", { n: f.seq })}</span>}
                        {rule(f.rule) && <span className="rule-text">{rule(f.rule)}</span>}
                      </span>
                    )) : NONE}
                  </Field>
                  <Field label={t("attempt.f.silent")}>{yes(r.silent)}</Field>
                  <Field label={t("attempt.f.flags")}><span className="mono">{r.flags?.length ? r.flags.join(", ") : NONE}</span></Field>
                  <Field label={t("attempt.f.limits")}><span className="mono">{r.limits_hit?.length ? r.limits_hit.join(", ") : NONE}</span></Field>
                  <Field label={t("attempt.f.expected")}>
                    {d.expected_calls === undefined ? NONE : d.expected_calls.length ? (
                      <ol className="calls mono">{d.expected_calls.map((c, i) => <li key={i}>{expectedCallText(c)}</li>)}</ol>
                    ) : t("attempt.noExpected")}
                  </Field>
                  <Field label={t("attempt.f.tools")}>
                    <span className="mono">{r.tools_called?.length ? r.tools_called.join(" → ") : NONE}</span>
                  </Field>
                  <Field label={t("attempt.f.forbidden")}>
                    <span className="mono">{d.forbidden_tools?.length ? d.forbidden_tools.join(", ") : NONE}</span>
                  </Field>
                </dl>
                <h3 className="sub-head">{t("attempt.checks")}</h3>
                {r.checks && Object.keys(r.checks).length ? (
                  <ul className="checks">
                    {Object.entries(r.checks).map(([name, ok]) => (
                      <li key={name}>
                        <span className={`tag ${ok ? "done" : "fail"}`}>{t(ok ? "attempt.checkOk" : "attempt.checkFailed")}</span>{" "}
                        <span className="mono">{name}</span>
                      </li>
                    ))}
                  </ul>
                ) : <p className="muted">{NONE}</p>}
                {r.error && <p className="flag warn">{r.error}</p>}
                <p className="note">{t("attempt.whyNote")}</p>
              </section>
              <section className="panel">
                <div className="panel-head"><FileText size={16} aria-hidden="true" /><h2>{t("attempt.task")}</h2></div>
                <h3 className="sub-head">{t("attempt.prompt")}</h3>
                <LongText text={str(start?.prompt)} />
                <h3 className="sub-head">{t("attempt.offered")}</h3>
                <p className="mono small">{offered.length ? offered.join(", ") : NONE}</p>
                <h3 className="sub-head">{t("attempt.answer")}</h3>
                {r.answer ? <LongText text={r.answer} /> : <p className="muted">{NONE}</p>}
              </section>
            </div>
          </div>
        )}
      </main>
    </>
  );
}
