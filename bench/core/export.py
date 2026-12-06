"""`bench export` (EX-01 to EX-21): the results of one or more runs as tables in csv, json or md (xlsx follows).

One data model, several writers. build() reads the runs and returns the model: the run list with states, the
environment of each run, the raw tables with their column metadata, the summary and the text conclusions of the core.
The writers only lay that model out; they compute nothing. Raw table headers are English column identifiers in every
language (EX-11); only the summary text and the md document follow `lang`.

Raw rows come from the result files; agent attempts are judged again from their traces with the current taxonomy, as
`bench agent report` does. Nothing is written to the result files. Exclusions (RA) do not exist yet: the columns
`excluded` and `exclusion_reason` are there and empty until they do (EX-15).
"""
import csv
import importlib.util
import io
import json
import time
from datetime import datetime
from pathlib import Path

from bench import __version__

from . import evaluate, failures, runs
from .progress import CoreError

EXPORT_SCHEMA_VERSION = 1
FORMATS = ("xlsx", "csv", "md", "json")
LANG_FORMATS = ("xlsx", "md")  # EX-21: csv and json are language-neutral
LANGS = ("en", "hu")
TEXT_LIMIT = 1000  # EX-10
XLSXWRITER_PIN = "3.3.5"  # also in requirements.txt; the owner installs it
XLSXWRITER_INSTALL = "python -m pip install -r requirements.txt"
ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "report"
RUNNING = ("starting", "running")

# ---------------------------------------------------------------- column metadata (EX-05): id -> (English, Hungarian)
COLUMNS = {
    "run": ("Run id", "Futás azonosítója"),
    "kind": ("Run kind: sweep or agent", "A futás fajtája: sweep vagy agent"),
    "model": ("Model key", "Modellkulcs"),
    "state": ("State of the run", "A futás állapota"),
    "started": ("Start time of the run, from its id", "A futás kezdete, az azonosítójából"),
    "done": ("Finished jobs (sweep) or judged attempts (agent)", "Kész jobok (sweep) vagy értékelt próbálkozások (agent)"),
    "total": ("Planned jobs of a sweep; empty when unknown", "A sweep tervezett jobjai; üres, ha nem ismert"),
    "partial": ("true when the run did not finish; its results are partial",
                "igaz, ha a futás nem fejeződött be; az eredmények részlegesek"),
    "job_id": ("Job id: model and configuration", "Job azonosítója: modell és konfiguráció"),
    "config": ("Name of the configuration", "A konfiguráció neve"),
    "status": ("Status of the job or attempt", "A job vagy próbálkozás állapota"),
    "runtime": ("GGUF runtime of the load", "A betöltés GGUF runtime-ja"),
    "driver": ("GPU driver version", "GPU-driver verziója"),
    "app_version": ("LM Studio version at the load", "LM Studio verziója a betöltéskor"),
    "load_s": ("Seconds the model load took", "A modellbetöltés másodpercei"),
    "ttft_s": ("Time to first token in seconds (median of the repeats)", "Idő az első tokenig másodpercben (az ismétlések mediánja)"),
    "decode_tok_s": ("Generation speed in tokens per second", "Generálási sebesség token/másodpercben"),
    "prompt_tok_s": ("Prompt processing speed in tokens per second", "Prompt-feldolgozási sebesség token/másodpercben"),
    "vram_peak_mib": ("Peak VRAM in MiB during the job", "Csúcs VRAM MiB-ben a job alatt"),
    "vram_delta_mib": ("VRAM the load added, in MiB", "A betöltés által hozzáadott VRAM MiB-ben"),
    "vram_before_mib": ("VRAM in use before the load, in MiB", "Használt VRAM a betöltés előtt, MiB-ben"),
    "near_vram_limit": ("true when the peak was near the VRAM limit", "igaz, ha a csúcs közel volt a VRAM-limithez"),
    "repeats": ("Number of repeated measurements", "Az ismételt mérések száma"),
    "job_s": ("Seconds the whole job took", "A teljes job másodpercei"),
    "finished": ("Time the job finished", "A job befejezésének ideje"),
    "est_s": ("Estimated seconds of one request (see --in-tokens, --out-tokens); empty when not ok",
              "Egy kérés becsült másodperce (lásd --in-tokens, --out-tokens); üres, ha nem ok"),
    "flags": ("Warning flags of the job (spill?, unstable) or of the attempt", "A job figyelmeztető jelzései (spill?, unstable), illetve a próbálkozásé"),
    "pareto": ("true when no other configuration of the model is faster and smaller", "igaz, ha a modell egyetlen más konfigurációja sem gyorsabb és kisebb"),
    "excluded": ("true when the run or model is excluded; empty until exclusions exist", "igaz, ha a futás vagy modell ki van zárva; üres, amíg nincs kizárás"),
    "exclusion_reason": ("Reason of the exclusion", "A kizárás oka"),
    "task": ("Task id", "Feladat azonosítója"),
    "attempt": ("Attempt number of the task", "A feladat próbálkozásának száma"),
    "passed": ("true when the attempt passed the checks of the task", "igaz, ha a próbálkozás megfelelt a feladat ellenőrzéseinek"),
    "primary": ("Primary failure category; empty when passed", "Elsődleges hibakategória; üres, ha sikeres"),
    "subcode": ("Subcode of the primary category", "Az elsődleges kategória alkódja"),
    "level": ("Level of the category: structural, behavioural or outcome", "A kategória szintje: structural, behavioural vagy outcome"),
    "rule": ("Rule that decided the category", "A kategóriát eldöntő szabály"),
    "evidence_seq": ("Sequence number of the trace event that decided the category", "A kategóriát eldöntő trace-esemény sorszáma"),
    "silent": ("true when the failure was not reported in the answer", "igaz, ha a hibát a válasz nem jelezte"),
    "tools_called": ("Tools the model called, in order", "A modell által hívott eszközök sorrendben"),
    "rounds": ("Rounds of the attempt", "A próbálkozás menetei"),
    "tool_calls": ("Number of tool calls", "Az eszközhívások száma"),
    "limits_hit": ("Limits the attempt reached", "A próbálkozás által elért limitek"),
    "seconds": ("Seconds the attempt took", "A próbálkozás másodpercei"),
    "context": ("Context length of the agent run", "Az agent futás kontextushossza"),
    "temperature": ("Sampling temperature", "Mintavételi hőmérséklet"),
    "top_p": ("Sampling top_p", "Mintavételi top_p"),
    "top_k": ("Sampling top_k", "Mintavételi top_k"),
    "min_p": ("Sampling min_p", "Mintavételi min_p"),
    "repeat_penalty": ("Sampling repeat penalty", "Mintavételi ismétlésbüntetés"),
    "sampling_profile": ("Id of the sampling profile and its source", "A mintavételi profil azonosítója és forrása"),
    "answer": ("Final answer of the model; shortened above 1000 characters", "A modell végső válasza; 1000 karakter fölött rövidítve"),
    "error": ("Error text of the attempt; shortened above 1000 characters", "A próbálkozás hibaszövege; 1000 karakter fölött rövidítve"),
    "trace": ("Path of the trace file of the attempt", "A próbálkozás trace-fájljának útvonala"),
    "attempts": ("Scored attempts", "Értékelt próbálkozások"),
    "pass_rate": ("Share of passed attempts", "A sikeres próbálkozások aránya"),
    "wilson_low": ("Lower end of the 95 % Wilson interval of the pass rate", "A sikerarány 95 %-os Wilson-intervallumának alsó vége"),
    "wilson_high": ("Upper end of the 95 % Wilson interval of the pass rate", "A sikerarány 95 %-os Wilson-intervallumának felső vége"),
    "silent_failures": ("Failed attempts the answer did not report", "Azok a sikertelen próbálkozások, amelyeket a válasz nem jelzett"),
    "top_category": ("Most frequent primary failure category", "A leggyakoribb elsődleges hibakategória"),
    "recommended_config": ("Fastest configuration of the model (est_s)", "A modell leggyorsabb konfigurációja (est_s)"),
    "recommended_context": ("Context length of the recommended configuration", "Az ajánlott konfiguráció kontextushossza"),
    "category": ("Failure category", "Hibakategória"),
    "count": ("Number of failed attempts", "Sikertelen próbálkozások száma"),
    "seq": ("Sequence number of the event in the trace", "Az esemény sorszáma a trace-ben"),
    "event": ("Event type", "Az esemény típusa"),
    "data": ("The event as JSON; shortened above 1000 characters", "Az esemény JSON-ként; 1000 karakter fölött rövidítve"),
    "gpu": ("GPU name", "A GPU neve"),
    "vram_total_mib": ("Total VRAM in MiB", "Összes VRAM MiB-ben"),
    "lmstudio_app": ("LM Studio version", "LM Studio verziója"),
    "sdk": ("LM Studio SDK version", "LM Studio SDK verziója"),
    "harness": ("Harness version", "A harness verziója"),
    "os": ("Operating system", "Operációs rendszer"),
    "python": ("Python version", "Python-verzió"),
    "node": ("Node.js version", "Node.js-verzió"),
    "id": ("Identifier", "Azonosító"),
    "description": ("English description", "Angol leírás"),
    "description_hu": ("Hungarian description", "Magyar leírás"),
    "table": ("Table", "Tábla"),
    "column": ("Column identifier", "Oszlopazonosító"),
}
SETTING_TEXT = ("Load setting `{}` of the job", "A job `{}` betöltési beállítása")

# table -> fixed columns; the setting columns of sweep_jobs are added from the rows (EX-03)
FIXED = {
    "runs": ["run", "kind", "state", "started", "done", "total", "partial"],
    "environment": ["run", "gpu", "vram_total_mib", "driver", "lmstudio_app", "runtime", "sdk", "harness", "os",
                    "python", "node"],
    "summary": ["run", "kind", "model", "state", "recommended_config", "recommended_context", "est_s",
                "vram_peak_mib", "attempts", "passed", "pass_rate", "wilson_low", "wilson_high", "silent_failures",
                "top_category", "excluded", "exclusion_reason"],
    "sweep_jobs": ["run", "kind", "model", "job_id", "config", "SETTINGS", "status", "runtime", "driver",
                   "app_version", "load_s", "ttft_s", "decode_tok_s", "prompt_tok_s", "vram_peak_mib",
                   "vram_delta_mib", "vram_before_mib", "near_vram_limit", "repeats", "job_s", "finished", "est_s",
                   "flags", "pareto", "excluded", "exclusion_reason"],
    "agent_attempts": ["run", "kind", "model", "task", "attempt", "status", "passed", "primary", "subcode", "level",
                       "rule", "evidence_seq", "silent", "flags", "tools_called", "rounds", "tool_calls",
                       "limits_hit", "seconds", "context", "temperature", "top_p", "top_k", "min_p",
                       "repeat_penalty", "sampling_profile", "answer", "error", "trace", "excluded",
                       "exclusion_reason"],
    "failure_categories": ["run", "model", "category", "count"],
    "events": ["run", "model", "task", "attempt", "seq", "event", "data"],
    "rules": ["id", "description", "description_hu"],
}

TEXT = {
    "en": {
        "title": "Export of {runs}", "partial": "PARTIAL RESULTS: {detail}. Do not read them as finished runs.",
        "partial_run": "run {run} is {state} ({done}{of} {unit})", "jobs": "jobs", "attempts": "attempts",
        "recommend": "{model}: the fastest configuration is {config} at context {ctx}, about {est} s per request, "
                     "peak VRAM {vram} MiB{alt}",
        "alt": "; an unflagged alternative is {alt}", "pass": "{model}: {passed} of {n} attempts passed "
        "({rate} %, 95 % interval {lo}–{hi} %), {silent} silent failure(s){top}",
        "top": ", most frequent category {cat}", "failed_jobs": "{n} job(s) of run {run} failed",
        "runs": "Runs", "environment": "Environment", "summary": "Summary", "conclusions": "Conclusions",
        "none": "none", "meta": "Export schema version {v}, bench {b}, taxonomy version {t}, exported {d}.",
        "excluded_none": "Exclusions are not available yet; no run or model is excluded.",
    },
    "hu": {
        "title": "{runs} exportja", "partial": "RÉSZLEGES EREDMÉNYEK: {detail}. Ne olvasd befejezett futásként.",
        "partial_run": "a(z) {run} futás állapota {state} ({done}{of} {unit})", "jobs": "job", "attempts": "próbálkozás",
        "recommend": "{model}: a leggyorsabb konfiguráció {config}, {ctx} kontextussal, kb. {est} s kérésenként, "
                     "csúcs VRAM {vram} MiB{alt}",
        "alt": "; jelzés nélküli alternatíva: {alt}", "pass": "{model}: {n} próbálkozásból {passed} sikeres "
        "({rate} %, 95 %-os intervallum {lo}–{hi} %), {silent} csendes hiba{top}",
        "top": ", leggyakoribb kategória: {cat}", "failed_jobs": "A(z) {run} futás {n} jobja sikertelen",
        "runs": "Futások", "environment": "Környezet", "summary": "Összegzés", "conclusions": "Következtetések",
        "none": "nincs", "meta": "Export séma verzió {v}, bench {b}, taxonómia verzió {t}, exportálva {d}.",
        "excluded_none": "A kizárások még nem érhetők el; egyetlen futás vagy modell sincs kizárva.",
    },
}


# ---------------------------------------------------------------- helpers

def shorten(value, limit=TEXT_LIMIT):
    """EX-10: a text longer than the limit is cut and says so."""
    if isinstance(value, str) and len(value) > limit:
        return value[:limit] + f"… [shortened from {len(value)} characters]"
    return value


def cell(value):
    """A value as it is written in a csv cell or a md table."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def describe_column(column, setting_columns=()):
    if column in COLUMNS:
        return COLUMNS[column]
    if column in setting_columns:
        return tuple(t.format(column) for t in SETTING_TEXT)
    return None


def _exclusion(run, model):
    """RA is not implemented yet: nothing is excluded (EX-15)."""
    return None, None


def _table(name, columns, rows, setting_columns=()):
    meta = []
    for c in columns:
        d = describe_column(c, setting_columns)
        meta.append({"id": c, "description": d[0] if d else None, "description_hu": d[1] if d else None})
    return {"name": name, "columns": meta, "rows": rows}


def expand(run_ids):
    """The given ids with a sequence replaced by its two runs; every id must be a known run."""
    known = runs._ids()
    out = []
    for rid in run_ids:
        if rid not in known:
            raise CoreError(f"no run {rid}; see `bench runs`")
        item = runs.describe(rid, known[rid])
        if item["kind"] == "sequence":
            children = [c for c in (item.get("sweep_run"), item.get("agent_run")) if c]
            if not children:
                raise CoreError(f"sequence {rid} has no runs yet")
            out += [c for c in children if c not in out]
        elif rid not in out:
            out.append(rid)
    return out, known


def run_info(run_id, kind_hint):
    item = runs.describe(run_id, kind_hint)
    return {"run": run_id, "kind": item["kind"], "state": item["state"], "started": item["started"],
            "done": item["done"], "total": item["total"], "partial": item["state"] != "done"}


# ---------------------------------------------------------------- the data model

def _sweep_rows(run_id, in_tokens, out_tokens):
    path = ROOT / "results" / f"sweep_{run_id}.jsonl"
    rows = evaluate.load_rows(path) if path.is_file() else []
    analysis = evaluate.analyze(rows, in_tokens, out_tokens)
    entries = {(m, e["config"]): e for m, es in analysis.items() for e in es}
    return rows, analysis, entries


def _agent_rows(run_id):
    from . import agent, agent_report  # late: agent imports this package
    path = ROOT / "results" / f"agent_{run_id}.jsonl"
    if not path.is_file():
        raise CoreError(f"run {run_id} has no result file")
    rows, tasks = agent_report.load_rows(run_id)
    return agent_report.rejudge(rows, tasks, agent.read_events, agent.evaluate_attempt), tasks


def build(run_ids, with_events=False, in_tokens=2000, out_tokens=500):
    """The data model of an export. Raises CoreError (exit code 2) for an unknown or a running run (EX-19)."""
    from . import agent_report
    ids, known = expand(run_ids)
    infos = [run_info(r, known[r]) for r in ids]
    for info in infos:
        if info["state"] in RUNNING:
            raise CoreError(f"run {info['run']} is running; export it when it has finished or after pausing it")
    jobs, attempts, events, summary, categories, env = [], [], [], [], [], []
    setting_columns, conclusions = [], []
    tasks_hashes = set()
    for info in infos:
        rid = info["run"]
        if info["kind"] == "sweep":
            rows, analysis, entries = _sweep_rows(rid, in_tokens, out_tokens)
            for r in rows:
                e = entries.get((r["model"], r["config"]), {})
                s = r.get("settings") or {}
                for k in s:
                    if k not in setting_columns:
                        setting_columns.append(k)
                ex, why = _exclusion(rid, r["model"])
                jobs.append({"run": rid, "kind": "sweep", "model": r["model"], "job_id": evaluate.row_key(r),
                             "config": r.get("config"), **{f"__s_{k}": v for k, v in s.items()},
                             "status": r.get("status"), "runtime": r.get("runtime"), "driver": r.get("driver"),
                             "app_version": r.get("app_version"), "load_s": r.get("load_s"),
                             "ttft_s": r.get("ttft_s"), "decode_tok_s": r.get("decode_tok_s"),
                             "prompt_tok_s": r.get("prompt_tok_s"), "vram_peak_mib": r.get("vram_peak_mib"),
                             "vram_delta_mib": r.get("vram_delta_mib"), "vram_before_mib": r.get("vram_before_mib"),
                             "near_vram_limit": r.get("near_vram_limit"), "repeats": len(r.get("runs") or []) or None,
                             "job_s": r.get("job_s"), "finished": r.get("finished"), "est_s": e.get("est_s"),
                             "flags": e.get("flags") or [], "pareto": e.get("pareto"), "excluded": ex,
                             "exclusion_reason": why})
                env.append((rid, r.get("env") or {}))
            recs = evaluate.recommendations(analysis)
            for model in analysis:
                mine = [x for x in recs if x["model"] == model]
                best = min(mine, key=lambda x: x["est_s"]) if mine else None
                entry = entries.get((model, best["config"])) if best else None
                ex, why = _exclusion(rid, model)
                summary.append({"run": rid, "kind": "sweep", "model": model, "state": info["state"],
                                "recommended_config": best and best["config"],
                                "recommended_context": best and best["ctx"], "est_s": best and best["est_s"],
                                "vram_peak_mib": entry and entry.get("vram_peak"), "excluded": ex,
                                "exclusion_reason": why, "_alt": best and best["alternative"]})
            failed = sum(1 for r in rows if r.get("status") != "ok")
            if failed:
                conclusions.append(("failed_jobs", {"run": rid, "n": failed}))
        else:
            rows, tasks = _agent_rows(rid)
            models = agent_report.summarize(rows, tasks)
            for r in rows:
                ex, why = _exclusion(rid, r.get("model"))
                samp = r.get("sampling") or {}
                ev = r.get("evidence") or {}
                tasks_hashes.add(r.get("tasks_hash"))
                attempts.append({"run": rid, "kind": "agent", "model": r.get("model"), "task": r.get("task"),
                                 "attempt": r.get("attempt"), "status": r.get("status"), "passed": r.get("passed"),
                                 "primary": r.get("primary"), "subcode": r.get("subcode"), "level": r.get("level"),
                                 "rule": ev.get("rule"), "evidence_seq": ev.get("seq"), "silent": r.get("silent"),
                                 "flags": r.get("flags") or [], "tools_called": r.get("tools_called") or [],
                                 "rounds": r.get("rounds"), "tool_calls": r.get("tool_calls"),
                                 "limits_hit": r.get("limits_hit") or [], "seconds": r.get("seconds"),
                                 "context": r.get("context"), "temperature": samp.get("temperature"),
                                 "top_p": samp.get("topP"), "top_k": samp.get("topK"), "min_p": samp.get("minP"),
                                 "repeat_penalty": samp.get("repeatPenalty"),
                                 "sampling_profile": (samp.get("source") or "").split(":")[0] or None,
                                 "answer": shorten(r.get("answer")), "error": shorten(r.get("error")),
                                 "trace": r.get("trace"), "excluded": ex, "exclusion_reason": why})
                env.append((rid, r.get("env") or {}))
                if with_events and r.get("trace"):
                    from . import agent
                    for e in agent.read_events(r["trace"]):
                        events.append({"run": rid, "model": r.get("model"), "task": r.get("task"),
                                       "attempt": r.get("attempt"), "seq": e.get("seq"), "event": e.get("event"),
                                       "data": shorten(json.dumps(e, ensure_ascii=False))})
            for model, s in models.items():
                ex, why = _exclusion(rid, model)
                top = max(s["categories"], key=s["categories"].get) if s["categories"] else None
                lo, hi = s["wilson95"]
                summary.append({"run": rid, "kind": "agent", "model": model, "state": info["state"],
                                "attempts": s["attempts"], "passed": s["passed"], "pass_rate": s["pass_rate"],
                                "wilson_low": lo, "wilson_high": hi, "silent_failures": s["silent"],
                                "top_category": top, "excluded": ex, "exclusion_reason": why})
                for cat, n in sorted(s["categories"].items(), key=lambda x: -x[1]):
                    categories.append({"run": rid, "model": model, "category": cat, "count": n})
                for note in s["notes"]:
                    conclusions.append(("note", {"model": model, "text": note}))
    sweeps_cols = [c for c in FIXED["sweep_jobs"]]
    i = sweeps_cols.index("SETTINGS")
    sweeps_cols[i:i + 1] = setting_columns
    for row in jobs:  # the setting columns, in the order the settings first appeared
        for k in setting_columns:
            row[k] = row.pop(f"__s_{k}", None)
        for k in [x for x in row if x.startswith("__s_")]:
            del row[k]
    envs, seen = [], set()
    for rid, e in env:
        key = (rid, tuple(sorted((k, str(v)) for k, v in e.items())))
        if key not in seen:
            seen.add(key)
            envs.append({"run": rid, **{k: e.get(k) for k in FIXED["environment"][1:]}})
    tables = {"runs": _table("runs", FIXED["runs"], infos), "environment": _table("environment", FIXED["environment"], envs),
              "summary": _table("summary", FIXED["summary"], [{k: v for k, v in r.items() if k != "_alt"} for r in summary])}
    if jobs:
        tables["sweep_jobs"] = _table("sweep_jobs", sweeps_cols, jobs, setting_columns)
    if attempts:
        tables["agent_attempts"] = _table("agent_attempts", FIXED["agent_attempts"], attempts)
        tables["failure_categories"] = _table("failure_categories", FIXED["failure_categories"], categories)
    if with_events:
        tables["events"] = _table("events", FIXED["events"], events)
    tables["rules"] = _table("rules", FIXED["rules"], failures.rules_listing()["rules"])
    return {"export_schema_version": EXPORT_SCHEMA_VERSION, "tool_version": __version__,
            "taxonomy_version": failures.TAXONOMY_VERSION, "tasks_hash": sorted(h for h in tasks_hashes if h) or None,
            "exported": datetime.now().isoformat(timespec="seconds"), "runs": infos,
            "options": {"with_events": with_events, "in_tokens": in_tokens, "out_tokens": out_tokens},
            "conclusion_items": conclusions, "_summary_alt": {(r["run"], r["model"]): r.get("_alt") for r in summary},
            "tables": tables}


# ---------------------------------------------------------------- text of the summary (follows --lang)

def conclusions(model, lang):
    t = TEXT[lang]
    out = []
    alt = model["_summary_alt"]
    for r in model["tables"]["summary"]["rows"]:
        if r["kind"] == "sweep" and r.get("recommended_config"):
            a = alt.get((r["run"], r["model"]))
            out.append(f"[{r['run']}] " + t["recommend"].format(model=r["model"], config=r["recommended_config"],
                                             ctx=r["recommended_context"], est=r["est_s"],
                                             vram=r["vram_peak_mib"], alt=t["alt"].format(alt=a) if a else ""))
        elif r["kind"] == "agent" and r.get("attempts"):
            pct = lambda x: round(100 * x)  # noqa: E731
            out.append(f"[{r['run']}] " + t["pass"].format(model=r["model"], passed=r["passed"], n=r["attempts"],
                                        rate=pct(r["pass_rate"]), lo=pct(r["wilson_low"]), hi=pct(r["wilson_high"]),
                                        silent=r["silent_failures"],
                                        top=t["top"].format(cat=r["top_category"]) if r["top_category"] else ""))
    for kind, data in model["conclusion_items"]:
        out.append(t["failed_jobs"].format(**data) if kind == "failed_jobs" else f"{data['model']}: {data['text']}")
    return out


def partial_line(model, lang):
    t = TEXT[lang]
    parts = []
    for r in model["runs"]:
        if r["partial"]:
            unit = t["jobs"] if r["kind"] == "sweep" else t["attempts"]
            parts.append(t["partial_run"].format(run=r["run"], state=r["state"], done=r["done"],
                                                 of=f"/{r['total']}" if r["total"] else "", unit=unit))
    return t["partial"].format(detail="; ".join(parts)) if parts else None


# ---------------------------------------------------------------- writers

def write_csv(model, folder):
    files = []
    for name, table in model["tables"].items():
        path = folder / f"{name}.csv"
        buf = io.StringIO(newline="")
        w = csv.writer(buf, lineterminator="\r\n")
        cols = [c["id"] for c in table["columns"]]
        w.writerow(cols)
        for row in table["rows"]:
            w.writerow([cell(row.get(c)) for c in cols])
        path.write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))  # UTF-8 with a byte order mark (EX-12)
        files.append((path, name))
    return files


def public(model):
    return {k: v for k, v in model.items() if not k.startswith("_")}


def write_json(model, folder):
    doc = public(model)
    doc["tables"] = {n: {"columns": [{"id": c["id"], "description": c["description"]} for c in t["columns"]],
                         "rows": t["rows"]} for n, t in model["tables"].items()}
    doc.pop("conclusion_items", None)
    path = folder / "export.json"
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    return [(path, "all")]


def md_value(value):
    value = cell(value)
    return round(value, 3) if isinstance(value, float) else value


def md_table(columns, rows):
    head = "| " + " | ".join(columns) + " |"
    lines = [head, "|" + "---|" * len(columns)]
    for r in rows:
        lines.append("| " + " | ".join(str(cell(r.get(c))).replace("|", "\\|") for c in columns) + " |")
    return lines


def write_md(model, folder, lang):
    t = TEXT[lang]
    out = [f"# {t['title'].format(runs=', '.join(r['run'] for r in model['runs']))}", ""]
    line = partial_line(model, lang)
    if line:
        out += [f"**{line}**", ""]
    out += [t["meta"].format(v=model["export_schema_version"], b=model["tool_version"], t=model["taxonomy_version"],
                             d=model["exported"]), "", t["excluded_none"], ""]
    out += [f"## {t['conclusions']}", ""] + [f"- {c}" for c in conclusions(model, lang)] + [""]
    out += [f"## {t['summary']}", ""]
    for table in ("summary", "runs", "environment"):
        if table != "summary":
            out += [f"## {t[table]}", ""]
        cols = [c["id"] for c in model["tables"][table]["columns"]]
        out += md_table(cols, model["tables"][table]["rows"]) + [""]
    path = folder / "export.md"
    path.write_text("\n".join(out), encoding="utf-8")
    return [(path, "summary")]


XLSX_TEXT = {
    "en": {"about": "About", "runs": "Runs", "env": "Environment", "options": "Options of the export",
           "glossary": "Column glossary", "rules": "Failure rules", "conclusions": "Conclusions",
           "pass_chart": "Pass rate per model (95 % interval)", "speed_chart": "Estimated seconds against peak VRAM",
           "cat_chart": "Failed attempts per category", "cat_table": "Model by category", "table": "table",
           "version": "Export schema version", "tool": "bench version", "taxonomy": "Taxonomy version",
           "hash": "Task set hash", "exported": "Exported", "partial": "Partial run", "note": "Note",
           "x": "Estimated seconds", "y": "Peak VRAM (MiB)", "rate": "Pass rate"},
    "hu": {"about": "Leírás", "runs": "Futások", "env": "Környezet", "options": "Az export beállításai",
           "glossary": "Oszlopszótár", "rules": "Hibaszabályok", "conclusions": "Következtetések",
           "pass_chart": "Sikerarány modellenként (95 %-os intervallum)",
           "speed_chart": "Becsült másodperc a csúcs VRAM függvényében",
           "cat_chart": "Sikertelen próbálkozások kategóriánként", "cat_table": "Modell és kategória",
           "table": "tábla", "version": "Export séma verzió", "tool": "bench verzió", "taxonomy": "Taxonómia verzió",
           "hash": "Feladatkészlet hash", "exported": "Exportálva", "partial": "Részleges futás", "note": "Megjegyzés",
           "x": "Becsült másodperc", "y": "Csúcs VRAM (MiB)", "rate": "Sikerarány"},
}
SHEET_NAMES = {"summary": "Summary", "runs": "runs", "environment": "environment"}


def _xl_value(ws, row, col, value, fmt=None):
    """Numbers stay numeric cells, booleans boolean cells, lists and dicts JSON text (EX-08)."""
    if value is None:
        ws.write_blank(row, col, None, fmt)
    elif isinstance(value, bool):
        ws.write_boolean(row, col, value, fmt)
    elif isinstance(value, (int, float)):
        ws.write_number(row, col, value, fmt)
    elif isinstance(value, (list, dict)):
        ws.write_string(row, col, json.dumps(value, ensure_ascii=False), fmt)
    else:
        ws.write_string(row, col, str(value)[:32000], fmt)


def _xl_table(wb, ws, name, columns, rows, top=0):
    """A raw table as an Excel table with a filter and a frozen header row; returns the last data row (0-based)."""
    ids = [c["id"] for c in columns]
    for r, row in enumerate(rows, top + 1):
        for c, col in enumerate(ids):
            _xl_value(ws, r, c, row.get(col))
    last = top + max(len(rows), 1)
    ws.add_table(top, 0, last, len(ids) - 1, {"name": f"t_{name}", "columns": [{"header": i} for i in ids],
                                               "style": "Table Style Light 9", "autofilter": True})
    ws.set_column(0, len(ids) - 1, 16)
    return last


def write_xlsx(model, folder, lang):
    """The workbook (EX-06 to EX-09): About, Summary, Charts and one sheet per raw table. Layout only."""
    import xlsxwriter
    x = XLSX_TEXT[lang]
    t = TEXT[lang]
    path = folder / "export.xlsx"
    wb = xlsxwriter.Workbook(str(path))
    bold = wb.add_format({"bold": True})
    warn = wb.add_format({"bold": True, "font_color": "#9c0006", "bg_color": "#ffc7ce"})
    wrap = wb.add_format({"text_wrap": True, "valign": "top"})
    tables = model["tables"]
    about, summary, charts = wb.add_worksheet("About"), wb.add_worksheet("Summary"), wb.add_worksheet("Charts")
    raw = {}
    for name in ("sweep_jobs", "agent_attempts", "failure_categories", "events", "runs", "environment", "rules"):
        if name in tables:
            raw[name] = wb.add_worksheet(name)
    # raw tables first (the sheets above only refer to them)
    ranges = {}
    for name, ws in raw.items():
        table = tables[name]
        rows = table["rows"]
        if name == "sweep_jobs":  # one block of rows per run and model, so a chart series is one range
            rows = sorted(rows, key=lambda r: (r["run"], r["model"] or ""))
        ranges[name] = (_xl_table(wb, ws, name, table["columns"], rows), rows)
        ws.freeze_panes(1, 0)
    # Summary
    line = partial_line(model, lang)
    r = 0
    if line:
        summary.merge_range(0, 0, 0, 8, line, warn)
        r = 2
    summary.write(r, 0, x["conclusions"], bold)
    for i, text in enumerate(conclusions(model, lang), r + 1):
        summary.write(i, 0, text)
    top = r + len(conclusions(model, lang)) + 3
    _xl_table(wb, summary, "summary", tables["summary"]["columns"], tables["summary"]["rows"], top)
    summary.freeze_panes(top + 1, 0)
    # About
    row = 0
    for label, value in ((x["exported"], model["exported"]), (x["tool"], model["tool_version"]),
                         (x["version"], model["export_schema_version"]), (x["taxonomy"], model["taxonomy_version"]),
                         (x["hash"], ", ".join(model["tasks_hash"] or []) or None)):
        about.write(row, 0, label, bold)
        _xl_value(about, row, 1, value)
        row += 1
    about.write(row, 0, x["options"], bold)
    about.write(row, 1, json.dumps(model["options"]))
    row += 1
    about.write(row, 0, t["excluded_none"])
    row += 2
    for title, rows_, cols in ((x["runs"], tables["runs"]["rows"], [c["id"] for c in tables["runs"]["columns"]]),
                               (x["env"], tables["environment"]["rows"],
                                [c["id"] for c in tables["environment"]["columns"]])):
        about.write(row, 0, title, bold)
        row += 1
        for c, col in enumerate(cols):
            about.write(row, c, col, bold)
        for rr in rows_:
            row += 1
            for c, col in enumerate(cols):
                _xl_value(about, row, c, rr.get(col))
        row += 2
    about.write(row, 0, x["glossary"], bold)
    row += 1
    about.write_row(row, 0, [x["table"], "column", "description"], bold)
    key = "description" if lang == "en" else "description_hu"
    for name, table in tables.items():
        for c in table["columns"]:
            row += 1
            about.write_row(row, 0, [name, c["id"], c[key]])
    row += 2
    about.write(row, 0, x["rules"], bold)
    for rule in tables["rules"]["rows"]:
        row += 1
        about.write_row(row, 0, [rule["id"], rule["description" if lang == "en" else "description_hu"]])
    about.set_column(0, 0, 28)
    about.set_column(1, 2, 40)
    # Charts: native charts over the raw tables and a small helper table for the pass rates and the categories
    chart_row = 0
    if "sweep_jobs" in raw:
        cols = [c["id"] for c in tables["sweep_jobs"]["columns"]]
        xc, yc = cols.index("est_s"), cols.index("vram_peak_mib")
        last, rows = ranges["sweep_jobs"]
        ch = wb.add_chart({"type": "scatter"})
        start = 0
        while start < len(rows):
            end = start
            while end + 1 < len(rows) and (rows[end + 1]["run"], rows[end + 1]["model"]) == (rows[start]["run"], rows[start]["model"]):
                end += 1
            ch.add_series({"name": f"{rows[start]['model']} ({rows[start]['run']})",
                           "categories": ["sweep_jobs", start + 1, xc, end + 1, xc],
                           "values": ["sweep_jobs", start + 1, yc, end + 1, yc],
                           "marker": {"type": "circle", "size": 7}})
            start = end + 1
        ch.set_title({"name": x["speed_chart"]})
        ch.set_x_axis({"name": x["x"]})
        ch.set_y_axis({"name": x["y"]})
        charts.insert_chart(chart_row, 0, ch, {"x_scale": 1.4, "y_scale": 1.2})
        chart_row += 25
    agent_rows = [r_ for r_ in tables["summary"]["rows"] if r_["kind"] == "agent" and r_.get("attempts")]
    if agent_rows:
        charts.write(chart_row, 0, x["pass_chart"], bold)
        charts.write_row(chart_row + 1, 0, ["label", x["rate"], "plus", "minus"], bold)
        for i, r_ in enumerate(agent_rows, chart_row + 2):
            charts.write_row(i, 0, [f"{r_['model']} ({r_['run']})", r_["pass_rate"], r_["wilson_high"] - r_["pass_rate"],
                                    r_["pass_rate"] - r_["wilson_low"]])
        a, b = chart_row + 2, chart_row + 1 + len(agent_rows)
        ch = wb.add_chart({"type": "column"})
        ch.add_series({"name": x["rate"], "categories": ["Charts", a, 0, b, 0], "values": ["Charts", a, 1, b, 1],
                       "y_error_bars": {"type": "custom", "plus_values": ["Charts", a, 2, b, 2],
                                        "minus_values": ["Charts", a, 3, b, 3]}})
        ch.set_title({"name": x["pass_chart"]})
        ch.set_y_axis({"min": 0, "max": 1})
        ch.set_legend({"none": True})
        charts.insert_chart(a - 2, 6, ch, {"x_scale": 1.2})
        chart_row = b + 20
    cats = tables.get("failure_categories", {"rows": []})["rows"]
    if cats:
        labels = sorted({(c["run"], c["model"]) for c in cats})
        names = sorted({c["category"] for c in cats})
        charts.write(chart_row, 0, x["cat_table"], bold)
        charts.write_row(chart_row + 1, 0, ["label", *names], bold)
        for i, (rid, m) in enumerate(labels, chart_row + 2):
            charts.write(i, 0, f"{m} ({rid})")
            for j, n in enumerate(names, 1):
                charts.write_number(i, j, sum(c["count"] for c in cats if (c["run"], c["model"], c["category"]) == (rid, m, n)))
        a, b = chart_row + 2, chart_row + 1 + len(labels)
        charts.conditional_format(a, 1, b, len(names), {"type": "2_color_scale", "min_color": "#ffffff", "max_color": "#f8696b"})
        ch = wb.add_chart({"type": "column", "subtype": "stacked"})
        for j, n in enumerate(names, 1):
            ch.add_series({"name": ["Charts", chart_row + 1, j], "categories": ["Charts", a, 0, b, 0],
                           "values": ["Charts", a, j, b, j]})
        ch.set_title({"name": x["cat_chart"]})
        charts.insert_chart(chart_row, len(names) + 3, ch, {"x_scale": 1.2})
    charts.set_column(0, 0, 36)
    wb.close()
    return [(path, "workbook")]

# ---------------------------------------------------------------- availability and the command

def formats():
    """EX-18: every format with whether it can be written and, when not, why and how to fix it."""
    have = importlib.util.find_spec("xlsxwriter") is not None
    out = []
    for f in FORMATS:
        item = {"format": f, "available": True, "reason": None, "install": None, "language": f in LANG_FORMATS}
        if f == "xlsx" and not have:
            item.update(available=False, reason="XlsxWriter is not installed", install=XLSXWRITER_INSTALL)
        out.append(item)
    return {"formats": out}


def export(run_ids, fmt, out=None, lang=None, with_events=False, in_tokens=2000, out_tokens=500):
    """Writes the export and returns its manifest (EX-16). CoreError (exit code 2) for refused requests."""
    if fmt not in FORMATS:
        raise CoreError(f"unknown format {fmt!r}; choose one of {', '.join(FORMATS)}")
    if lang is not None and fmt not in LANG_FORMATS:  # EX-21
        raise CoreError(f"--lang applies only to the formats {', '.join(LANG_FORMATS)}; {fmt} is language-neutral")
    if lang is not None and lang not in LANGS:
        raise CoreError(f"unknown language {lang!r}; choose one of {', '.join(LANGS)}")
    status = next(f for f in formats()["formats"] if f["format"] == fmt)
    if not status["available"]:
        hint = f"; install it with: {status['install']}" if status["install"] else ""
        raise CoreError(f"the format {fmt} is not available: {status['reason']}{hint}")
    model = build(run_ids, with_events, in_tokens, out_tokens)
    folder = Path(out) if out else REPORT_DIR / f"export_{time.strftime('%Y%m%d_%H%M%S')}"
    folder.mkdir(parents=True, exist_ok=True)
    lang = lang or "en"
    files = {"csv": lambda: write_csv(model, folder), "json": lambda: write_json(model, folder),
             "md": lambda: write_md(model, folder, lang), "xlsx": lambda: write_xlsx(model, folder, lang)}[fmt]()
    return {"export_schema_version": EXPORT_SCHEMA_VERSION, "format": fmt, "language": lang if fmt in LANG_FORMATS else None,
            "runs": model["runs"], "partial": any(r["partial"] for r in model["runs"]),
            "files": [{"path": str(p), "table": t, "bytes": p.stat().st_size} for p, t in files]}
