"""A sweep, then an agent run, with one start (`bench sequence`, IF-34 to IF-48).

The sequence is a run of its own (kind `sequence`) in state/runs/<id>/: plan.json holds both parts, status.json the
state, the phase (`sweep` or `agent`) and the ids of the two runs, control.json the requests. Its two runs keep their
own state files and state machines and carry the id of the sequence as `parent`. One process runs the whole sequence
and holds the GPU lock under the id of the sequence from the start to the end, also between the two runs (IF-36).

States and transitions (agreed 2026-12-03, docs/architecture.md section 5, "Sequence"):
  T1  starting -> running, sweep phase       start, lock taken
  T2  sweep phase -> agent phase             the sweep ends done; the lock stays
  T3  agent phase -> done                    the agent run ends done; the lock is released
  T4  sweep phase -> paused                  pause, or a busy machine (the sweep pauses; the sequence shows it)
  T5  paused -> running, sweep phase         resume, or the machine is free again
  T6  sweep phase -> stopped                 stop; the agent run is not created
  T7  sweep phase -> aborted                 the sweep ends aborted; the agent run is not created
  T8  agent phase -> stopped                 stop
  T9  agent phase -> aborted                 the agent run ends aborted
  T10 stopped/aborted/gone in the sweep phase -> running, sweep phase    `bench resume --run <sequence>`
  T11 any active state -> process gone       derived, as for runs (runs.py)
  T12-T14 stopped, aborted, gone -> closed   `bench close` (runs.py)

Requests (`bench pause|stop|resume`) are written into the control file of the sequence (sweep.request_control); a
watcher thread of the sequence passes each new request on to the run of the current phase as soon as that run has
its state files, and shows the state of the sweep (running, paused) as the state of the sequence.
"""
import argparse
import threading
import time

from . import agent, progress, runstate, sweep
from .progress import CoreError
from .smoke import StepError

FORWARD_S = 0.25  # how often the watcher passes requests on and reads the state of the current run


def log(m):
    progress.emit(sweep.stamp(m))


def check_parts(sweep_part, agent_opts):
    """IF-37: both parts must be given; a plan with one kind runs with `bench run` or `bench agent run`."""
    has_sweep = any(sweep_part.get(k) for k in ("grid", "models", "where"))
    has_agent = any(getattr(agent_opts, k, None) for k in ("model", "models", "where", "scripted"))
    if has_sweep and has_agent:
        return
    if has_sweep:
        raise CoreError("a sequence needs an agent part too (--agent-model, --agent-models, --agent-where or "
                        "--agent-scripted); for a sweep alone use `bench run`", 2)
    if has_agent:
        raise CoreError("a sequence needs a sweep part too (--grid, --models or --where); for an agent run alone use "
                        "`bench agent run`", 2)
    raise CoreError("a sequence needs a sweep part (--grid, --models or --where) and an agent part (--agent-model, "
                    "--agent-models, --agent-where or --agent-scripted); for one kind use `bench run` or "
                    "`bench agent run`", 2)


def _agent_resolve(agent_opts):
    """The agent part resolved like a real agent run; its refusals become CoreError (exit code 2: unusable
    arguments, as for the sweep part)."""
    try:
        return agent.plan_tasks(agent_opts)
    except StepError as e:
        raise CoreError(f"agent part: {e}", 2) from None


def plan_sequence(sweep_part, agent_opts):
    """IF-39: the plans of both parts, without loading a model, taking the GPU lock or creating a run."""
    check_parts(sweep_part, agent_opts)
    grid = sweep_part.get("grid") or sweep.default_grid()
    return {"dry_run": True, "sweep": sweep.plan_run(grid, sweep_part.get("models"), sweep_part.get("where")),
            "agent": _agent_resolve(agent_opts)}


def start_sequence(sweep_part, agent_opts):
    """IF-34: starts a sequence and runs it to the end in this process. `sweep_part` holds grid, models, where and the
    options of `bench run` (sweep.RUN_OPTIONS); `agent_opts` is an options object of `bench agent run`. Both parts are
    checked first, so unusable options start nothing."""
    check_parts(sweep_part, agent_opts)
    grid = sweep_part.get("grid") or sweep.default_grid()
    jobs = sweep.plan_run(grid, sweep_part.get("models"), sweep_part.get("where"))["jobs"]
    _agent_resolve(agent_opts)
    seq_id = runstate.new_run_id()
    runstate.acquire(seq_id, "sequence")
    try:
        runstate.new_run_dir(seq_id)
        runstate.write_state(runstate.run_dir(seq_id) / "plan.json", {
            "kind": "sequence", "sweep": {"grid": grid, "models": sweep_part.get("models"),
                                          "where": sweep_part.get("where"),
                                          "options": {k: sweep_part[k] for k in sweep.RUN_OPTIONS}},
            "agent": vars(agent_opts)})
        runstate.init_files(seq_id)
        status = runstate.Status(seq_id, {"kind": "sequence", "state": "starting", "phase": "starting", "reason": "",
                                          "started": time.time(), "sweep_run": None, "agent_run": None})
        return _run(seq_id, status, jobs=jobs, grid=grid)
    finally:
        runstate.release(seq_id)


def resume_sequence(seq_id, from_job=None, redo_failed=False, allow_env_change=False, source="cli"):
    """IF-46, IF-47 (T10): a sequence that is stopped or aborted in the sweep phase, or whose process is gone in the
    sweep phase (after a reboot, extended 2026-12-03), continues in a new process: first its sweep by the sweep's own
    resume rules, then the agent run. A sequence that ended in the agent phase, or in any other state, is refused."""
    st = runstate.read_status(seq_id) or {}
    if st.get("kind") != "sequence":
        raise CoreError(f"run {seq_id} is not a sequence")
    if runstate.runner_alive(st):
        raise CoreError(f"sequence {seq_id} is active; `bench resume` without --run asks it to continue")
    state, phase = st.get("state"), st.get("phase")
    if state in runstate.ACTIVE_STATES:
        state = "gone"
    if state not in ("stopped", "aborted", "gone"):
        raise CoreError(f"sequence {seq_id} is {state}; only a sequence that is stopped, aborted or gone in the sweep "
                        "phase can be resumed")
    if phase == "agent":
        raise CoreError(f"sequence {seq_id} " + ("is gone" if state == "gone" else f"ended {state}") +
                        f" in the agent phase; an agent run cannot be resumed, only closed (`bench close {seq_id}`)")
    sweep_id = st.get("sweep_run")
    plan = runstate.read_state(runstate.run_dir(sweep_id) / "plan.json") if sweep_id else None
    runstate.acquire(seq_id, "sequence")
    try:
        if plan:
            sweep.prepare_resume(sweep_id, plan, from_job, allow_env_change)
        runstate.init_files(seq_id)
        runstate.send(seq_id, "run", source=source)
        kept = {k: v for k, v in st.items() if k not in ("schema_version", "run", "heartbeat", "pid", "pid_created")}
        status = runstate.Status(seq_id, {**kept, "state": "starting", "phase": "starting", "reason": "",
                                          "resumed": time.time()})
        if plan:
            return _run(seq_id, status, resume_sweep=sweep_id, redo_failed=redo_failed)
        seq_plan = runstate.read_state(runstate.run_dir(seq_id) / "plan.json")  # stopped before its sweep existed
        part = seq_plan["sweep"]
        jobs = sweep.plan_run(part["grid"], part.get("models"), part.get("where"))["jobs"]
        return _run(seq_id, status, jobs=jobs, grid=part["grid"])
    finally:
        runstate.release(seq_id)


class Watcher:
    """Passes new requests of the sequence on to the run of the current phase, and shows the state of the sweep
    (running or paused) as the state of the sequence (T4, T5)."""

    def __init__(self, seq_id, status):
        self.seq_id, self.status = seq_id, status
        self.child, self.mirror = None, False
        self.seen = runstate.control(seq_id).get("ts")
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def follow(self, child, mirror):
        self.child, self.mirror = child, mirror

    def tick(self):
        child = self.child
        if not child or not runstate.status_path(child).exists():
            return
        c = runstate.control(self.seq_id)
        if c.get("ts") != self.seen:
            self.seen = c.get("ts")
            if c.get("cmd") in ("pause", "stop", "run"):
                runstate.send(child, c["cmd"], bool(c.get("now")), c.get("source") or "runner")
        if self.mirror:
            st = runstate.read_status(child) or {}
            if st.get("state") in ("running", "paused") and st.get("state") != self.status.data.get("state"):
                self.status.update(state=st["state"], reason=st.get("reason") if st["state"] == "paused" else "")

    def _loop(self):
        while not self._stop.wait(FORWARD_S):
            try:
                self.tick()
            except (OSError, CoreError):
                pass  # the display must never stop the sequence

    def close(self):
        self._stop.set()
        self._thread.join(timeout=5)


def _run(seq_id, status, jobs=None, grid=None, resume_sweep=None, redo_failed=False):
    """The sequence from its sweep phase to its end; returns the result with the exit code (0 done or stopped by the
    user, 3 aborted)."""
    plan = runstate.read_state(runstate.run_dir(seq_id) / "plan.json")
    watcher = Watcher(seq_id, status)
    final, phase, reason = "aborted", "sweep", ""
    try:
        status.update(state="running", phase="sweep")  # T1, T10
        sweep_id = resume_sweep
        if not sweep_id:
            if runstate.control(seq_id).get("cmd") == "stop":
                final, reason = "stopped", "stopped before the sweep started; the agent run was not created"
                return _result(seq_id, status, watcher, final, phase, reason)
            sweep_id = runstate.new_run_id()
            sweep.create_sweep(sweep_id, grid, jobs, plan["sweep"]["options"], parent=seq_id)
            status.update(sweep_run=sweep_id)
        with runstate.logging_to(seq_id):
            log(f"sequence {seq_id}: sweep {sweep_id}" + (" resumed" if resume_sweep else ""))
        watcher.follow(sweep_id, mirror=True)
        with runstate.logging_to(sweep_id):
            sweep.execute(sweep_id, redo_failed=redo_failed)
        watcher.follow(None, mirror=False)
        swept = (runstate.read_status(sweep_id) or {}).get("state")
        if swept != "done":  # IF-35, T6, T7: the agent run is not created
            final = "stopped" if swept == "stopped" else "aborted"
            reason = f"the sweep {sweep_id} ended {swept}; the agent run was not started"
            return _result(seq_id, status, watcher, final, phase, reason)
        phase = "agent"
        status.update(state="running", phase="agent", reason="")  # T2
        if runstate.control(seq_id).get("cmd") == "stop":  # asked between the two runs
            final, reason = "stopped", ("stopped after the sweep; the agent run was not created (start it alone with "
                                        "`bench agent run`)")
            return _result(seq_id, status, watcher, final, phase, reason)
        opts = argparse.Namespace(**plan["agent"])
        opts.dry_run = False
        with runstate.logging_to(seq_id):
            log(f"sequence {seq_id}: sweep {sweep_id} done, starting the agent run")

        def started(agent_id):
            status.update(agent_run=agent_id)
            watcher.follow(agent_id, mirror=False)

        try:
            agent.run_tasks(opts, parent=seq_id, on_start=started)
        except KeyboardInterrupt:
            pass  # the agent run has recorded itself as stopped
        agent_id = status.data.get("agent_run")
        ran = (runstate.read_status(agent_id) or {}).get("state") if agent_id else None
        final = {"done": "done", "stopped": "stopped"}.get(ran, "aborted")  # T3, T8, T9
        reason = "" if final == "done" else f"the agent run {agent_id} ended {ran}"
        return _result(seq_id, status, watcher, final, phase, reason)
    except KeyboardInterrupt:
        final, reason = "stopped", "stopped by user"
        return _result(seq_id, status, watcher, final, phase, reason)
    except Exception as e:  # as for a sweep: the sequence ends aborted with the error as its reason
        return _result(seq_id, status, watcher, "aborted", phase, str(e) or repr(e))


def _result(seq_id, status, watcher, final, phase, reason):
    watcher.close()
    status.close(state=final, phase=phase, reason=reason)
    with runstate.logging_to(seq_id):
        log(f"sequence {seq_id}: {final.upper()} in the {phase} phase" + (f": {reason}" if reason else ""))
    return {"run": seq_id, "kind": "sequence", "state": final, "phase": phase, "reason": reason,
            "sweep_run": status.data.get("sweep_run"), "agent_run": status.data.get("agent_run"),
            "exit_code": 3 if final == "aborted" else 0}
