"""The `bench` command line: argument parsing and output formatting only; every result comes from bench.core.

  bench run --grid configs/quick.json [--models a,b] [--dry-run]
  bench status [--watch] [--jobs]
  bench pause [--now]      wait; GPU is freed (model unloaded, a server started by the run stopped)
  bench resume             continue (same process if it is paused, otherwise restart from disk)
  bench resume --from 12   redo job 12 and everything after it
  bench resume --redo-failed
  bench stop [--now]       exit; can be resumed later, also after a reboot
  bench evaluate [--run]   rank the configurations of a finished sweep (offline)
  bench check              the machine check of a run, without measuring (exit code 1 if a run could not start)
  bench export <run>...    the tables of runs as xlsx, csv, md or json (EX-01)
  bench rules              every failure rule with its English and Hungarian description
  bench runs               every sweep and agent run with its state
  bench close <run>        mark an unfinished run as closed; it stays readable, it is never resumed
  bench agent run [--dry-run] | tasks [<name>] | report | show
  bench models refresh | list [--new] [--refresh] [--where]   the model registry (installed models, capability tags)
  bench commands           the whole command tree (CL-08); bench --version prints the program and harness versions

Exit codes of run and resume: 0 done or stopped by the user, 3 aborted, 2 unusable arguments.

--json (IF-01): every command that gives a result prints exactly one JSON document on standard output: the data of the
core function with `schema_version` at the top level, or {"schema_version": 1, "error": {"message", "code"}} with the
same exit code as without --json. Progress lines then go to standard error.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from bench import __version__
from bench.core import agent, check, export, failures, machine, progress, runs, sequence, sweep
from bench.core import models as registry
from bench.core.progress import CoreError
from bench.core.smoke import StepError


JSON_SCHEMA_VERSION = 1  # format of the --json output; part of every document


def say(text):
    print(text, flush=True)


def _plain(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (set, tuple)):
        return list(value)
    raise TypeError(f"not JSON serializable: {type(value).__name__}")


def to_json(data):
    return json.dumps({"schema_version": JSON_SCHEMA_VERSION, **data}, ensure_ascii=False, indent=1, default=_plain)


def out_json(data, code=0):
    print(to_json(data), flush=True)
    return code


def error_json(message, code):
    return out_json({"error": {"message": str(message), "code": code}}, code)


def json_mode(a):
    """With --json the progress lines go to standard error, so standard output holds only the JSON document."""
    if getattr(a, "json", False):
        progress.set_sink(lambda text: print(text, file=sys.stderr, flush=True))
        return True
    return False


def fmt_dur(s):
    s = int(max(0, s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


DESCRIPTION = ("measure and compare local LLMs in LM Studio: speed sweeps over load settings, an agent harness "
               "and the model registry")
EPILOG = ("Every command that gives a result accepts --json and then prints one JSON document. Exit codes of run and "
          "resume: 0 done or stopped by the user, 3 aborted, 2 unusable arguments. Help of a command: "
          "bench <command> --help.")

WHERE_HELP = ("capability filter on the model registry, comma separated terms that all must hold: name (true), !name "
              "(false), name=value; e.g. tool_use,!vision or architecture=qwen3. Selects from --models if given, "
              "otherwise from every registered model")


# ---------------------------------------------------------------- sweep commands
def status_text(st, show_jobs):
    """Formats sweep.run_status(); a sequence gets a line of its own above the run of its phase."""
    seq = st.get("sequence")
    if seq:
        state = "NOT RUNNING (process gone)" if seq["gone"] else seq["state"]
        head = (f"sequence {seq['run']}   state: {state.upper() if seq['alive'] else state}   phase: {seq['phase']}"
                f"   sweep {seq['sweep_run'] or '-'}, agent {seq['agent_run'] or '-'}")
        if seq["reason"] and not seq["alive"]:
            head += f"\nsequence reason: {seq['reason']}"
        if not st["run"]:
            return head + "\n(the run of this phase is starting)"
        return head + "\n" + status_text({**st, "sequence": None}, show_jobs)
    if not st["run"]:
        return "no run yet"
    if st["kind"] == "agent":
        state = "NOT RUNNING (process gone)" if st["gone"] else st["state"]
        out = [f"agent run {st['run']}   state: {state.upper() if st['alive'] else state}"]
        if st["current"]:
            c = st["current"]
            out.append(f"now: model {c['n']}/{st['total']} {c['model']} ({fmt_dur(c['elapsed_s'])})"
                       + (f", {c['phase']}" if c.get("phase") == agent.WAITING_PHASE else ""))
            if c.get("task"):
                out.append(f"     task {c['task']}, repeat {c['repeat']}")
            if c.get("attempts_total") is not None:
                out.append(f"     attempts of this model: {c['attempts_done']}/{c['attempts_total']}")
        if st.get("attempts_total") is not None:
            out.append(f"attempts of the run: {st['attempts_done']}/{st['attempts_total']} finished")
        if st.get("last_attempts"):
            out.append("last attempts (judged after their model):")
            for r in st["last_attempts"]:
                out.append(f"  {r['model'][:34]:34s} {r['task']:<22} {r['repeat']:>3}  {(r['status'] or '-'):<8} "
                           f"{r['rounds'] if r['rounds'] is not None else '-':>3} rounds  "
                           f"{r['seconds'] if r['seconds'] is not None else '-'} s")
        if st["reason"]:
            out.append(f"reason: {st['reason']}")
        if st["heartbeat_late_s"] is not None:
            out.append(f"warning: no heartbeat for {fmt_dur(st['heartbeat_late_s'])}, but the runner process "
                       f"(PID {st['pid']}) is still there")
        out += request_lines(st)
        out += ["", "commands: bench stop | details: bench agent report --run " + st["run"]]
        return "\n".join(out)
    state = "NOT RUNNING (process gone) -> `bench resume`" if st["gone"] else st["state"]
    total, done = st["total"], st["finished_jobs"]
    bar_n = int(30 * done / total) if total else 0
    out = [f"run {st['run']}   state: {state.upper() if st['alive'] else state}",
           f"[{'#' * bar_n}{'.' * (30 - bar_n)}] {done}/{total} jobs   failed: {st['failed']}"]
    if st["remaining_s"] is not None:
        out.append(f"estimated remaining: {fmt_dur(st['remaining_s'])} (from {st['ok_jobs']} finished jobs)")
    if st["current"]:
        c = st["current"]
        out.append(f"now: #{c['n']} {c['model']} / {c['config']} - {c['phase']} ({fmt_dur(c['elapsed_s'])})")
    if st["reason"]:
        out.append(f"reason: {st['reason']}")
    if st["warning"]:
        out.append(f"warning: {st['warning']}")
    for field, v in (st.get("env_change") or {}).items():  # IF-76
        out.append(f"environment changed, {field}: {v['plan']} -> {v['now']}")
    if st["heartbeat_late_s"] is not None:
        out.append(f"warning: no heartbeat for {fmt_dur(st['heartbeat_late_s'])}, but the runner process "
                   f"(PID {st['pid']}) is still there; if it stays like this, check the runner's window")
    if st["requested"]:
        r = st["requested"]
        out.append(f"requested: {r['cmd']}{' --now' if r['now'] else ' after the current job'}")
    out += request_lines(st)
    if show_jobs:
        out.append("")
        for j in st["jobs"]:
            out.append(f"{j['n']:3d} {(j['status'] or '-'):12s} {j['model']} / {j['config']}")
    elif st["last_results"]:
        out.append("")
        out.append("last results:")
        for r in st["last_results"]:
            out.append(f"  {r['model'][:34]:34s} {r['config']:12s} {r['status']:7s} "
                       f"vram+{r.get('vram_delta_mib', '-')}  decode {r.get('decode_tok_s', '-')} t/s"
                       + ("  NEAR VRAM LIMIT" if r.get("near_vram_limit") else ""))
    out.append("")
    out.append("commands: bench pause [--now] | bench resume | bench stop [--now] | bench status --jobs")
    return "\n".join(out)


def request_lines(st):
    """IF-14: the last request with its source, unless it is the run's own start."""
    r = st.get("last_request")
    if not r or (r["cmd"] == "run" and r["source"] in ("runner", None)):
        return []
    when = time.strftime("%H:%M:%S", time.localtime(r["ts"])) if r.get("ts") else "?"
    return [f"last request: {r['cmd']}{' --now' if r['now'] else ''} from {r['source'] or 'unknown'} at {when}"]


def cmd_run(a):
    if a.json:
        if a.dry_run:
            return out_json(sweep.plan_run(a.grid, a.models, a.where))
        result = sweep.start_run(a.grid, a.models, {k: getattr(a, k) for k in sweep.RUN_OPTIONS}, a.where)
        return out_json(result, result["exit_code"])
    say(sweep.stamp(f"grid: {a.grid}"))
    if a.dry_run:
        plan = sweep.plan_run(a.grid, a.models, a.where)
        for j in plan["jobs"]:
            print(f"{j['n']:3d} {j['model']} / {j['config']}")
        print(f"{len(plan['jobs'])} jobs (dry run, nothing started)")
        if plan["warning"]:
            say(sweep.stamp(f"WARNING: {plan['warning']}"))
        return 0
    return sweep.start_run(a.grid, a.models, {k: getattr(a, k) for k in sweep.RUN_OPTIONS}, a.where)["exit_code"]


def cmd_resume(a):
    result = sweep.resume_run(a.run, a.from_job, a.redo_failed, a.allow_env_change, a.source)
    if a.json:
        return out_json(result, result["exit_code"])
    if result["message"]:
        say(sweep.stamp(result["message"]))
    return result["exit_code"]


def cmd_status(a):
    if a.json:
        if a.watch:
            raise CoreError("--watch cannot be combined with --json (one JSON document per call); call status --json "
                            "repeatedly instead")
        return out_json(sweep.run_status(a.jobs, a.run))
    try:
        finished_reads = 0
        while True:
            st = sweep.run_status(a.jobs, a.run)
            if a.watch:
                os.system("cls" if os.name == "nt" else "clear")
            say(status_text(st, a.jobs))
            finished_reads = finished_reads + 1 if st["finished"] else 0
            if not a.watch or finished_reads >= 2:  # one odd reading must not end the view
                return 0
            time.sleep(3)
    except KeyboardInterrupt:
        return 0


def cmd_control(a):
    try:
        result = sweep.request_control(a.cmd, a.now, a.source)
    except CoreError as e:
        if a.json:
            return error_json(e, e.code)
        print(e)
        return e.code
    if a.json:
        return out_json(result)
    if result["kind"] == "sequence":
        print(f"{a.cmd} requested for sequence {result['run']} ({result['phase']} phase"
              + (", now)" if a.now else ", after the current job)" if result["phase"] != "agent" else ")"))
    elif result["kind"] == "agent":
        print(f"stop requested for agent run {result['run']}: the current attempt stops, no further model starts")
    else:
        print(f"{a.cmd} requested ({'now' if a.now else 'after the current job'})")
    return 0


def cmd_evaluate(a):
    result = sweep.evaluate_run(a.run, a.in_tokens, a.out_tokens, write=not a.no_write)
    if a.json:
        return out_json(result)
    text = result["text"]
    print(text.split("\n## ", 2)[0])
    print("## " + text.split("\n## ", 2)[1])
    print(f"full report: {result['path']}" if result["path"] else "report not written (--no-write)")
    return 0


def cmd_check(a):
    result = check.machine_check(a.min_free_mib, a.max_util)
    code = 0 if result["ready"] else 1
    if a.json:
        return out_json(result, code)
    for f in result["findings"]:
        print(f"{f['level'].upper():5s} {f['check']:<14} {f['detail']}")
    print("ready for a run" if result["ready"] else "NOT ready for a run")
    return code


def cmd_export(a):
    if a.list_formats:
        result = export.formats()
        if a.json:
            return out_json(result)
        for f in result["formats"]:
            note = "" if f["available"] else f"  NOT available: {f['reason']}" + (f"; install: {f['install']}" if f["install"] else "")
            print(f"{f['format']:<5}{note}")
        return 0
    if not a.runs or not a.format:
        raise CoreError("give at least one run id and --format (or --list-formats)")
    result = export.export(a.runs, a.format, a.out, a.lang, a.with_events, a.in_tokens, a.out_tokens)
    if a.json:
        return out_json(result)
    if result["partial"]:
        say("note: at least one run is not finished; the export marks its results as partial")
    for f in result["files"]:
        print(f"{f['path']}  ({f['table']}, {f['bytes']} bytes)")
    return 0


def cmd_rules(a):
    result = failures.rules_listing()
    if a.json:
        return out_json(result)
    for r in result["rules"]:
        print(f"{r['id']}: {r['description']}")
        print(f"  {r['description_hu']}")
    return 0


def cmd_runs(a):
    result = runs.list_runs()
    if a.json:
        return out_json(result)
    print(f"{'run':<16} {'kind':<8} {'state':<9} {'started':<20} done")
    for r in result["runs"]:
        done = f"{r['done']}/{r['total']}" if r["total"] else str(r["done"])
        unit = {"sweep": "jobs", "sequence": "runs"}.get(r["kind"], "attempts")
        extra = ""
        if r["kind"] == "sequence":
            extra = f"  phase {r['phase'] or '-'}: sweep {r['sweep_run'] or '-'}, agent {r['agent_run'] or '-'}"
        elif r.get("parent"):
            extra = f"  in sequence {r['parent']}"
        print(f"{r['run']:<16} {r['kind']:<8} {r['state']:<9} {(r['started'] or '-'):<20} {done} {unit}{extra}")
    print(f"{len(result['runs'])} run(s)")
    return 0


def cmd_grids(a):
    result = sweep.list_grids()
    if a.json:
        return out_json(result)
    for g in result["grids"]:
        mark = "*" if g["default"] else " "
        if g["problem"]:
            print(f"{mark} {g['name']:<22} refused: {g['problem']}")
            continue
        jobs = f"{g['jobs']} jobs" if g["jobs"] is not None else "jobs: -"
        models = f"{g['models']} models" if g["models"] else "no model list"
        note = f"  ({g['note']})" if g["note"] and g["models"] else ""
        print(f"{mark} {g['name']:<22} {jobs:<10} {models}, {g['configs']} configs{note}")
    print(f"{len(result['grids'])} grid(s) in configs/; * = the default of `bench run`")
    return 0


def cmd_close(a):
    result = runs.close_run(a.run, a.reason)
    if a.json:
        return out_json(result)
    if result["already_closed"]:
        print(f"run {a.run} was already closed")
    else:
        print(f"run {a.run} closed (was {result['closed_from']}); its files stay, it is never resumed")
    return 0


def add_sweep_commands(sub):
    """The sweep and run commands of `bench`."""
    r = command(sub, "run", "start a sweep: measure every model of the grid with every load configuration")
    add_sweep_options(r, "list the jobs of the run without starting anything")
    s = command(sub, "status", "the state of the active run (sweep, agent or sequence), otherwise of the latest sweep")
    option(s, "--run", help="run id (see `bench runs`); its state with the same fields, active or not (WEB-31)",
           rule="the active run, otherwise the latest sweep")
    s.add_argument("--watch", action="store_true", help="refresh every 3 s until no runner is alive")
    s.add_argument("--jobs", action="store_true", help="list every job of the sweep with its status")
    for name, text in (("pause", "ask the running sweep to pause; the GPU is freed (model unloaded, a server "
                                 "started by the run stopped)"),
                       ("stop", "ask the active run to stop; a sweep can be resumed later, also after a reboot")):
        p = command(sub, name, text)
        p.add_argument("--now", action="store_true", help=f"{name} at once instead of after the current job")
        add_source_option(p)
    m = command(sub, "resume", "continue a sweep or a sequence: the same process if it is paused, otherwise restart "
                               "it from disk")
    option(m, "--run", help="run id (see `bench runs`)", rule="the latest sweep")
    m.add_argument("--from", dest="from_job", type=int, metavar="N", help="redo job N and every job after it")
    m.add_argument("--redo-failed", action="store_true", help="measure the failed jobs again")
    m.add_argument("--allow-env-change", action="store_true",
                   help="continue even if the runtime or driver differs from the one the run started with")
    add_source_option(m)
    e = command(sub, "evaluate", "rank configurations of a finished sweep (offline)")
    option(e, "--run", help="run id (see `bench runs`)", rule="the latest sweep")
    e.add_argument("--in-tokens", type=int, default=2000,
                   help="prompt tokens of the request the ranking estimates the time of")
    e.add_argument("--out-tokens", type=int, default=500,
                   help="generated tokens of the request the ranking estimates the time of")
    e.add_argument("--no-write", action="store_true", help="print the evaluation without writing the report file")
    c = command(sub, "check", "the machine check of a run, without measuring (IF-20)")
    add_check_options(c)
    x = command(sub, "export", "the tables of one or more runs as xlsx, csv, md or json (EX-01)")
    x.add_argument("runs", nargs="*", help="run ids (see `bench runs`); a sequence id stands for its two runs")
    x.add_argument("--format", choices=export.FORMATS, help="the file format")
    option(x, "--out", help="the folder to write into", rule="a new folder report/export_<time>")
    x.add_argument("--lang", choices=export.LANGS, help="language of the summary text (xlsx and md only; default en)")
    x.add_argument("--with-events", action="store_true", help="also export the events of the traces (large)")
    x.add_argument("--in-tokens", type=int, default=2000,
                   help="prompt tokens of the request the estimated seconds refer to")
    x.add_argument("--out-tokens", type=int, default=500,
                   help="generated tokens of the request the estimated seconds refer to")
    x.add_argument("--list-formats", action="store_true",
                   help="list the formats with their availability instead of exporting")
    command(sub, "rules", "every failure rule with its English and Hungarian description (IF-66)")
    command(sub, "runs", "every sweep, agent run and sequence with its state (IF-21, IF-42)")
    command(sub, "grids", "every grid file of configs/ with its number of jobs, or why a run would refuse it (WEB-32)")
    x = command(sub, "close", "mark an unfinished run or sequence as closed (IF-22, IF-48)")
    x.add_argument("run", help="run id (see `bench runs`)")
    x.add_argument("--reason", help="why the run is closed (kept in its status)")


def add_source_option(parser):
    """WEB-30: who asks (IF-14); the web server runs the command line with `--source web`."""
    parser.add_argument("--source", choices=("cli", "web"), default="cli",
                        help="the source recorded with the request: the command line or the web interface")


def add_sweep_options(r, dry_run_help):
    """The options of `bench run`; `bench sequence` has the same ones for its sweep part (IF-34)."""
    option(r, "--grid", default=sweep.default_grid(), help="grid file with the models and load configurations",
           rule="configs/quick.local.json if it exists, else configs/quick.json")
    option(r, "--models", help="comma separated model keys", rule="the models of the grid")
    r.add_argument("--where", help=WHERE_HELP)
    r.add_argument("--dry-run", action="store_true", help=dry_run_help)
    r.add_argument("--repeats", type=int, default=2, help="measurements per job")
    r.add_argument("--gen-tokens", type=int, default=200, help="tokens generated per measurement")
    r.add_argument("--prompt-lines", type=int, default=60, help="lines of the generated test prompt")
    r.add_argument("--load-timeout", type=int, default=240, help="seconds allowed for loading a model")
    r.add_argument("--gen-timeout", type=int, default=180,
                   help="seconds allowed for one generation, in total and between two chunks")
    add_check_options(r)
    r.add_argument("--busy-retry", dest="busy_retry_s", type=int, default=sweep.BUSY_RETRY_S,
                   help="seconds between automatic re-checks while paused for a busy GPU (0: wait for resume)")


# ---------------------------------------------------------------- sequence (IF-34 to IF-48)
AGENT_PREFIX = "--agent-"
AGENT_NOT_COPIED = ("help", "json", "dry_run")  # options of the whole command, not of the agent part


def agent_run_options():
    """The options of `bench agent run` that the agent part of `bench sequence` takes, read from its parser."""
    run = next(p for name, p, _ in subcommands(agent_parser()) if name == "run")
    return [a for a in options(run) if a.dest not in AGENT_NOT_COPIED]


def add_sequence_command(sub):
    """IF-34, IF-38: the options of `bench run` for the sweep part, and the options of `bench agent run` with the
    prefix --agent- for the agent part, generated from the agent parser so the two cannot drift apart."""
    q = command(sub, "sequence", "start a sweep and, when it is done, an agent run, with one start; one process holds "
                                 "the GPU for both (IF-34)")
    q.description += (". The sweep part needs --grid, --models or --where, the agent part --agent-model, "
                      "--agent-models, --agent-where or --agent-scripted (IF-37)")
    add_sweep_options(q, "print the plans of the sweep and of the agent run without starting anything (IF-39)")
    q.set_defaults(grid=None)  # IF-37: the sweep part counts as given only with --grid, --models or --where
    agent_flags = {f for a in agent_run_options() for f in a.option_strings if f.startswith("--")}

    def prefixed(text):  # the texts name the agent options by their names in this command
        return text and re.sub(r"--[a-z][a-z-]*", lambda m: AGENT_PREFIX + m.group(0)[2:]
                               if m.group(0) in agent_flags else m.group(0), text)

    for a in agent_run_options():
        copy = __import__("copy").copy(a)
        copy.option_strings = [AGENT_PREFIX + f[2:] for f in a.option_strings if f.startswith("--")]
        copy.dest = "agent_" + a.dest
        copy.help = "agent part: " + (prefixed(a.help) or "")
        if getattr(a, "default_rule", None):
            copy.default_rule = prefixed(a.default_rule)
        if copy.metavar is None and copy.nargs != 0:
            copy.metavar = a.dest.upper()
        q._add_action(copy)


def sequence_parts(a):
    """The sweep part and the options object of the agent part of `bench sequence`."""
    sweep_part = {"grid": a.grid, "models": a.models, "where": a.where,
                  **{k: getattr(a, k) for k in sweep.RUN_OPTIONS}}
    agent_opts = argparse.Namespace(**{o.dest: getattr(a, "agent_" + o.dest) for o in agent_run_options()})
    return sweep_part, agent_opts


def cmd_sequence(a):
    sweep_part, agent_opts = sequence_parts(a)
    if a.dry_run:
        plan = sequence.plan_sequence(sweep_part, agent_opts)
        if a.json:
            return out_json(plan)
        print(f"sweep part: grid {plan['sweep']['grid']}")
        for j in plan["sweep"]["jobs"]:
            print(f"{j['n']:3d} {j['model']} / {j['config']}")
        print(f"{len(plan['sweep']['jobs'])} jobs")
        if plan["sweep"]["warning"]:
            say(sweep.stamp(f"WARNING: {plan['sweep']['warning']}"))
        print("")
        print("agent part, after the sweep is done:")
        print(agent_plan_text(plan["agent"]))
        return 0
    result = sequence.start_sequence(sweep_part, agent_opts)
    if a.json:
        return out_json(result, result["exit_code"])
    # the core has already printed the final line of the sequence (also into its progress.log); only the ids follow
    say(f"sweep run: {result['sweep_run'] or '-'}   agent run: {result['agent_run'] or '-'}")
    return result["exit_code"]


def add_check_options(p):
    p.add_argument("--min-free-mib", type=int, default=3500, help="free VRAM in MiB the machine check requires")
    p.add_argument("--max-util", type=int, default=30, help="GPU load in percent above which the machine check fails")


def bench_parser():
    """The whole command line (CL-04): the sweep commands, `commands`, and `agent` and `models` with their
    subcommands. `bench agent ...` and `bench models ...` are parsed by agent_parser() and models_parser(), built
    from the same definitions; this parser gives the top-level help and the command tree (CL-09)."""
    ap = argparse.ArgumentParser(prog="bench", description=DESCRIPTION, epilog=EPILOG, formatter_class=HelpFormatter)
    ap.add_argument("--version", action=VersionAction)
    sub = ap.add_subparsers(dest="cmd", required=True, title="commands", metavar="<command>")
    add_sweep_commands(sub)
    add_sequence_command(sub)
    add_agent_commands(command(sub, "agent", AGENT_HELP).add_subparsers(
        dest="cmd", required=True, title="commands", metavar="<command>"))
    add_models_commands(command(sub, "models", MODELS_HELP).add_subparsers(
        dest="cmd", required=True, title="commands", metavar="<command>"))
    command(sub, "commands", "the whole command tree: every command with its options and defaults (CL-08)")
    add_json(sub)
    return ap


def add_json(sub):
    """IF-01: every subcommand gives a result, so every one accepts --json (a group such as `agent` has none)."""
    for parser in sub.choices.values():
        if not subcommands(parser):
            parser.add_argument("--json", action="store_true", help="print the result as one JSON document (IF-01)")


# ---------------------------------------------------------------- self-description (task 30)
def version_text():
    return f"bench {__version__}\nharness {machine.harness_version() or 'unknown'}"


class VersionAction(argparse.Action):
    """CL-01, CL-02: `bench --version` prints the program and the harness version and exits with code 0."""
    def __init__(self, option_strings, dest=argparse.SUPPRESS, default=argparse.SUPPRESS, help=None):
        super().__init__(option_strings, dest, nargs=0, default=default,
                         help=help or "print the program and harness versions and exit")

    def __call__(self, parser, namespace, values, option_string=None):
        print(version_text(), flush=True)
        parser.exit(0)


def option(parser, *flags, rule=None, **kwargs):
    """add_argument with `rule`: the default of an option that is computed at run time, as text (CL-07)."""
    action = parser.add_argument(*flags, **kwargs)
    action.default_rule = rule
    return action


def default_text(action):
    """The default an option shows in its help: its rule, or its value; None for options without a default."""
    rule = getattr(action, "default_rule", None)
    if rule:
        return rule
    if not action.option_strings or action.default in (None, False, argparse.SUPPRESS):
        return None
    return str(action.default)


class HelpFormatter(argparse.HelpFormatter):
    """CL-07: the help of every option with a default ends with it; a computed default shows its rule."""
    def _get_help_string(self, action):
        text = action.help or ""
        default = default_text(action)
        if default is not None and "default" not in text:
            text += " (default: " + default.replace("%", "%%") + ")"
        return text


def command(sub, name, text):
    """A subcommand with its one-line description (CL-05), shown in the list of its parent and in its own help."""
    return sub.add_parser(name, help=text, description=text, formatter_class=HelpFormatter)


def subcommands(parser):
    """(name, parser, description) of the subcommands of a parser, in the order they were defined."""
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            texts = {a.dest: a.help for a in action._get_subactions()}
            return [(name, p, texts.get(name)) for name, p in action.choices.items()]
    return []


def options(parser):
    """The options and arguments of a parser, without -h and the subcommand choice."""
    return [a for a in parser._actions
            if not isinstance(a, (argparse._HelpAction, argparse._SubParsersAction))]


def option_entry(a):
    if a.nargs == 0:
        kind = "flag"
    else:
        kind = getattr(a.type, "__name__", None) or "str"
    entry = {"name": max(a.option_strings, key=len) if a.option_strings else a.dest,
             "flags": list(a.option_strings), "positional": not a.option_strings,
             "description": a.help, "type": kind,
             "default": None if getattr(a, "default_rule", None) or a.default == argparse.SUPPRESS else a.default,
             "default_rule": getattr(a, "default_rule", None), "required": bool(a.required),
             "repeatable": isinstance(a, argparse._AppendAction)}
    if kind != "flag":  # the name of the value, as the help shows it
        entry["metavar"] = a.metavar or (a.dest.upper() if a.option_strings else a.dest)
    if a.nargs == "?":
        entry["value_optional"] = True
        entry["const"] = a.const
    return entry


def command_entry(parser, path, description):
    return {"name": path[-1] if path else "bench", "path": " ".join(["bench", *path]), "description": description,
            "options": [option_entry(a) for a in options(parser)],
            "commands": [command_entry(p, [*path, name], text) for name, p, text in subcommands(parser)]}


def command_tree(parser=None):
    """CL-08: the whole command tree as data, read from the parser itself (CL-09)."""
    parser = parser or bench_parser()
    return {"program": "bench", "version": __version__, "harness_version": machine.harness_version(),
            **command_entry(parser, [], parser.description)}


def tree_text(tree):
    """The readable form of command_tree()."""
    out = [f"bench {tree['version']} (harness {tree['harness_version'] or 'unknown'})"]

    def walk(node):
        out.append("")
        out.append(f"{node['path']}  -  {node['description']}")
        for o in node["options"]:
            label = o["metavar"] if o["positional"] else " ".join([o["name"]] + (
                [f"[{o['metavar']}]" if o.get("value_optional") else o["metavar"]] if "metavar" in o else []))
            default = o["default_rule"] or (None if o["default"] in (None, False) else o["default"])
            text = (o["description"] or "") + (f" (default: {default})" if default is not None
                                               and "default" not in (o["description"] or "") else "")
            out.append(f"    {label:<30} {text}")
        for child in node["commands"]:
            walk(child)

    walk(tree)
    return "\n".join(out)


def cmd_commands(a):
    tree = command_tree()
    if a.json:
        return out_json(tree)
    print(tree_text(tree))
    return 0


# ---------------------------------------------------------------- agent commands
def short(value, n=160):
    s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    s = s.replace("\n", " ")
    return s if len(s) <= n else s[:n] + "…"


def describe(e):
    """One line for a trace event in `bench agent show`."""
    kind = e.get("event")
    if kind == "task_start":
        return f"task {e.get('task')} attempt {e.get('attempt')}, model {e.get('model')}, tools {e.get('tools')}"
    if kind == "prediction":
        shown = e.get("answer") or (f"[no answer; {e.get('reasoningChars')} reasoning chars] " + (e.get("text") or ""))
        return (f"round {e.get('round')}: {e.get('stopReason')}, {e.get('toolCalls')} call(s), "
                f"{e.get('duration_s')} s: {short(shown)}")
    if kind == "tool_call":
        if not e.get("parsed"):
            return f"unparsed call: {e.get('error')} raw={short(e.get('raw'), 80)}"
        extra = "" if e.get("valid", True) else f" INVALID {[p.get('code') for p in e.get('problems', [])]}"
        return f"call #{e.get('call_seq')} {e.get('name')}({short(e.get('arguments'), 100)}){extra}"
    if kind == "tool_result":
        state = "ok" if e.get("ok") else f"error {e.get('errorKind')}"
        return f"result #{e.get('call_seq')} {state}: {short(e.get('content'), 120)}"
    if kind == "limit_hit":
        return f"limit {e.get('limit')} ({e.get('value')})"
    if kind == "task_end":
        return f"status {e.get('status')}, answer: {short(e.get('answer'))}"
    return short({k: v for k, v in e.items() if k not in ("schema_version", "t", "seq", "event")})


def print_summary(model, rows, stopped):
    say("")
    say(f"{model}")
    say(f"{'task':<22} {'try':>3}  {'status':<8} {'pass':<5} {'rounds':>6} {'tools':>5}  category")
    for r in rows:
        cat = "" if r["passed"] else f"{r['primary']}" + (f"/{r['subcode']}" if r["subcode"] else "") + \
            (" (silent)" if r["silent"] else "")
        say(f"{r['task']:<22} {r['attempt']:>3}  {r['status']:<8} {'yes' if r['passed'] else 'no':<5} "
            f"{r['rounds'] or 0:>6} {r['tool_calls'] or 0:>5}  {cat}")
    passed = sum(r["passed"] for r in rows)
    say(f"passed {passed}/{len(rows)}" + (" (stopped early)" if stopped else ""))


def agent_plan_text(plan):
    """The readable form of agent.plan_tasks()."""
    out = [f"task file: {plan['tasks_file']} (hash {plan['tasks_hash']})",
           f"tasks ({len(plan['tasks'])}): {', '.join(plan['tasks'])}",
           f"repeats: {plan['repeats']}   context: {plan['context'] or '- (scripted)'}"
           + ("" if plan["offload_ratio"] is None else f"   GPU offload: {plan['offload_ratio']:g}   "
              f"threads: {plan['threads']}"),
           f"attempts: {plan['attempts_per_model']} per model, {plan['attempts_total']} in total",
           "", f"{'model':<44} {'time limit':>10}  sampling"]
    for m in plan["models"]:
        out.append(f"{m['model'][:44]:<44} {fmt_dur(m['time_limit_s']):>10}  profile {m['sampling']['source'].split(':')[0]}, "
                   f"temperature {m['sampling']['temperature']}")
    out.append(f"{len(plan['models'])} model(s) (dry run, nothing started)")
    return "\n".join(out)


def agent_run(a):
    if a.dry_run:
        plan = agent.plan_tasks(a)
        if a.json:
            return out_json(plan)
        print(agent_plan_text(plan))
        return 0
    if a.json:
        return out_json(agent.run_tasks(a))
    result = agent.run_tasks(a, on_model_done=print_summary)
    say(f"results: {result['results_file']}")
    say(f"report:  bench agent report --run {result['run']}")
    return 0


def agent_tasks(a):
    if a.name:
        result = agent.task_set(a.name)
        if a.json:
            return out_json(result)
        print(f"{result['name']}: {result['file']} (hash {result['hash']}, schema_version {result['tasks_schema_version']})")
        print(f"{'task':<24} {'chain':>5}  tools")
        for t in result["tasks"]:
            chain = "-" if t["chain_length"] is None else str(t["chain_length"])
            print(f"{t['id']:<24} {chain:>5}  {', '.join(t['tools'])}")
        print(f"{len(result['tasks'])} task(s)")
        return 0
    result = agent.list_task_sets()
    if a.json:
        return out_json(result)
    print(f"{'name':<20} {'tasks':>5} {'schema':>6}  {'hash':<16}  comment")
    for s in result["task_sets"]:
        note = f"UNUSABLE: {s['problem']}" if s["problem"] else short(s["comment"] or "", 70)
        print(f"{s['name']:<20} {s['tasks'] if s['tasks'] is not None else '-':>5} "
              f"{s['tasks_schema_version'] if s['tasks_schema_version'] is not None else '-':>6}  {s['hash']:<16}  {note}")
    print(f"{len(result['task_sets'])} task set(s) in {result['folder']}; tasks of one set: bench agent tasks <name>")
    return 0


def agent_report(a):
    result = agent.report(a.run, a.tasks, a.k, a.reliable, write=not a.no_write)
    if a.json:
        return out_json(result)
    print(result["text"].split("\n## Pass rate per task", 1)[0])
    say(f"full report: {result['path']} (and .json)" if result["path"] else "report not written (--no-write)")
    return 0


def agent_show(a):
    result = agent.show_attempt(a.run, a.attempt, a.model)
    if a.json:
        return out_json(result)
    row = result["row"]
    verdict = "passed" if row.get("passed") else (f"failed: {row.get('primary')}" +
                                                  (f"/{row.get('subcode')}" if row.get("subcode") else "") +
                                                  (" (silent)" if row.get("silent") else ""))
    rules = result["rule_descriptions"]
    rule = (row.get("evidence") or {}).get("rule")
    say(f"{row.get('model')} {a.attempt}: {verdict}" + (f"; rule {rule}" if rule else ""))
    if rule:
        say(f"  {rules.get(rule) or 'no description'}")
    for s in row.get("secondary") or []:
        say(f"secondary: {s['category']}" + (f"/{s['subcode']}" if s.get("subcode") else "")
            + f" @{s.get('seq')}, rule {s.get('rule')}: {rules.get(s.get('rule')) or 'no description'}")
    calls = [c.get("name", "?") + (json.dumps(c["arguments"], ensure_ascii=False) if c.get("arguments") else "")
             for c in result["expected_calls"]]
    say("expected calls: " + (" -> ".join(calls) if calls else "none"))
    say("forbidden tools: " + (", ".join(result["forbidden_tools"]) or "none"))
    if row.get("flags"):
        say("flags: " + ", ".join(row["flags"]))
    say(f"checks: {row.get('checks')}")
    say("")
    for e in result["events"]:
        prefix = ">>" if e.get("seq") == result["mark"] else "  "
        say(f"{prefix} {e.get('seq'):>3} {e.get('event'):<12} {describe(e)}")
    say(f"\ntrace: {row['trace']}")
    return 0


AGENT_HELP = "the agent harness: run task sets on models, report and show the results"


def at_least_one(text):
    """IF-55: an agent run cannot be resumed, so it must check again by itself; 0 or less is refused."""
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def agent_parser():
    """Parses `bench agent ...`; the same definitions as `agent` in bench_parser()."""
    ap = argparse.ArgumentParser(prog="bench agent", description=AGENT_HELP, formatter_class=HelpFormatter)
    add_agent_commands(ap.add_subparsers(dest="cmd", required=True, title="commands", metavar="<command>"))
    return ap


def add_agent_commands(sub):
    r = command(sub, "run", "run a task set on one or more models through the harness")
    r.add_argument("--model", help="model key from `lms ls`")
    r.add_argument("--models", help="comma separated model keys, run one after another (FA-40)")
    r.add_argument("--where", help=WHERE_HELP)
    option(r, "--tasks", default=str(agent.ROOT / "tasks" / "examples.json"), help="task set file",
           rule="tasks/examples.json in the program folder")
    option(r, "--only", help="comma separated task ids", rule="every task of the set")
    r.add_argument("--repeats", type=int, default=5, help="attempts per task")
    r.add_argument("--context", type=int, default=8192, help="context length the model is loaded with")
    r.add_argument("--offload", type=float, default=1.0,
                   help="GPU offload ratio the model is loaded with, from 0 (CPU only) to 1 (everything on the GPU)")
    r.add_argument("--threads", type=at_least_one, default=8, help="CPU threads the model is loaded with")
    option(r, "--temperature", type=float, help="overrides the temperature of the model's sampling profile",
           rule="the temperature of the sampling profile")
    r.add_argument("--load-timeout", type=int, default=240, help="seconds allowed for loading a model")
    option(r, "--run-timeout", type=int, help="seconds per model for the whole task set",
           rule="computed: per attempt the wall time limit of its task + 5 s, times --repeats, plus 120 s")
    add_check_options(r)
    r.add_argument("--busy-retry", dest="busy_retry_s", type=at_least_one, default=sweep.BUSY_RETRY_S,
                   help="seconds between the machine checks while the run waits for a busy machine (IF-53)")
    r.add_argument("--scripted", help="JSON file with scripted replies per task id (offline, no model)")
    r.add_argument("--dry-run", action="store_true",
                   help="print the plan of the run (models, tasks, attempts, sampling, time limit) without starting "
                        "anything (IF-24)")
    t = command(sub, "tasks", "the task sets of tasks/ with their number of tasks and hash, or the tasks of one set "
                              "(IF-32, IF-33)")
    t.add_argument("name", nargs="?", help="name of a task set (file name without .json) or a task file path; "
                                           "without it every task set is listed")
    p = command(sub, "report", "aggregate one or more runs: pass rates, categories, chains (offline)")
    option(p, "--run", action="append", help="run id (repeatable)", rule="the latest agent run")
    option(p, "--tasks", help="judge with this task file instead of the copy in the run folder",
           rule="the copy in the run folder")
    p.add_argument("--k", type=int, default=5, help="k of pass^k")
    p.add_argument("--reliable", type=float, default=0.8, help="pass rate a chain length needs to count as reliable")
    p.add_argument("--no-write", action="store_true", help="print the report without writing its files")
    s = command(sub, "show", "the steps of one attempt with the evidence of its category (offline)")
    s.add_argument("run", help="run id")
    s.add_argument("attempt", help="<task>-<number>, e.g. chain-3a-2")
    s.add_argument("--model", help="model key, when the run has several models")
    add_json(sub)


def agent_main(argv):
    a = agent_parser().parse_args(argv)
    json_mode(a)
    try:
        return {"run": agent_run, "tasks": agent_tasks, "report": agent_report, "show": agent_show}[a.cmd](a)
    except StepError as e:
        if a.json:
            return error_json(e, 3)
        say(f"agent {a.cmd} failed: {e}")
        return 3
    except CoreError as e:
        if a.json:
            return error_json(e, e.code)
        say(f"agent {a.cmd}: {e}")
        return e.code


# ---------------------------------------------------------------- model registry commands
def size_gb(n):
    return f"{n / 1e9:.1f}" if isinstance(n, (int, float)) else "-"


def print_refresh(r):
    print(f"{r['count']} models in the registry")
    if r["first_snapshot"]:
        print("first snapshot: these models are the baseline; later downloads are marked new")
    for key in r["appeared"]:
        print(f"  new:  {key}")
    for key in r["disappeared"]:
        print(f"  gone: {key}")


MODELS_HELP = "the model registry: installed models with their capability fields and own tags"


def models_parser():
    """Parses `bench models ...`; the same definitions as `models` in bench_parser()."""
    ap = argparse.ArgumentParser(prog="bench models", description=MODELS_HELP, formatter_class=HelpFormatter)
    add_models_commands(ap.add_subparsers(dest="cmd", required=True, title="commands", metavar="<command>"))
    return ap


def add_models_commands(sub):
    command(sub, "refresh", "update the registry from the installed models (`lms ls`)")
    lst = command(sub, "list", "every installed model with its capability fields, own tags and the new flag")
    lst.add_argument("--where", help=WHERE_HELP)
    lst.add_argument("--new", nargs="?", type=int, const=registry.NEW_DAYS, metavar="DAYS",
                     help=f"only models first seen within DAYS days (DAYS without a value: {registry.NEW_DAYS})")
    lst.add_argument("--refresh", action="store_true", help="update the registry first")
    add_json(sub)


def models_main(argv):
    a = models_parser().parse_args(argv)
    json_mode(a)
    try:
        if a.cmd == "refresh":
            result = registry.refresh()
            if a.json:
                return out_json(result)
            print_refresh(result)
            return 0
        result = registry.list_models(a.where, a.new, a.refresh)
        if a.json:
            return out_json(result)
        if result["refreshed"]:
            print_refresh(result["refreshed"])
        if a.new is not None and not result["models"]:
            print(f"no models first seen within {a.new} days")
            return 0
        print(f"{'model':<44} {'params':>7} {'quant':<8} {'max ctx':>8} {'GB':>5}  tags")
        hidden = set(registry.FIELDS) | set(registry.DATES) | {"new", "key"}
        for f in result["models"]:
            key = f["key"]
            own = [k if v is True else f"{k}={v}" for k, v in f.items()
                   if k not in hidden and v is not False and v is not None]  # CR-23: name (true) or name=value
            flags = [n for n in ("vision", "tool_use") if f.get(n)] + own
            if f.get("new"):
                flags.append(f"new since {f['first_seen'][:10]}")
            if f.get("type") not in (None, "llm"):
                flags.insert(0, f["type"])
            print(f"{key[:44]:<44} {str(f.get('params') or '-'):>7} {str(f.get('quantization') or '-'):<8} "
                  f"{str(f.get('max_context') or '-'):>8} {size_gb(f.get('size_bytes')):>5}  {', '.join(flags)}")
        print(f"{len(result['models'])} model(s)")
        return 0
    except StepError as e:  # IF-73
        if a.json:
            return error_json(e, 3)
        say(f"models {a.cmd} failed: {e}")
        return 3
    except CoreError as e:
        if a.json:
            return error_json(e, e.code)
        print(e)
        return e.code


# ---------------------------------------------------------------- entry
def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    progress.set_sink(say)
    if argv[:1] == ["agent"]:
        return agent_main(argv[1:])
    if argv[:1] == ["models"]:
        return models_main(argv[1:])
    a = bench_parser().parse_args(argv)
    json_mode(a)
    commands = {"run": cmd_run, "resume": cmd_resume, "status": cmd_status, "evaluate": cmd_evaluate,
                "pause": cmd_control, "stop": cmd_control, "check": cmd_check, "rules": cmd_rules, "export": cmd_export, "runs": cmd_runs, "close": cmd_close,
                "grids": cmd_grids, "sequence": cmd_sequence, "commands": cmd_commands}
    try:
        return commands[a.cmd](a)
    except StepError as e:  # a step outside the program failed (IF-73): `lms` not found, `lms ls` failed, a timeout
        if a.json:
            return error_json(e, 3)
        say(sweep.stamp(f"{a.cmd} failed: {e}"))
        return 3
    except CoreError as e:
        if a.json:
            return error_json(e, e.code)
        say(sweep.stamp(str(e)))
        return e.code
