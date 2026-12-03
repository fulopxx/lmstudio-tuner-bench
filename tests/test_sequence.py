"""Offline tests of `bench sequence`: a sweep, then an agent run, with one start (IF-34 to IF-48, the state machine of
docs/architecture.md section 5, "Sequence"). The sweep is faked (no GPU); the agent part is faked too, except in one
test that runs scripted replies through the harness."""
import argparse
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.cli import main as cli  # noqa: E402
from bench.core import agent, progress, runs, runstate, sequence, sweep  # noqa: E402
from bench.core.progress import CoreError  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_skip import needs_harness  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCRIPTED = str(ROOT / "tests" / "agent_scripted.json")
WINDOWS = os.name == "nt"
CATALOG = {"m": {"path": "m.gguf", "paramsString": "1B"}}
ENV = {"runtime": "llama.cpp-cuda", "driver": "1", "loader": "@lmstudio/sdk 2.1.0"}


def wait_for(condition, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        value = condition()
        if value:
            return value
        time.sleep(0.05)
    raise AssertionError("condition not reached in time")


class FakeSweep:
    """Stands in for sweep.execute: writes the status of the sweep like the real runner, obeys pause, stop and resume
    in its control file, and ends with `final` once `finish` is set."""

    def __init__(self, final="done", finish_at_once=True):
        self.final, self.finish = final, threading.Event()
        if finish_at_once:
            self.finish.set()
        self.calls, self.seen_lock = [], []

    def __call__(self, run_id, redo_failed=False):
        self.calls.append((run_id, redo_failed))
        self.seen_lock.append(runstate.active())
        runstate.init_files(run_id)
        plan = runstate.read_state(runstate.run_dir(run_id) / "plan.json")
        st = runstate.Status(run_id, {"kind": "sweep", "state": "running", "phase": "running", "total": 1,
                                      "started": time.time(), "parent": plan.get("parent")})
        state = self.final
        while True:
            c = runstate.control(run_id)
            if c["cmd"] == "stop":
                state = "stopped"
                break
            if c["cmd"] == "pause":
                st.update(state="paused", reason="paused by user")
            elif c["cmd"] == "run" and st.data["state"] == "paused":
                st.update(state="running", reason="")
            elif self.finish.is_set() and st.data["state"] == "running":
                break
            time.sleep(0.05)
        st.close(state=state, phase=state)
        return 0 if state != "aborted" else 3


class FakeAgent:
    """Stands in for agent.run_tasks: an agent run with its state files, parent and the given end state; obeys stop."""

    def __init__(self, final="done", finish_at_once=True):
        self.final, self.finish = final, threading.Event()
        if finish_at_once:
            self.finish.set()
        self.calls, self.seen_lock = [], []

    def __call__(self, opts, on_model_done=None, parent=None, on_start=None):
        run_id = runstate.new_run_id()
        self.calls.append((run_id, opts, parent))
        self.seen_lock.append(runstate.active())
        runstate.new_run_dir(run_id)
        runstate.init_files(run_id)
        st = runstate.Status(run_id, {"kind": "agent", "state": "running", "phase": "running", "total": 1,
                                      "started": time.time(), "parent": parent})
        on_start(run_id)
        state = self.final
        while not self.finish.is_set():
            if runstate.control(run_id)["cmd"] == "stop":
                state = "stopped"
                break
            time.sleep(0.05)
        st.close(state=state, phase=state)
        return {"run": run_id, "rows": []}


def sweep_part(**kw):
    return {"grid": str(ROOT / "configs" / "quick.json"), "models": "m", "where": None,
            **{k: 1 for k in sweep.RUN_OPTIONS}, **kw}


def agent_opts(**kw):
    a = cli.agent_parser().parse_args(["run", "--model", "x", "--repeats", "1"])
    del a.json, a.dry_run
    for k, v in kw.items():
        setattr(a, k, v)
    return a


class SequenceTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        (root / "results").mkdir()
        self.sweep_fake, self.agent_fake = FakeSweep(), FakeAgent()
        self.patches = [mock.patch.object(runstate, "STATE", root / "state"), mock.patch.object(sweep, "ROOT", root),
                        mock.patch.object(sweep, "model_catalog", return_value=CATALOG),
                        mock.patch.object(sweep, "environment", return_value=ENV),
                        mock.patch.object(agent, "harness_problem", return_value=None),
                        mock.patch.object(sweep, "execute", side_effect=lambda *a, **k: self.sweep_fake(*a, **k)),
                        mock.patch.object(agent, "run_tasks", side_effect=lambda *a, **k: self.agent_fake(*a, **k)),
                        mock.patch.object(sequence, "FORWARD_S", 0.05),
                        # run ids without waiting for the next second (a sequence creates three runs)
                        mock.patch.object(runstate, "new_run_id", side_effect=self.next_id)]
        self.ids = 0
        for p in self.patches:
            p.start()
        progress.set_sink(lambda text: None)

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        progress.set_sink(None)
        self.dir.cleanup()

    def next_id(self):
        self.ids += 1
        return f"20260101_{self.ids:06d}"

    def start(self, **kw):
        return sequence.start_sequence(sweep_part(), agent_opts(**kw))

    def start_in_background(self):
        box = {}
        thread = threading.Thread(target=lambda: box.update(result=self.start()), daemon=True)
        thread.start()
        seq = wait_for(lambda: (runstate.active() or {}).get("run"))
        return seq, thread, box

    def status(self, run_id):
        return runstate.read_status(run_id) or {}


class PartsTest(SequenceTest):
    def test_both_parts_are_required(self):  # IF-37
        cases = [({}, agent_opts(), "sweep part"), (sweep_part(), agent_opts(model=None), "bench run"),
                 ({"grid": None, "models": None, "where": None}, agent_opts(), "bench agent run")]
        for part, opts, text in cases:
            with self.subTest(text=text), self.assertRaisesRegex(CoreError, text) as e:
                sequence.start_sequence(part, opts)
            self.assertEqual(e.exception.code, 2)
        self.assertFalse((runstate.STATE / "runs").exists())  # nothing was created

    def test_cli_refusal_names_the_other_command(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["sequence", "--json", "--agent-model", "x"])
        self.assertEqual(code, 2)
        self.assertIn("bench agent run", json.loads(out.getvalue())["error"]["message"])

    def test_agent_options_are_the_agent_run_options_with_a_prefix(self):  # IF-38
        tree = cli.command_tree()
        cmd = {c["name"]: c for c in tree["commands"]}
        seq = {o["name"]: o for o in cmd["sequence"]["options"]}
        run = {o["name"]: o for o in next(c for c in cmd["agent"]["commands"] if c["name"] == "run")["options"]}
        copied = {n: o for n, o in run.items() if n not in ("--json", "--dry-run")}
        self.assertTrue(copied)
        for name, o in copied.items():
            twin = seq["--agent-" + name[2:]]
            self.assertEqual((twin["type"], twin["default"], twin["required"]), (o["type"], o["default"],
                                                                                  o["required"]), name)
        sweep_names = {o["name"] for o in next(c for c in tree["commands"] if c["name"] == "run")["options"]}
        self.assertTrue(sweep_names <= set(seq))  # and the sweep part has the options of `bench run`

    def test_a_new_agent_option_appears_in_the_sequence(self):  # IF-38, generated from the agent parser
        real = cli.add_agent_commands

        def more(sub):
            real(sub)
            sub.choices["run"].add_argument("--brand-new", help="x")

        with mock.patch.object(cli, "add_agent_commands", more):
            names = [f for a in cli.agent_run_options() for f in a.option_strings]
            seq_parser = next(p for n, p, _ in cli.subcommands(cli.bench_parser()) if n == "sequence")
        self.assertIn("--brand-new", names)
        self.assertIn("--agent-brand-new", [f for a in seq_parser._actions for f in a.option_strings])

    def test_dry_run_gives_both_plans_and_creates_nothing(self):  # IF-39
        plan = sequence.plan_sequence(sweep_part(), agent_opts())
        self.assertEqual([j["model"] for j in plan["sweep"]["jobs"]][:1], ["m"])
        self.assertEqual(plan["agent"]["models"][0]["model"], "x")
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["sequence", "--grid", sweep_part()["grid"], "--models", "m", "--agent-model", "x",
                             "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("agent part, after the sweep is done", out.getvalue())
        self.assertFalse((runstate.STATE / "runs").exists())
        self.assertIsNone(runstate.active())
        self.assertEqual(self.sweep_fake.calls + self.agent_fake.calls, [])

    def test_the_final_line_is_printed_once(self):  # found in the live check of 2026-12-03
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["sequence", "--grid", sweep_part()["grid"], "--models", "m", "--agent-model", "x"])
        text = out.getvalue()
        self.assertEqual(code, 0, text)
        self.assertEqual(text.count("in the agent phase"), 1, text)
        self.assertIn("sweep run: 20260101_", text)

    def test_agent_part_errors_are_checked_before_the_start(self):  # IF-27 for the agent part
        with self.assertRaisesRegex(CoreError, "agent part: no task matches --only nope"):
            self.start(only="nope")
        self.assertFalse((runstate.STATE / "runs").exists())


@unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
class StatesTest(SequenceTest):
    def test_sweep_then_agent_run_with_one_lock(self):  # IF-34, IF-36, IF-40, IF-41, T1 to T3
        result = self.start()
        seq = result["run"]
        self.assertEqual((result["state"], result["phase"], result["exit_code"]), ("done", "agent", 0))
        st = self.status(seq)
        self.assertEqual((st["kind"], st["state"], st["phase"]), ("sequence", "done", "agent"))
        sweep_id, agent_id = st["sweep_run"], st["agent_run"]
        self.assertTrue(sweep_id and agent_id)
        self.assertEqual(self.status(sweep_id)["parent"], seq)
        self.assertEqual(self.status(agent_id)["parent"], seq)
        self.assertEqual(self.agent_fake.calls[0][2], seq)
        for lock in self.sweep_fake.seen_lock + self.agent_fake.seen_lock:  # IF-36: the sequence holds the lock
            self.assertEqual((lock["run"], lock["kind"]), (seq, "sequence"))
        self.assertIsNone(runstate.active())
        self.assertEqual(sweep.latest_run(), sweep_id)  # the sweep is the latest sweep, as for `bench run`
        plan = runstate.read_state(runstate.run_dir(seq) / "plan.json")
        self.assertEqual((plan["kind"], plan["agent"]["model"]), ("sequence", "x"))

    def test_another_run_is_refused_during_and_between_the_two_runs(self):  # IF-36
        self.sweep_fake.finish.clear()
        self.agent_fake.finish.clear()
        seq, thread, box = self.start_in_background()
        for phase in ("sweep", "agent"):
            wait_for(lambda: self.status(seq).get("phase") == phase)
            with self.subTest(phase=phase), self.assertRaisesRegex(CoreError, f"another run is active"):
                runstate.acquire("other", "sweep")
            self.sweep_fake.finish.set()
        self.agent_fake.finish.set()
        thread.join(10)
        self.assertEqual(box["result"]["state"], "done")

    def test_a_sweep_that_is_not_done_starts_no_agent_run(self):  # IF-35, T7
        self.sweep_fake.final = "aborted"
        result = self.start()
        self.assertEqual((result["state"], result["phase"], result["exit_code"]), ("aborted", "sweep", 3))
        self.assertIn(f"the sweep {result['sweep_run']} ended aborted", result["reason"])
        self.assertIsNone(result["agent_run"])
        self.assertEqual(self.agent_fake.calls, [])

    def test_stop_in_the_sweep_phase(self):  # IF-43, T6
        self.sweep_fake.finish.clear()
        seq, thread, box = self.start_in_background()
        wait_for(lambda: self.status(seq).get("sweep_run") and
                 runstate.read_status(self.status(seq)["sweep_run"]))
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["stop"]), 0)
        self.assertIn(f"stop requested for sequence {seq} (sweep phase", out.getvalue())
        thread.join(10)
        result = box["result"]
        self.assertEqual((result["state"], result["phase"], result["exit_code"]), ("stopped", "sweep", 0))
        self.assertEqual(runstate.control(result["sweep_run"])["source"], "cli")
        self.assertEqual(self.agent_fake.calls, [])
        self.assertIsNone(result["agent_run"])

    def test_pause_and_resume_in_the_sweep_phase(self):  # IF-44, T4, T5
        self.sweep_fake.finish.clear()
        seq, thread, box = self.start_in_background()
        wait_for(lambda: self.status(seq).get("sweep_run") and
                 runstate.read_status(self.status(seq)["sweep_run"]))
        sweep.request_control("pause", source="web")
        wait_for(lambda: self.status(seq)["state"] == "paused")
        st = sweep.run_status()
        self.assertEqual((st["kind"], st["state"], st["sequence"]["state"]), ("sweep", "paused", "paused"))
        self.assertIn(f"sequence {seq}   state: PAUSED   phase: sweep", cli.status_text(st, False))
        self.assertEqual(sweep.resume_run()["message"], "resume requested")
        wait_for(lambda: self.status(seq)["state"] == "running")
        self.sweep_fake.finish.set()
        thread.join(10)
        self.assertEqual(box["result"]["state"], "done")

    def test_agent_phase_refuses_pause_and_accepts_stop(self):  # IF-45, T8
        self.agent_fake.finish.clear()
        seq, thread, box = self.start_in_background()
        wait_for(lambda: self.status(seq).get("agent_run") and runstate.read_status(self.status(seq)["agent_run"]))
        with self.assertRaisesRegex(CoreError, "agent phase; an agent run cannot be paused"):
            sweep.request_control("pause")
        with self.assertRaisesRegex(CoreError, "agent phase"):
            sweep.resume_run()
        st = sweep.run_status()
        self.assertEqual((st["kind"], st["sequence"]["phase"]), ("agent", "agent"))
        sweep.request_control("stop")
        thread.join(10)
        result = box["result"]
        self.assertEqual((result["state"], result["phase"]), ("stopped", "agent"))
        self.assertIn("ended stopped", result["reason"])

    def test_agent_run_that_aborts(self):  # T9
        self.agent_fake.final = "aborted"
        result = self.start()
        self.assertEqual((result["state"], result["phase"], result["exit_code"]), ("aborted", "agent", 3))

    def test_resume_a_stopped_sequence(self):  # IF-46, T10
        self.sweep_fake.final = "stopped"
        first = self.start()
        self.assertEqual((first["state"], first["phase"]), ("stopped", "sweep"))
        self.sweep_fake.final = "done"
        result = sweep.resume_run(first["run"], redo_failed=True)
        self.assertEqual((result["state"], result["phase"], result["exit_code"]), ("done", "agent", 0))
        self.assertEqual(self.sweep_fake.calls[-1], (first["sweep_run"], True))  # the same sweep, its own rules
        self.assertEqual(result["sweep_run"], first["sweep_run"])
        self.assertEqual(len(self.agent_fake.calls), 1)
        self.assertEqual(self.status(first["run"])["state"], "done")

    def test_resume_an_aborted_sequence_through_the_cli(self):  # IF-46
        self.sweep_fake.final = "aborted"
        seq = self.start()["run"]
        self.sweep_fake.final = "done"
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["resume", "--run", seq, "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["state"], "done")

    def test_resume_is_refused_after_the_agent_phase_or_when_done(self):  # IF-47
        self.agent_fake.final = "stopped"
        stopped = self.start()["run"]
        with self.assertRaisesRegex(CoreError, "in the agent phase; an agent run cannot be resumed"):
            sweep.resume_run(stopped)
        self.agent_fake.final = "done"
        done = self.start()["run"]
        with self.assertRaisesRegex(CoreError, "is done"):
            sweep.resume_run(done)

    def test_runs_lists_the_sequence_and_its_runs(self):  # IF-42
        result = self.start()
        rows = {r["run"]: r for r in runs.list_runs()["runs"]}
        seq = rows[result["run"]]
        self.assertEqual((seq["kind"], seq["state"], seq["phase"], seq["done"], seq["total"]),
                         ("sequence", "done", "agent", 2, 2))
        self.assertEqual((seq["sweep_run"], seq["agent_run"]), (result["sweep_run"], result["agent_run"]))
        self.assertEqual(rows[result["sweep_run"]]["parent"], result["run"])
        self.assertEqual(rows[result["agent_run"]]["parent"], result["run"])
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["runs"])
        self.assertIn(f"sequence done", " ".join(out.getvalue().split()))
        self.assertIn(f"in sequence {result['run']}", out.getvalue())

    def gone_sequence(self, phase="sweep", **fields):
        gone = runstate.new_run_id()
        runstate.new_run_dir(gone)
        runstate.write_state(runstate.status_path(gone), {"run": gone, "kind": "sequence", "state": "running",
                                                          "phase": phase, "heartbeat": time.time() - 600, **fields})
        return gone

    def test_resume_a_sequence_whose_process_is_gone_in_the_sweep_phase(self):  # IF-46, T10 extended 2026-12-03
        self.sweep_fake.final = "stopped"
        first = self.start()  # a real sequence with its sweep; then its process "dies" in the sweep phase
        st = self.status(first["run"])
        runstate.write_state(runstate.status_path(first["run"]), {**st, "state": "running", "phase": "sweep",
                                                                   "heartbeat": time.time() - 600, "pid": 0})
        self.assertEqual(next(r["state"] for r in runs.list_runs()["runs"] if r["run"] == first["run"]), "gone")
        self.sweep_fake.final = "done"
        result = sweep.resume_run(first["run"])
        self.assertEqual((result["state"], result["phase"], result["sweep_run"]), ("done", "agent", first["sweep_run"]))
        self.assertEqual(self.sweep_fake.calls[-1][0], first["sweep_run"])
        self.assertEqual(len(self.agent_fake.calls), 1)

    def test_a_sequence_gone_in_the_agent_phase_is_not_resumed(self):  # IF-47
        gone = self.gone_sequence(phase="agent")
        with self.assertRaisesRegex(CoreError, "is gone in the agent phase; an agent run cannot be resumed"):
            sweep.resume_run(gone)

    def test_close(self):  # IF-48, T12 to T14
        self.sweep_fake.final = "stopped"
        stopped = self.start()["run"]
        self.sweep_fake.final = "aborted"
        aborted = self.start()["run"]
        gone = self.gone_sequence()
        for run_id, before in ((stopped, "stopped"), (aborted, "aborted"), (gone, "gone")):
            with self.subTest(state=before):
                self.assertEqual(runs.close_run(run_id)["closed_from"], before)
                self.assertEqual(self.status(run_id)["state"], "closed")
        with self.assertRaisesRegex(CoreError, "is closed"):
            sweep.resume_run(stopped)
        self.sweep_fake.final = "done"
        done = self.start()["run"]
        with self.assertRaisesRegex(CoreError, "is done"):
            runs.close_run(done)


@needs_harness()
@unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
class ScriptedAgentPartTest(unittest.TestCase):
    def test_sequence_with_a_scripted_agent_run_through_the_harness(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            patches = [mock.patch.object(runstate, "STATE", root / "state"),
                       mock.patch.object(sweep, "model_catalog", return_value=CATALOG),
                       mock.patch.object(sweep, "environment", return_value=ENV),
                       mock.patch.object(sweep, "execute", side_effect=FakeSweep())]
            for p in patches:
                p.start()
            out = io.StringIO()
            try:
                with redirect_stdout(out):
                    code = cli.main(["sequence", "--json", "--models", "m", "--agent-scripted", SCRIPTED,
                                     "--agent-repeats", "1"])
                doc = json.loads(out.getvalue())
                self.assertEqual((code, doc["state"], doc["phase"]), (0, "done", "agent"), doc)
                agent_st = runstate.read_status(doc["agent_run"])
                self.assertEqual((agent_st["state"], agent_st["parent"], agent_st["attempts_done"]),
                                 ("done", doc["run"], 4))
            finally:
                for p in reversed(patches):
                    p.stop()
                progress.set_sink(None)
                if "doc" in locals():
                    (ROOT / "results" / f"agent_{doc['agent_run']}.jsonl").unlink(missing_ok=True)
                    shutil.rmtree(ROOT / "results" / "agent" / doc["agent_run"], ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
