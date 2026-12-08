#!/usr/bin/env python3
"""Speed/memory sweep over (model x load configuration) with live status, pause, stop and resume.

  bench run --grid configs/quick.json [--models a,b] [--dry-run]
  bench status [--watch] [--jobs]
  bench pause [--now]      wait; GPU is freed (model unloaded, a server started by the run stopped)
  bench resume             continue (same process if it is paused, otherwise restart from disk)
  bench resume --from 12   redo job 12 and everything after it
  bench resume --redo-failed
  bench stop [--now]       exit; can be resumed later, also after a reboot

Without --now, pause/stop take effect after the current job. With --now the current job is dropped
(it will be measured again) at the next checkpoint; a running model load is first allowed to return.

Rules: failed steps are never retried automatically; two consecutive timeouts abort the run; a busy
GPU or a model loaded by someone else pauses the run, which checks again every 90 s and continues by
itself once the machine is free (--busy-retry; a manual pause stays); only the runner's own model
instance is unloaded. Models are loaded through the LM Studio SDK (harness/load-model.ts), so LM Studio's
per-model config files are not touched; generation and measurement use the HTTP server.
"""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from . import check, evaluate, machine, progress, results, runstate, smoke
from . import models as registry
from .progress import CoreError
from .smoke import LMS, StepError, sh

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "harness"
IDENTIFIER = "bench-sweep"  # the only model instance this runner loads and removes
ACTIVE = runstate.ACTIVE_STATES
BUSY_RETRY_S = 90  # re-check interval while paused because the machine was not ready
HEARTBEAT_LATE_S = runstate.HEARTBEAT_LATE_S


def latest_path():
    """state/latest.txt: the latest sweep (the one `resume`, `status` and `evaluate` use by default)."""
    return runstate.STATE / "latest.txt"


def latest_run():
    path = latest_path()
    return path.read_text().strip() if path.exists() else None


def stamp(m):
    return f"{datetime.now():%H:%M:%S} {m}"


def log(m):
    progress.emit(stamp(m))


# ---------------------------------------------------------------- files, control channel (per run, see runstate)
write_json, read_json = runstate.write_json, runstate.read_json
process_created, runner_alive = runstate.process_created, runstate.runner_alive
send, control = runstate.send, runstate.control


# ---------------------------------------------------------------- plan and results
def build_jobs(grid, keys, meta):
    jobs = []
    for key in keys:
        for cfg in grid["configs"]:
            only = cfg.get("only_params")
            if only and meta[key].get("paramsString") not in only:
                continue
            s = dict(grid["defaults"])
            s.update({k: v for k, v in cfg.items() if k not in ("id", "only_params")})
            jobs.append({"n": len(jobs) + 1, "id": f"{key}|{cfg['id']}", "model": key,
                         "config": cfg["id"], "settings": s})
    return jobs


def latest_results(path):
    """job id -> last recorded row (the earliest sweeps wrote rows without job ids; they match no job)"""
    res = {}
    if path.exists():
        for r in results.read_rows(path):
            if "job_id" in r:
                res[r["job_id"]] = r
    return res


def todo_jobs(jobs, results, redo_failed=False):
    out = []
    for j in jobs:
        r = results.get(j["id"])
        if r is None or r["status"] == "invalidated" or (redo_failed and r["status"] != "ok"):
            out.append(j)
    return out


def append_row(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_report(jobs, results, path, header):
    cols = ["model", "config", "status", "load_s", "vram_delta_mib", "vram_peak_mib",
            "prompt_tok_s", "decode_tok_s", "ttft_s", "near_vram_limit"]
    out = [f"# Sweep {header}", "", "| # | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for j in jobs:
        r = results.get(j["id"])
        if r and r["status"] != "invalidated":
            out.append(f"| {j['n']} | " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- GPU / environment
def gpu_state():
    rc, o = sh(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu",
                "--format=csv,noheader,nounits"], 15)
    if rc != 0:
        raise StepError("fail", "nvidia-smi failed")
    return [int(x) for x in o.strip().splitlines()[0].split(",")]


ENV_KEYS = ("runtime", "driver", "loader")  # what a resume refuses to continue over (IF-76); `app` is information only


def app_version():
    """IF-76: version and build of the LM Studio application as the SDK reports them ("1.2.4+1"), or None when they
    cannot be read; nothing is guessed (harness/app-version.ts)."""
    try:
        p = subprocess.run([shutil.which("node") or "node", "app-version.ts"], cwd=HARNESS, env=machine.node_env(),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40)
    except (subprocess.TimeoutExpired, OSError):
        return None
    line = next((ln for ln in reversed(p.stdout.splitlines()) if ln.startswith("RESULT:")), None)
    if p.returncode != 0 or not line:
        return None
    try:
        return json.loads(line[len("RESULT:"):]).get("app")
    except ValueError:
        return None


def env_diff(plan_env, now):
    """IF-76: what differs between the environment of a run and the one now, as {field: {"plan": old, "now": new}}
    over the fields a resume refuses over, plus `app` (only when both versions are known and differ); None when
    nothing that matters differs."""
    diff = {k: {"plan": plan_env.get(k), "now": now.get(k)} for k in ENV_KEYS if plan_env.get(k) != now.get(k)}
    old_app, new_app = plan_env.get("app"), now.get("app")
    if diff and old_app and new_app and old_app != new_app:
        diff["app"] = {"plan": old_app, "now": new_app}
    return diff or None


def environment(app=False):
    """The environment of the machine; with `app` also the LM Studio application version (one more call, so only where
    it is recorded: a new sweep, a resume)."""
    env = _environment()
    if app:
        env["app"] = app_version()
    return env


def _environment():
    rc, rt = sh([LMS, "runtime", "ls"], 30)
    runtime = next((ln.split()[0] for ln in rt.splitlines() if "✓" in ln and "llama.cpp" in ln), "?")
    rc, drv = sh(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"], 15)
    sdk = HARNESS / "node_modules" / "@lmstudio" / "sdk" / "package.json"
    loader = f"@lmstudio/sdk {json.loads(sdk.read_text(encoding='utf-8'))['version']}" if sdk.is_file() else None
    return {"runtime": runtime, "driver": drv.strip(), "loader": loader}


def runtime_warning(runtime, jobs):
    """Text if the selected llama.cpp runtime has no GPU backend although jobs offload to the GPU, else None."""
    if re.search(r"(?i)cuda|vulkan|rocm|metal", runtime):
        return None
    if not any(j["settings"].get("offload_ratio", 0) > 0 for j in jobs):
        return None
    return (f"the selected GGUF runtime '{runtime}' has no GPU support, but the grid offloads to the GPU; "
            "check `lms runtime ls`")


def sdk_load(model_path, settings, timeout, identifier=IDENTIFIER):
    """Load through the Node helper (harness/load-model.ts). The model stays loaded after it exits."""
    request = {"model": model_path, "identifier": identifier, "settings": settings, "timeoutMs": timeout * 1000}
    try:
        p = subprocess.run([shutil.which("node") or "node", "load-model.ts"], cwd=HARNESS, input=json.dumps(request),
                           env=machine.node_env(), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout + 30)
    except subprocess.TimeoutExpired:
        raise StepError("timeout", f"model load did not finish within {timeout + 30}s")
    line = next((ln for ln in reversed(p.stdout.splitlines()) if ln.startswith("RESULT:")), None)
    if p.returncode != 0 or not line:
        message = (p.stderr or p.stdout).strip()[-600:]
        kind = "timeout" if re.search(r"(?i)abort|timeout|timed out", message) else "fail"
        raise StepError(kind, "model load failed: " + message)
    return json.loads(line[len("RESULT:"):])


def model_catalog():
    rc, out = sh([LMS, "ls", "--json"], 60)
    if rc != 0:
        raise StepError("fail", "lms ls failed: " + out[:200])
    return {m["modelKey"]: m for m in json.loads(out[out.index("["):])}


class Interrupted(Exception):
    def __init__(self, cmd, source=None):
        super().__init__(cmd)
        self.cmd = cmd  # "pause" | "stop"
        self.source = source  # who asked (IF-14)


def interrupt_note(e, job_n, started):
    """The log line of a pause or stop request: a job that was running is dropped and measured again (`--now`); a request
    that arrives between two jobs drops nothing, the job starts after the resume."""
    what = "will be measured again" if started else "will start after the resume"
    return f"{e.cmd} requested ({e.source or 'unknown source'}); job {job_n} {what}"


class Blocked(Exception):
    """The machine is not ready (GPU busy, foreign model loaded): pause and tell the user."""


class Fatal(Exception):
    pass


# ---------------------------------------------------------------- runner
class Runner:
    def __init__(self, run_id, plan, status):
        self.run_id, self.plan, self.status = run_id, plan, status
        self.o = plan["options"]
        self.started_server = False
        self.instance = None
        self._last_check = 0.0

    def checkpoint(self, in_job=True):
        c = control(self.run_id)
        if c["cmd"] in ("pause", "stop") and (c.get("now") or not in_job):
            raise Interrupted(c["cmd"], c.get("source"))

    def on_chunk(self):
        if time.time() - self._last_check > 0.5:
            self._last_check = time.time()
            self.checkpoint()

    def phase(self, text):
        self.status.update(phase=text, phase_since=time.time())

    def ensure_ready(self):
        rc, ps = sh([LMS, "ps"], 30)
        if IDENTIFIER in ps:  # left over from a killed run: it is ours, so it may be removed
            log(f"unloading '{IDENTIFIER}' left over from an earlier run")
            sh([LMS, "unload", IDENTIFIER], 60)
            time.sleep(2)
            rc, ps = sh([LMS, "ps"], 30)
        samples = []
        if check.loaded_from_text(ps):  # same message as before: no GPU sampling while a model is loaded
            raise Blocked(check.first_failure(check.assess(check.loaded_from_text(ps), [[0, 0, 0]], 0, 100,
                                                           leftover_ok=False))["detail"])
        for _ in range(3):
            samples.append(gpu_state())
            time.sleep(0.7)
        bad = check.first_failure(check.assess([], samples, self.o["min_free_mib"], self.o["max_util"]))
        if bad:
            raise Blocked(bad["detail"])
        return samples[-1][0], samples[-1][1]

    def ensure_server(self):
        rc, st = sh([LMS, "server", "status"], 30)
        if "not running" in st.lower():
            sh([LMS, "server", "start"], 60)
            self.started_server = True
            time.sleep(3)
            rc, st = sh([LMS, "server", "status"], 30)
        port = re.search(r"port\s+(\d+)", st)
        if not port:
            raise StepError("fail", "server port not found: " + st.strip()[:150])
        smoke.BASE = f"http://127.0.0.1:{port.group(1)}"

    def unload_ours(self):
        if self.instance:
            sh([LMS, "unload", self.instance], 60)
            self.instance = None
            time.sleep(2)

    def release(self):
        """Give the machine back: unload our model, stop our server."""
        for step in (self.unload_ours, self._stop_server):
            try:
                step()
            except Exception as e:
                log(f"[cleanup] {step.__name__}: {e!r}")

    def _stop_server(self):
        if self.started_server:
            sh([LMS, "server", "stop"], 30)
            self.started_server = False

    def measure(self, inst, tag):
        sampler = smoke.VramSampler()
        sampler.start()
        try:
            body = "\n".join(
                f"{i}. The sensor node {i} reports temperature {20 + i % 17} C, voltage "
                f"{3.0 + (i % 5) / 10:.1f} V and status code {i * 7 % 101}." for i in range(self.o["prompt_lines"]))
            prompt = f"Run id {tag}-{time.time_ns()}.\n{body}\n\nSummarize the data above in a short paragraph."
            m = smoke.stream_chat(inst, [{"role": "user", "content": prompt}],
                                  max_tokens=self.o["gen_tokens"], total_timeout=self.o["gen_timeout"],
                                  idle_timeout=self.o["gen_timeout"], on_chunk=self.on_chunk)
        finally:
            peak = sampler.stop()
        pt = (m.get("usage") or {}).get("prompt_tokens")
        return {"ttft_s": m["ttft_s"], "decode_tok_s": m.get("decode_tok_s"), "prompt_tokens": pt,
                "prompt_tok_s": round(pt / m["ttft_s"], 1) if pt and m["ttft_s"] else None,
                "vram_peak_mib": peak}

    def run_job(self, job, info):
        s = job["settings"]
        row = {"job_id": job["id"], "run": self.run_id, "model": job["model"], "config": job["config"],
               "settings": s, "model_path": info["path"], **{k: v for k, v in self.plan["env"].items() if k != "app"}}
        t_job = time.time()
        self.phase("checking GPU")
        _, total = self.ensure_ready()
        before = gpu_state()[0]
        self.ensure_server()
        self.checkpoint()
        self.phase("loading model")
        try:
            self.instance = IDENTIFIER  # so a half-finished load is cleaned up too
            loaded = sdk_load(info["path"], s, self.o["load_timeout"])
            row["load_s"] = round(loaded["loadSeconds"], 2)
            row["applied"], row["loaded_path"] = loaded["applied"], loaded["path"]
            row["app_version"] = loaded.get("app")
            if loaded["path"] != info["path"]:
                raise StepError("fail", f"wrong file loaded? got {loaded['path']}, expected {info['path']}")
            if loaded["mismatches"]:
                raise StepError("fail", "settings not applied: " + "; ".join(loaded["mismatches"]))
            self.checkpoint()
            time.sleep(2)
            row.update({"vram_before_mib": before, "vram_delta_mib": gpu_state()[0] - before})
            self.phase("warm-up generation")
            self.measure(self.instance, "warmup")
            runs = []
            for i in range(self.o["repeats"]):
                self.checkpoint()
                self.phase(f"measuring {i + 1}/{self.o['repeats']}")
                runs.append(self.measure(self.instance, f"run{i}"))
            row["runs"] = runs
            for k in ("ttft_s", "decode_tok_s", "prompt_tok_s", "vram_peak_mib"):
                vals = [r[k] for r in runs if r.get(k) is not None]
                row[k] = round(statistics.median(vals), 2) if vals else None
            row["near_vram_limit"] = bool(row["vram_peak_mib"] and row["vram_peak_mib"] > total - 250)
            row["status"] = "ok"
        except StepError as e:
            row.update({"status": e.kind, "error": str(e)})
        finally:
            self.unload_ours()
        row["job_s"] = round(time.time() - t_job, 1)
        row["finished"] = datetime.now().isoformat(timespec="seconds")
        return row

    def wait_paused(self, reason, auto=False):
        """Wait for `resume` or `stop`. With auto=True (the machine was not ready) the checks are also
        repeated every busy_retry_s seconds, until the user sends `pause` to keep the run paused."""
        self.release()
        retry = self.o.get("busy_retry_s", BUSY_RETRY_S) if auto else 0
        seen = control(self.run_id).get("ts")
        next_check = time.time() + retry

        def note(text):
            return f"{text} (checking again every {retry} s)" if retry else text

        self.status.update(state="paused", phase="paused", paused_by="machine" if auto else "request",
                           reason=note(reason))  # IF-74
        log(f"PAUSED: {note(reason)}\n         `bench resume` to continue, `bench stop` to exit.")
        while True:
            c = control(self.run_id)
            if c["cmd"] == "stop":
                return "stop"
            if c["cmd"] == "pause" and c.get("ts") != seen:  # explicit `bench pause`: stay paused
                retry, seen = 0, c.get("ts")
                self.status.update(reason="paused by user", paused_by="request")
                log("automatic checks off; waiting for `bench resume`")
            if c["cmd"] == "run" or (retry and time.time() >= next_check):
                try:
                    self.status.update(env_change=None)
                    now = environment()
                    if env_diff(self.plan["env"], now) and not self.o.get("allow_env_change"):
                        diff = env_diff(self.plan["env"], {**now, "app": app_version()})
                        self.status.update(env_change=diff)  # IF-76
                        raise Blocked("runtime or driver changed during the pause; `bench stop`, "
                                      "then `bench resume --allow-env-change`")
                    self.ensure_ready()
                    if control(self.run_id).get("ts") != c.get("ts"):
                        continue  # a new command arrived during the checks
                    by = c.get("source") if c["cmd"] == "run" else "runner"
                    send(self.run_id, "run", source=by)  # acknowledged: the request's source stays visible
                    self.status.update(state="running", reason="", paused_by=None, env_change=None)
                    log(f"RESUMED ({by})" if c["cmd"] == "run" else "RESUMED automatically")
                    return "run"
                except (Blocked, StepError) as e:
                    if c["cmd"] == "run" and control(self.run_id).get("ts") == c.get("ts"):
                        send(self.run_id, "pause")
                        seen = control(self.run_id).get("ts")
                    next_check = time.time() + retry
                    self.status.update(reason=note(str(e)))
                    log(f"cannot resume yet: {e}")
            time.sleep(1)


def execute(run_id, redo_failed=False, source=None):
    """Runs the jobs of a planned sweep in this process. The caller holds the GPU lock (runstate.acquire). `source`:
    who asked for a restart (`bench resume`, IF-14, WEB-30), recorded as the request that started it."""
    run_dir = runstate.run_dir(run_id)
    plan = runstate.read_state(run_dir / "plan.json")
    if not plan:
        log(f"no plan for run {run_id}")
        return 2
    results_path = ROOT / "results" / f"sweep_{run_id}.jsonl"
    report_path = ROOT / "report" / f"sweep_{run_id}.md"
    jobs = plan["jobs"]
    runstate.init_files(run_id)
    if source:
        send(run_id, "run", source=source)
    base = {"kind": "sweep", "state": "starting", "phase": "starting", "reason": "", "total": len(jobs),
            "started": time.time(), "env_change": None}
    if plan.get("parent"):  # IF-41: a sweep started by a sequence carries the id of the sequence
        base["parent"] = plan["parent"]
    status = runstate.Status(run_id, base)
    runner = Runner(run_id, plan, status)
    final, reason, code, consecutive_timeouts = "aborted", "", 3, 0
    try:
        env = environment(app=True)
        fingerprint = machine.fingerprint()
        if not shutil.which("node") or not env["loader"]:
            raise Fatal("Node.js or the SDK is missing: run `npm install --ignore-scripts` in harness/")
        if any(env.get(k) != plan["env"].get(k) for k in ENV_KEYS):
            if not plan["options"].get("allow_env_change"):
                status.update(env_change=env_diff(plan["env"], env))  # IF-76
                raise Fatal(f"runtime/driver changed: plan {plan['env']} vs now {env}; "
                            "use --allow-env-change to continue anyway")
            plan["env"] = env
            runstate.write_state(run_dir / "plan.json", plan)
        meta = model_catalog()
        todo = todo_jobs(jobs, latest_results(results_path), redo_failed)
        log(f"run {run_id}: {len(todo)} of {len(jobs)} jobs to do")
        warning = runtime_warning(env["runtime"], todo)
        if warning:
            log(f"WARNING: {warning}")
        status.update(state="running", warning=warning)
        for job in todo:
            while True:
                started = False
                try:
                    runner.checkpoint(in_job=False)
                    started = True
                    status.update(current={"n": job["n"], "model": job["model"], "config": job["config"]},
                                  job_started=time.time())
                    log(f"[{job['n']}/{len(jobs)}] {job['model']} / {job['config']}")
                    row = runner.run_job(job, meta[job["model"]])
                    break
                except Interrupted as e:
                    log(interrupt_note(e, job["n"], started))
                    if e.cmd == "stop" or runner.wait_paused("paused by user") == "stop":
                        raise Interrupted("stop")
                except (Blocked, StepError) as e:  # StepError here = machine/server not usable
                    if isinstance(e, StepError):
                        row = {"job_id": job["id"], "run": run_id, "model": job["model"],
                               "config": job["config"], "status": e.kind, "error": str(e)}
                        runner.unload_ours()
                        break
                    send(run_id, "pause")
                    if runner.wait_paused(str(e), auto=True) == "stop":
                        raise Interrupted("stop")
            append_row(results_path, results.envelope("sweep", run_id, row, fingerprint))
            write_report(jobs, latest_results(results_path), report_path, run_id)
            if row["status"] == "ok":
                log(f"      ok: vram +{row['vram_delta_mib']} MiB | prompt {row['prompt_tok_s']} t/s | "
                    f"decode {row['decode_tok_s']} t/s | {row['job_s']} s")
            else:
                log(f"      {row['status'].upper()}: {row.get('error')}")
            consecutive_timeouts = consecutive_timeouts + 1 if row["status"] == "timeout" else 0
            if consecutive_timeouts >= 2:
                raise Fatal("two consecutive timeouts; no further jobs started, user input needed")
        final, code = "done", 0
    except (Interrupted, KeyboardInterrupt):
        final, reason, code = "stopped", "stopped by user; `bench resume` continues", 0
    except Exception as e:
        reason = str(e) or repr(e)
        log(f"ABORTED: {reason}")
    finally:
        try:
            runner.release()
        finally:
            status.close(state=final, phase=final, reason=reason)
    log(f"{final.upper()}. report: {report_path}")
    return code


# ---------------------------------------------------------------- operations (called by the CLI, later by the API)
def run_status(show_jobs=False, run_id=None):
    """State of the active run (sweep, agent or sequence), otherwise of the latest sweep, as data; `finished` is true
    when no runner is alive. For a sequence, and for a run started by one, the data is that of the sweep or agent run
    of the current phase, with the state of the sequence under `sequence`. With `run_id` (WEB-31), the same data for
    that run, active or not."""
    lock = runstate.active()
    if run_id is not None:
        kind = known_run_kind(run_id)
        if lock and lock.get("run") != run_id:
            lock = None
        if kind == "sequence":
            return sequence_status(run_id, show_jobs)
        out = status_of(run_id, lock, show_jobs, kind)
    else:
        run_id = lock["run"] if lock else latest_run()
        if not run_id:
            return {"run": None, "kind": None, "finished": True}
        if lock and lock.get("kind") == "sequence":
            return sequence_status(run_id, show_jobs)
        out = status_of(run_id, lock, show_jobs)
    parent = (runstate.read_status(run_id) or {}).get("parent")
    if parent:
        out["sequence"] = sequence_info(parent)
    return out


def known_run_kind(run_id):
    """The kind of a run `bench runs` lists (sweep, agent or sequence); refuses an unknown id (WEB-31). An id is only
    letters, digits, `_` and `-`, so it cannot name a path outside the state and result folders."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise CoreError(f"no run {run_id!r}; see `bench runs`")
    st = runstate.read_status(run_id)
    if st and st.get("kind"):
        return st["kind"]
    if (ROOT / "results" / f"agent_{run_id}.jsonl").exists():
        return "agent"
    if st or runstate.run_dir(run_id).is_dir() or (ROOT / "results" / f"sweep_{run_id}.jsonl").exists():
        return "sweep"
    raise CoreError(f"no run {run_id}; see `bench runs`")


def sequence_status(seq_id, show_jobs):
    """run_status() of a sequence: the run of its current phase, with the state of the sequence under `sequence`."""
    seq = sequence_info(seq_id)
    child = seq["sweep_run"] if seq["phase"] in ("starting", "sweep") else seq["agent_run"]
    if child and runstate.read_status(child):
        out = status_of(child, None, show_jobs)
    else:  # the run of this phase is not created yet
        out = {"run": None, "kind": None, "state": seq["state"], "alive": seq["alive"], "gone": False,
               "current": None, "paused_by": None, "env": None, "env_change": None, "reason": seq["reason"],
               "warning": None,
               "heartbeat_late_s": None, "pid": None, "requested": None, "last_request": last_request(seq_id)}
    seq["paused_by"] = out.get("paused_by") if seq["state"] == "paused" else None  # IF-74
    seq["env"] = out.get("env")  # IF-76
    seq["env_change"] = out.get("env_change") if seq["state"] in ("aborted", "paused") else None
    out.update(sequence=seq, finished=not seq["alive"])
    return out


def sequence_info(seq_id):
    """IF-40: the state of a sequence (phase, its two runs), as `bench status` shows it."""
    st = runstate.read_status(seq_id) or {}
    alive = runner_alive(st)
    state = st.get("state", "?")
    return {"run": seq_id, "state": state, "alive": alive, "gone": state in ACTIVE and not alive,
            "phase": st.get("phase"), "reason": st.get("reason"), "sweep_run": st.get("sweep_run"),
            "agent_run": st.get("agent_run")}


def status_of(run_id, lock, show_jobs, kind=None):
    """run_status() of one sweep or agent run; `kind` names it when it has no status file (a run written before
    per-run state), whose state is then the one `bench runs` gives it."""
    st = runstate.read_status(run_id)
    alive = runner_alive(st)
    now = time.time()
    state = (st or {}).get("state")
    if st is None and kind:
        from . import runs  # runs imports this module
        state = runs.describe(run_id, kind)["state"]
    out = {"run": run_id, "kind": (st or lock or {}).get("kind", kind or "sweep"), "state": state or "?",
           "alive": alive, "gone": (st or {}).get("state") in ACTIVE and not alive, "current": None,
           "reason": (st or {}).get("reason"), "warning": (st or {}).get("warning"), "heartbeat_late_s": None,
           "paused_by": (st or {}).get("paused_by") if state == "paused" else None,  # IF-74
           "env": None, "env_change": (st or {}).get("env_change") if state in ("aborted", "paused") else None,  # IF-76
           "pid": (st or {}).get("pid"), "requested": None, "last_request": last_request(run_id),
           "finished": not alive}
    late = now - st.get("heartbeat", 0) if alive else 0
    if late >= HEARTBEAT_LATE_S:
        out["heartbeat_late_s"] = late
    if out["kind"] == "agent":
        c = (st or {}).get("current") if alive else None
        if alive and control(run_id)["cmd"] == "stop":
            out["requested"] = {"cmd": "stop", "now": True}
        out.update(total=(st or {}).get("total"), current=c and {
            "n": c["n"], "model": c["model"], "phase": st.get("phase"), "elapsed_s": now - st.get("job_started", now),
            # IF-28, IF-29: the current task and repeat, and the finished attempts of the model
            "task": c.get("task"), "repeat": c.get("repeat"), "attempts_done": c.get("attempts_done"),
            "attempts_total": c.get("attempts_total")},
            # IF-29, IF-30: the finished attempts of the run and the last ones (no pass or fail during the run)
            attempts_done=(st or {}).get("attempts_done"), attempts_total=(st or {}).get("attempts_total"),
            last_attempts=(st or {}).get("last_attempts") or [])
        return out
    plan = runstate.read_state(runstate.run_dir(run_id) / "plan.json", {"jobs": []})
    out["env"] = plan.get("env")  # IF-76: what the run was measured with so far
    results = latest_results(ROOT / "results" / f"sweep_{run_id}.jsonl")
    jobs = plan["jobs"]
    rows = [results[j["id"]] for j in jobs if j["id"] in results and results[j["id"]]["status"] != "invalidated"]
    ok = [r for r in rows if r["status"] == "ok"]
    out.update(total=len(jobs), finished_jobs=len(rows), failed=len(rows) - len(ok), ok_jobs=len(ok),
               remaining_s=statistics.mean(r["job_s"] for r in ok) * (len(jobs) - len(rows)) if ok else None)
    if alive and st.get("current") and st["state"] == "running":
        c = st["current"]
        out["current"] = {"n": c["n"], "model": c["model"], "config": c["config"], "phase": st.get("phase"),
                          "elapsed_s": now - st.get("job_started", now)}
    if alive:
        cmd = control(run_id)
        if cmd["cmd"] != "run" and st["state"] == "running":
            out["requested"] = {"cmd": cmd["cmd"], "now": bool(cmd.get("now"))}
    if show_jobs:
        out["jobs"] = [{"n": j["n"], "model": j["model"], "config": j["config"],
                        "status": results[j["id"]]["status"] if j["id"] in results else None} for j in jobs]
    else:
        out["last_results"] = sorted(rows, key=lambda r: r.get("finished", ""))[-6:]
    return out


def last_request(run_id):
    """IF-14: the last request to a run with its source and time, or None if the run has no control file."""
    c = runstate.read_state(runstate.control_path(run_id))
    return c and {"cmd": c.get("cmd"), "now": bool(c.get("now")), "source": c.get("source"), "ts": c.get("ts")}


def default_grid():
    """The user's own (untracked) grid if present, otherwise the sample grid."""
    local = ROOT / "configs" / "quick.local.json"
    return str(local if local.exists() else ROOT / "configs" / "quick.json")


NOT_GRIDS = ("machine.*.json", "models.*.json", "sampling.json", "spec-probe.*.json")  # the other files of configs/


def list_grids():
    """WEB-32: every grid file of configs/ with its name and number of jobs, or the problem a run would refuse it for.
    Offline: the jobs are counted with the model sizes of the stored registry (`only_params`); a grid without a model
    list, or whose models are not all in the registry, has no job count."""
    folder = ROOT / "configs"
    skip = {f for pattern in NOT_GRIDS for f in folder.glob(pattern)}
    reg = (registry.load(registry.SNAPSHOT) or {}).get("models", {})
    default = Path(default_grid()).resolve()
    grids = []
    for path in sorted(f for f in folder.glob("*.json") if f not in skip):
        item = {"name": path.stem, "file": path.relative_to(ROOT).as_posix(), "default": path.resolve() == default,
                "comment": None, "models": None, "configs": None, "jobs": None, "note": None, "problem": None}
        try:
            grid = json.loads(path.read_text(encoding="utf-8"))
            problem = grid_problem(grid)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
            grid, problem = None, f"not readable as JSON: {e}"
        if problem:
            item["problem"] = problem
            grids.append(item)
            continue
        keys = grid.get("models")
        item.update(comment=grid.get("comment"), configs=len(grid["configs"]), models=len(keys) if keys else None)
        missing = [k for k in keys or [] if k not in reg]
        if not keys:
            item["note"] = "no model list: a run needs --models or --where"
        elif missing:
            item["note"] = f"not in the model registry (`bench models refresh`): {', '.join(missing)}"
        else:
            item["jobs"] = len(build_jobs(grid, keys, {k: {"paramsString": reg[k].get("params")} for k in keys}))
        grids.append(item)
    return {"folder": "configs", "grids": grids}


def grid_problem(grid):
    """Why a run cannot use this grid (WEB-32), or None."""
    if not isinstance(grid, dict):
        return "not a JSON object"
    if not isinstance(grid.get("defaults"), dict):
        return "`defaults` is missing or not an object"
    configs = grid.get("configs")
    if not isinstance(configs, list) or not configs:
        return "`configs` is missing or empty"
    if not all(isinstance(c, dict) and isinstance(c.get("id"), str) and c["id"] for c in configs):
        return "every entry of `configs` needs an `id`"
    ids = [c["id"] for c in configs]
    if len(set(ids)) != len(ids):
        return "the `id`s of `configs` are not unique"
    models = grid.get("models")
    if models is not None and not (isinstance(models, list) and all(isinstance(m, str) and m for m in models)):
        return "`models` is not a list of model keys"
    return None


def load_grid(grid_path):
    """The grid file as a dict; a file that is missing or not valid JSON is a CoreError, not a traceback (IF-72)."""
    try:
        return json.loads(Path(grid_path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise CoreError(f"cannot read the grid {grid_path}: {e}") from e


def plan_run(grid_path, models=None, where=None):
    """The jobs a run would measure, without starting anything; raises CoreError for unknown models."""
    grid = load_grid(grid_path)
    keys = [k.strip() for k in models.split(",")] if models else grid.get("models", [])
    if where:  # CR-24: the given models, or every model of the registry, that match the capability filter
        keys = registry.select_fresh(where, [k.strip() for k in models.split(",")] if models else None)
    meta = model_catalog()
    missing = [k for k in keys if k not in meta]
    if not keys or missing:
        raise CoreError(f"no models selected or unknown model keys: {missing}")
    jobs = build_jobs(grid, keys, meta)
    return {"grid": grid_path, "jobs": jobs, "warning": runtime_warning(environment()["runtime"], jobs)}


RUN_OPTIONS = ("repeats", "gen_tokens", "prompt_lines", "load_timeout", "gen_timeout", "min_free_mib", "max_util",
               "busy_retry_s")


def create_sweep(run_id, grid_path, jobs, options, parent=None):
    """The folder and plan of a new sweep, which becomes the latest sweep; `parent` is the id of the sequence that
    started it (IF-41)."""
    runstate.new_run_dir(run_id)
    plan = {"grid": grid_path, "jobs": jobs, "options": {k: options[k] for k in RUN_OPTIONS},
            "env": environment(app=True)}
    if parent:
        plan["parent"] = parent
    runstate.write_state(runstate.run_dir(run_id) / "plan.json", plan)
    latest_path().write_text(run_id)


def start_run(grid_path, models, options, where=None):
    """Starts a sweep and runs it to the end in this process; progress goes to the progress sink. Refuses to start
    while another sweep or agent run holds the GPU (IF-13)."""
    jobs = plan_run(grid_path, models, where)["jobs"]
    run_id = runstate.new_run_id()
    runstate.acquire(run_id, "sweep")
    try:
        create_sweep(run_id, grid_path, jobs, options)
        with runstate.logging_to(run_id):
            return {"run": run_id, "exit_code": execute(run_id)}
    finally:
        runstate.release(run_id)


def resume_run(run=None, from_job=None, redo_failed=False, allow_env_change=False, source="cli"):
    """Resumes a run: asks a living runner to continue, or restarts a stopped one from disk in this process. A
    sequence is resumed by bench.core.sequence (IF-46, IF-47)."""
    lock = runstate.active()
    if lock and lock.get("kind") == "sequence":  # a living sequence: the request goes to its current sweep
        seq = sequence_info(lock["run"])
        if run and run not in (lock["run"], seq["sweep_run"], seq["agent_run"]):
            raise CoreError(f"another run is active: sequence {lock['run']}; wait for it or stop it first")
        if from_job or redo_failed or allow_env_change:
            raise CoreError("the sequence is still active; `bench stop` first, then resume with these options")
        if seq["phase"] == "agent":
            raise CoreError(f"sequence {lock['run']} is in its agent phase; an agent run cannot be paused or resumed")
        send(lock["run"], "run", source=source)
        return {"run": lock["run"], "exit_code": 0, "message":
                "resume requested" if seq["state"] == "paused" else "sequence is active; pending pause cancelled"}
    if not lock and run and (runstate.read_status(run) or {}).get("kind") == "sequence":
        from . import sequence  # sequence imports this module
        return sequence.resume_sequence(run, from_job, redo_failed, allow_env_change, source)
    if lock:
        if lock.get("kind") != "sweep" or (run and run != lock["run"]):
            raise CoreError(f"another run is active: {lock.get('kind')} run {lock['run']}; wait for it or stop it first")
        if from_job or redo_failed or allow_env_change:
            raise CoreError("the run is still active; `bench stop` first, then resume with these options")
        st = runstate.read_status(lock["run"]) or {}
        send(lock["run"], "run", source=source)
        return {"run": lock["run"], "exit_code": 0, "message":
                "resume requested" if st.get("state") == "paused" else "run is active; pending pause/stop cancelled"}
    run_id = run or latest_run()
    if (runstate.read_status(run_id) or {}).get("state") == "closed":  # IF-22: a closed run is never resumed
        raise CoreError(f"nothing to resume: run {run_id} is closed" + ("" if run else " (the latest sweep)"))
    run_dir = runstate.run_dir(run_id)
    plan = runstate.read_state(run_dir / "plan.json")
    if not plan:
        raise CoreError("nothing to resume")
    runstate.acquire(run_id, "sweep")
    try:
        prepare_resume(run_id, plan, from_job, allow_env_change)
        with runstate.logging_to(run_id):
            return {"run": run_id, "exit_code": execute(run_id, redo_failed=redo_failed, source=source),
                    "message": None}
    finally:
        runstate.release(run_id)


def prepare_resume(run_id, plan, from_job=None, allow_env_change=False):
    """Before a stopped sweep runs again: its options, the jobs redone by --from, and the latest sweep."""
    plan["options"]["allow_env_change"] = allow_env_change
    runstate.write_state(runstate.run_dir(run_id) / "plan.json", plan)
    if from_job:
        path = ROOT / "results" / f"sweep_{run_id}.jsonl"
        have = latest_results(path)
        for j in plan["jobs"]:
            if j["n"] >= from_job and j["id"] in have:
                append_row(path, results.envelope("sweep", run_id, {"job_id": j["id"], "status": "invalidated"},
                                                  machine.fingerprint()))
    latest_path().write_text(run_id)


def request_control(cmd, now=False, source="cli"):
    """Asks the active run to pause or stop (IF-14: the request records its source). An agent run can only be
    stopped (IF-15): an attempt cannot be split, so there is no pause."""
    lock = runstate.active()
    if not lock or not runner_alive(runstate.read_status(lock["run"])):
        raise CoreError("no active run")
    if lock.get("kind") == "sequence":  # the sequence passes the request on to the run of its phase (IF-43 to IF-45)
        seq = sequence_info(lock["run"])
        if seq["phase"] == "agent" and cmd != "stop":
            raise CoreError(f"sequence {lock['run']} is in its agent phase; an agent run cannot be paused, only "
                            "stopped")
        send(lock["run"], cmd, now, source)
        return {"run": lock["run"], "kind": "sequence", "phase": seq["phase"], "cmd": cmd, "now": now,
                "source": source}
    if lock.get("kind") != "sweep" and cmd != "stop":
        raise CoreError(f"agent run {lock['run']} is active; an agent run cannot be paused, only stopped")
    send(lock["run"], cmd, now, source)
    return {"run": lock["run"], "kind": lock.get("kind"), "cmd": cmd, "now": now, "source": source}


def evaluate_run(run=None, in_tokens=2000, out_tokens=500, write=True):
    """Writes the evaluation report of a sweep (not with write=False, IF-59; then path is None); returns its text
    and path, and the analysis per model and the recommendations it was made from."""
    run_id = run or latest_run()
    path = ROOT / "results" / f"sweep_{run_id}.jsonl"
    if not run_id or not path.exists():
        raise CoreError("no results to evaluate")
    try:
        rows = evaluate.load_rows(path)
        text = evaluate.report(rows, run_id, in_tokens, out_tokens)
        analysis = evaluate.analyze(rows, in_tokens, out_tokens)
    except (KeyError, TypeError, ValueError) as e:  # IF-58: an error document, not a traceback
        raise CoreError(f"cannot evaluate {path.name}: {type(e).__name__}: {e}") from e
    out = None
    if write:
        out = ROOT / "report" / f"eval_{run_id}.md"
        out.parent.mkdir(exist_ok=True)
        out.write_text(text, encoding="utf-8")
    return {"run": run_id, "in_tokens": in_tokens, "out_tokens": out_tokens,
            "recommendations": evaluate.recommendations(analysis), "analysis": analysis, "text": text, "path": out}
