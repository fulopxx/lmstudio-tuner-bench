// The Export view (`/export[?run=<id>]`, step E8; requirements WEB-105 to WEB-116, export EX-01 to EX-21): the runs,
// the formats of `bench export --list-formats`, the language only where the core says it applies, the command line,
// the export through the server and the download of its files. The core writes and judges everything; the view only
// asks and repeats what the core answers (the manifest, a refusal).
import { ChevronLeft, CircleCheck, Download, FileDown, Info, Plus, TriangleAlert, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { API, ApiError, getDoc, postDoc } from "../../api/client";
import type { ExportDoc, ExportFormat, ExportFormatsDoc, RunsDoc, RunState } from "../../api/types";
import { usePoll } from "../../api/usePoll";
import { ApiErrorNote } from "../../components/ApiErrorNote";
import { PageHead } from "../../components/PageHead";
import { Segmented } from "../../components/Segmented";
import { StepBar } from "../../components/StepBar";
import { NONE } from "../../format";
import { LANGS, useI18n, type TextKey } from "../../i18n/i18n";
import type { Lang } from "../../i18n/i18n";
import { runSteps } from "../run/RunRoute";

/** What each known format holds: [name, description] text keys (web concept v2.1, section 6) */
const CONTENT: Record<string, [TextKey, TextKey][]> = {
  xlsx: [["export.sheet.about", "export.sheet.about.desc"], ["export.sheet.summary", "export.sheet.summary.desc"],
    ["export.sheet.raw", "export.sheet.raw.desc"], ["export.sheet.charts", "export.sheet.charts.desc"]],
  csv: [["export.csv.files", "export.csv.files.desc"], ["export.csv.zip", "export.csv.zip.desc"]],
  md: [["export.md.summary", "export.md.summary.desc"]],
  json: [["export.json.model", "export.json.model.desc"]],
};
const KNOWN = ["xlsx", "csv", "md", "json"];

/** The file name of a manifest path (the core gives the full path of the server's folder). */
export function fileName(path: string): string {
  return path.split(/[\\/]/).pop() ?? path;
}

/** Size for people: kB with one decimal below 10, whole kB above, MB from 1000 kB. */
export function size(bytes: number): string {
  if (bytes < 1000) return `${bytes} B`;
  const kb = bytes / 1000;
  if (kb < 1000) return `${kb < 10 ? kb.toFixed(1) : Math.round(kb)} kB`;
  return `${(kb / 1000).toFixed(1)} MB`;
}

/** The command line of an export as the server runs it (WEB-111); the output folder is the server's own. */
export function command(runs: readonly string[], format: string, lang: Lang | null, events: boolean, out: string): string {
  return ["bench export", ...runs, "--format", format, ...(lang ? ["--lang", lang] : []),
    ...(events ? ["--with-events"] : []), "--out", out].join(" ");
}

/** Starts the browser's download of a URL. */
export function startDownload(href: string): void {
  const a = document.createElement("a");
  a.href = href;
  a.download = "";
  document.body.appendChild(a);
  a.click();
  a.remove();
}

type Result = { doc: ExportDoc; id: string | null };

export function ExportView({ download = startDownload }: { download?: (href: string) => void }) {
  const { t, lang: uiLang } = useI18n();
  const [params] = useSearchParams();
  const fromAddress = params.getAll("run");
  const [runs, setRuns] = useState<string[]>(fromAddress); // WEB-108
  const [adding, setAdding] = useState("");
  const [format, setFormat] = useState<string | null>(null);
  const [lang, setLang] = useState<Lang>(uiLang);
  const [events, setEvents] = useState(false);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  const formats = usePoll(() => getDoc<ExportFormatsDoc>("/exports/formats"), null);
  const list = usePoll(() => getDoc<RunsDoc>("/runs"), null);

  // the first available format is chosen until the user chooses one (WEB-105)
  const available = formats.data?.formats.filter((f) => f.available) ?? [];
  useEffect(() => {
    if (format === null && available.length) setFormat(available[0].format);
  }, [format, available]);
  const chosen: ExportFormat | undefined = formats.data?.formats.find((f) => f.format === format);
  const usesLang = !!chosen?.language; // WEB-107
  const kindOf = (run: string) => list.data?.runs.find((r) => r.run === run)?.kind;
  const addable = (list.data?.runs ?? []).filter((r) => !runs.includes(r.run));

  const reason: TextKey | null = !runs.length ? "export.noRun" : !chosen?.available ? "export.noFormat" : null;
  const canExport = !busy && reason === null;

  const go = async () => {
    if (!canExport || !chosen) return;
    setBusy(true);
    setResult(null);
    setError(null);
    try {
      const body = { runs, format: chosen.format, with_events: events, ...(usesLang ? { lang } : {}) };
      const { doc, headers } = await postDoc<ExportDoc>("/exports", body);
      const id = headers.get("X-Bench-Export");
      setResult({ doc, id });
      if (id) download(`${API}/exports/${id}/download`);
    } catch (e) {
      setError(e instanceof ApiError ? e : new ApiError(String(e), "/exports", null, "network")); // WEB-115
    } finally {
      setBusy(false);
    }
  };

  const first = fromAddress[0];
  const stateName = (s: RunState) => t(`state.${s}` as TextKey);
  const href = result?.id ? `${API}/exports/${result.id}/download` : null;

  return (
    <>
      <StepBar active="export" done={first ? ["machine", "models", "plan", "measure", "evaluate"] : []}
        links={first ? runSteps(first) : {}} />
      <main className="page">
        <PageHead title={t("export.title")} subtitle={t("export.subtitle")} />
        {formats.error && <ApiErrorNote error={formats.error} />}
        {list.error && <ApiErrorNote error={list.error} />}

        {/* the runs (WEB-110) */}
        <div className="btn-row export-runs">
          <strong>{t("export.runs")}</strong>
          {runs.map((r) => (
            <span key={r} className="tag closed">
              <span className="mono">{r}</span>{kindOf(r) ? ` · ${kindOf(r)}` : ""}
              <button type="button" className="tag-x" aria-label={t("export.remove", { run: r })}
                onClick={() => { setRuns(runs.filter((x) => x !== r)); setResult(null); }}>
                <X size={12} aria-hidden="true" />
              </button>
            </span>
          ))}
          <label className="field">
            <span className="sr-only">{t("export.add")}</span>
            <select className="select" value={adding} onChange={(e) => setAdding(e.target.value)} aria-label={t("export.add")}>
              <option value="">{t("export.addChoose")}</option>
              {addable.map((r) => <option key={r.run} value={r.run}>{`${r.run} · ${r.kind} · ${stateName(r.state)}`}</option>)}
            </select>
          </label>
          <button type="button" className="btn small" disabled={!adding}
            onClick={() => { setRuns([...runs, adding]); setAdding(""); setResult(null); }}>
            <Plus size={14} aria-hidden="true" /> {t("export.addButton")}
          </button>
        </div>
        {!runs.length && <p className="flag info" role="status"><Info size={16} aria-hidden="true" />{t("export.noRunInfo")}</p>}

        <div className="cols c-1-1">
          {/* the formats (WEB-105 to WEB-107) */}
          <section className="panel">
            <div className="panel-head"><FileDown size={16} aria-hidden="true" /><h2>{t("export.format")}</h2>
              <span className="sub">{t("export.formatSource")}</span></div>
            <fieldset className="formats">
              <legend className="sr-only">{t("export.format")}</legend>
              {formats.data?.formats.map((f) => (
                <div key={f.format} className={`format${f.available ? "" : " off"}`}>
                  <label className="check">
                    <input type="radio" name="format" value={f.format} checked={format === f.format}
                      disabled={!f.available || busy} onChange={() => { setFormat(f.format); setResult(null); }} />
                    <strong>{KNOWN.includes(f.format) ? t(`export.name.${f.format}` as TextKey) : f.format}</strong>
                  </label>
                  {KNOWN.includes(f.format) && <p className="note">{t(`export.desc.${f.format}` as TextKey)}</p>}
                  {!f.available && (
                    <p className="note" role="note">
                      {t("export.unavailable", { reason: f.reason ?? NONE })}
                      {f.install && <> <code>{f.install}</code></>}
                    </p>
                  )}
                </div>
              ))}
            </fieldset>
            <div className="export-options">
              {usesLang ? (
                <div className="field">
                  <span>{t("export.language")}</span>
                  <Segmented label={t("export.language")} value={lang}
                    options={LANGS.map((l) => ({ value: l, label: l.toUpperCase() }))} onChange={setLang} />
                  <span className="note">{t("export.languageNote")}</span>
                </div>
              ) : (
                chosen && <p className="note">{t("export.noLanguage")}</p>
              )}
              <label className="check">
                <input type="checkbox" checked={events} onChange={(e) => setEvents(e.target.checked)} disabled={busy} />
                {t("export.events")}
              </label>
              <p className="note">{t("export.eventsNote")}</p>
            </div>
          </section>

          {/* what the chosen format holds */}
          <section className="panel">
            <div className="panel-head"><h2>{t("export.content")}</h2>
              <span className="sub">{t("export.contentNote")}</span></div>
            {chosen && CONTENT[chosen.format] ? (
              <dl className="facts">
                {CONTENT[chosen.format].map(([name, desc]) => (
                  <div key={name} className="fact-row"><dt>{t(name)}</dt><dd>{t(desc)}</dd></div>
                ))}
              </dl>
            ) : <p className="note">{t("export.contentUnknown")}</p>}
            <p className="note">{t("export.contentFoot")}</p>
          </section>
        </div>

        {/* the command line and the actions (WEB-109, WEB-111, WEB-112) */}
        <section className="panel export-command">
          <p className="muted">{t("export.command")}</p>
          <code className="command">
            {chosen ? command(runs, chosen.format, usesLang ? lang : null, events, t("export.outPlaceholder")) : NONE}
          </code>
          <div className="btn-row end">
            {reason && <span className="note" role="status">{t(reason)}</span>}
            {first && (
              <Link className="btn" to={`/runs/${first}/evaluate`}>
                <ChevronLeft size={14} aria-hidden="true" /> {t("export.back")}
              </Link>
            )}
            <button type="button" className="btn primary" disabled={!canExport} onClick={() => void go()}>
              <Download size={14} aria-hidden="true" /> {t(busy ? "export.running" : "export.go")}
            </button>
          </div>
        </section>

        {error && <ApiErrorNote error={error} />}

        {/* the files of the manifest (WEB-113) and a partial export (WEB-114) */}
        {result && (
          <section className="panel">
            <div className="stripe done" role="status">
              <CircleCheck size={16} aria-hidden="true" />
              <strong>{t("export.done")}</strong>
              <span>{t("export.doneFiles", { n: result.doc.files.length })}</span>
              {href && <a className="btn small" href={href} download>{t("export.again")}</a>}
            </div>
            {result.doc.partial && (
              <div className="flag warn" role="note">
                <TriangleAlert size={16} aria-hidden="true" />
                <span>{t("export.partial")}</span>
                {result.doc.runs.filter((r) => r.partial).map((r) => (
                  <span key={r.run} className="tag pause">
                    {t("export.partialRun", { run: r.run, state: stateName(r.state), done: r.done, total: r.total ?? NONE })}
                  </span>
                ))}
              </div>
            )}
            <table className="table">
              <thead><tr><th>{t("export.col.file")}</th><th>{t("export.col.table")}</th><th className="num">{t("export.col.size")}</th></tr></thead>
              <tbody>
                {result.doc.files.map((f) => (
                  <tr key={f.path}><td className="mono">{fileName(f.path)}</td><td className="mono">{f.table}</td>
                    <td className="num">{size(f.bytes)}</td></tr>
                ))}
              </tbody>
            </table>
          </section>
        )}
      </main>
    </>
  );
}
