"""Offline tests of the agent details while running (IF-28 to IF-31): the harness's ATTEMPT: lines, the run state that
the core keeps from them, and `bench status`."""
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
from bench.core import agent, progress, runstate, sweep  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness_skip import needs_harness  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
WINDOWS = os.name == "nt"


def start(task, n):
    return "ATTEMPT:" + json.dumps({"event": "start", "task": task, "attempt": n})


def end(task, n, status="done", rounds=2, seconds=1.5):
    return "ATTEMPT:" + json.dumps({"event": "end", "task": task, "attempt": n, "status": status, "rounds": rounds,
                                   "toolCalls": 1, "seconds": seconds})


class PrintingHarness:
    """Stands in for the node process: prints the given lines, then exits."""

    def __init__(self, lines):
        self.lines = [line + "\n" for line in lines]
        self.done = threading.Event()
        test = self

        class Out:
            def __iter__(self):
                yield from test.lines
                test.done.set()

            def close(self):
                pass

        self.stdout = Out()
        self.stderr = type("Empty", (), {"__iter__": lambda s: iter(()), "close": lambda s: None})()
        self.stdin = type("In", (), {"write": lambda s, t: None, "flush": lambda s: None, "close": lambda s: None})()

    def poll(self):
        return 0 if self.done.is_set() else None

    def wait(self, timeout=None):
        self.done.wait(timeout)
        if not self.done.is_set():
            raise agent.subprocess.TimeoutExpired("node", timeout)
        return 0

    def kill(self):
        self.done.set()


class FakeStatus:
    def __init__(self):
        self.data = {}

    def update(self, **kw):
        self.data.update(json.loads(json.dumps(kw)))


class StateDirTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(runstate, "STATE", Path(self.dir.name))
        self.patch.start()
        agent.USER_STOP.clear()
        progress.set_sink(None)

    def tearDown(self):
        progress.set_sink(None)
        self.patch.stop()
        self.dir.cleanup()


class AttemptLinesTest(StateDirTest):
    def test_parse(self):
        self.assertEqual(agent.attempt_event(start("a", 1)), {"event": "start", "task": "a", "attempt": 1})
        self.assertIsNone(agent.attempt_event("a-1: done (1 rounds, 0 tool calls, 0.1 s)"))
        self.assertIsNone(agent.attempt_event("ATTEMPT:{broken"))
        self.assertIsNone(agent.attempt_event('ATTEMPT:{"event": "other"}'))

    def test_attempt_lines_reach_the_callback_and_not_the_log(self):
        lines = [start("a", 1), "a-1: done (2 rounds, 1 tool calls, 1.5 s)", end("a", 1),
                 'RESULT:{"attempts": [], "stopped": false}']
        seen, events = [], []
        progress.set_sink(seen.append)
        with mock.patch.object(agent.subprocess, "Popen", return_value=PrintingHarness(lines)), \
                mock.patch.object(agent.machine, "node_env", return_value={}):
            result = agent.run_harness({"spec": 1}, timeout_s=60, on_attempt=events.append)
        self.assertEqual(result["stopped"], False)
        self.assertEqual([e["event"] for e in events], ["start", "end"])
        text = "\n".join(seen)
        self.assertNotIn("ATTEMPT:", text)
        self.assertIn("a-1: started", text)
        self.assertIn("a-1: done (2 rounds", text)

    def test_a_failing_callback_does_not_stop_the_run(self):
        lines = [start("a", 1), end("a", 1), 'RESULT:{"attempts": [], "stopped": false}']
        progress.set_sink(lambda t: None)
        with mock.patch.object(agent.subprocess, "Popen", return_value=PrintingHarness(lines)), \
                mock.patch.object(agent.machine, "node_env", return_value={}):
            result = agent.run_harness({"spec": 1}, timeout_s=60, on_attempt=lambda e: 1 / 0)
        self.assertEqual(result["attempts"], [])


class AttemptProgressTest(unittest.TestCase):
    def test_counts_current_and_last_five(self):  # IF-28 to IF-30
        status = FakeStatus()
        live = agent.AttemptProgress(status, per_model=4, models=2)
        self.assertEqual((status.data["attempts_done"], status.data["attempts_total"]), (0, 8))
        live.model(1, "m1")
        live.attempt(agent.attempt_event(start("a", 1)))
        c = status.data["current"]
        self.assertEqual((c["n"], c["model"], c["task"], c["repeat"], c["attempts_done"], c["attempts_total"]),
                         (1, "m1", "a", 1, 0, 4))
        live.attempt(agent.attempt_event(end("a", 1, status="limit", rounds=7, seconds=3.2)))
        self.assertEqual((status.data["current"]["task"], status.data["current"]["attempts_done"]), (None, 1))
        self.assertEqual(status.data["last_attempts"], [{"model": "m1", "task": "a", "repeat": 1, "status": "limit",
                                                         "rounds": 7, "seconds": 3.2}])
        for n in range(2, 5):
            live.attempt(agent.attempt_event(start("a", n)))
            live.attempt(agent.attempt_event(end("a", n)))
        live.model(2, "m2")
        self.assertEqual(status.data["current"]["attempts_done"], 0)
        for n in range(1, 3):
            live.attempt(agent.attempt_event(start("b", n)))
            live.attempt(agent.attempt_event(end("b", n)))
        self.assertEqual(status.data["attempts_done"], 6)
        self.assertEqual(status.data["current"]["attempts_done"], 2)
        last = status.data["last_attempts"]
        self.assertEqual([(r["model"], r["task"], r["repeat"]) for r in last],
                         [("m1", "a", 2), ("m1", "a", 3), ("m1", "a", 4), ("m2", "b", 1), ("m2", "b", 2)])
        self.assertFalse(any("passed" in r for r in last))  # attempts are judged after their model (IF-30)


class StatusTest(StateDirTest):
    def living_agent_run(self, run="busy"):
        runstate.new_run_dir(run)
        runstate.init_files(run)
        runstate.write_json(runstate.active_path(), {"run": run, "kind": "agent", "pid": os.getpid(),
                                                     "pid_created": runstate.process_created(os.getpid())})
        runstate.write_json(runstate.status_path(run), {
            "run": run, "kind": "agent", "state": "running", "phase": "running", "heartbeat": time.time(),
            "pid": os.getpid(), "pid_created": runstate.process_created(os.getpid()), "total": 2,
            "job_started": time.time() - 65, "attempts_done": 6, "attempts_total": 40,
            "current": {"n": 2, "model": "qwen3-8b", "task": "chain-2", "repeat": 3, "attempts_done": 2,
                        "attempts_total": 20},
            "last_attempts": [{"model": "qwen3-8b", "task": "chain-2", "repeat": 2, "status": "done", "rounds": 3,
                               "seconds": 4.1}]})
        return run

    @unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
    def test_status_data_and_text(self):  # IF-31
        self.living_agent_run()
        st = sweep.run_status()
        self.assertEqual((st["current"]["task"], st["current"]["repeat"]), ("chain-2", 3))
        self.assertEqual((st["current"]["attempts_done"], st["current"]["attempts_total"]), (2, 20))
        self.assertEqual((st["attempts_done"], st["attempts_total"]), (6, 40))
        self.assertEqual(st["last_attempts"][0]["task"], "chain-2")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["status"]), 0)
        text = out.getvalue()
        self.assertIn("model 2/2 qwen3-8b", text)
        self.assertIn("task chain-2, repeat 3", text)
        self.assertIn("attempts of this model: 2/20", text)
        self.assertIn("attempts of the run: 6/40", text)
        self.assertIn("last attempts", text)
        self.assertNotIn("passed", text)
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["status", "--json"])
        self.assertEqual(json.loads(out.getvalue())["current"]["task"], "chain-2")

    @unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
    def test_status_of_an_older_agent_run_without_the_details(self):
        run = self.living_agent_run()
        st = runstate.read_status(run)
        for key in ("attempts_done", "attempts_total", "last_attempts"):
            st.pop(key)
        st["current"] = {"n": 1, "model": "m"}
        runstate.write_json(runstate.status_path(run), st)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main(["status"]), 0)
        self.assertIn("model 1/2 m", out.getvalue())
        self.assertNotIn("attempts of", out.getvalue())


@needs_harness()
class ScriptedRunStateTest(StateDirTest):
    def test_run_state_follows_the_attempts_of_a_scripted_run(self):
        snapshots = []
        real = agent.AttemptProgress.attempt

        def recording(self_, event):
            real(self_, event)
            snapshots.append((event["event"], runstate.read_status(self_.status.data["run"])))

        a = cli.agent_parser().parse_args(["run", "--repeats", "2", "--scripted",
                                           str(ROOT / "tests" / "agent_scripted.json")])
        progress.set_sink(lambda t: None)
        with mock.patch.object(agent.AttemptProgress, "attempt", recording):
            result = agent.run_tasks(a)
        run = result["run"]
        try:
            self.assertEqual(len(snapshots), 16)  # 4 tasks x 2 repeats, a start and an end each
            kind, first = snapshots[0]
            self.assertEqual((kind, first["current"]["task"], first["current"]["repeat"]), ("start", "file-marker", 1))
            kind, last = snapshots[-1]
            self.assertEqual((last["attempts_done"], last["attempts_total"]), (8, 8))
            self.assertEqual(len(last["last_attempts"]), 5)
            final = runstate.read_status(run)
            self.assertEqual((final["state"], final["attempts_done"]), ("done", 8))
            log = runstate.log_path(run).read_text(encoding="utf-8")
            self.assertIn("file-marker-1: started", log)
            self.assertNotIn("ATTEMPT:", log)
        finally:
            (ROOT / "results" / f"agent_{run}.jsonl").unlink(missing_ok=True)
            shutil.rmtree(ROOT / "results" / "agent" / run, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
