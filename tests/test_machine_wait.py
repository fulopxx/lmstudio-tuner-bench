"""Offline tests of the machine check before GPU work (IF-49 to IF-56): a sweep checks before every job and pauses
while the machine is not ready; an agent run checks before every model and waits, without a result row, until the
machine is ready or the run is stopped."""
import io
import json
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.cli import main as cli  # noqa: E402
from bench.core import agent, progress, runstate, sweep  # noqa: E402
from bench.core.smoke import StepError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class SweepCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patch = mock.patch.object(runstate, "STATE", Path(self.dir.name))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_no_load_while_the_check_fails(self):  # IF-49
        runner = sweep.Runner("r", {"options": {"min_free_mib": 3500, "max_util": 30}, "env": {}}, mock.Mock())
        runner.ensure_ready = mock.Mock(side_effect=sweep.Blocked("GPU 80% busy"))
        job = {"id": "m|c", "model": "m", "config": "c", "settings": {}}
        with mock.patch.object(sweep, "sdk_load") as load, mock.patch.object(sweep, "gpu_state") as gpu:
            with self.assertRaisesRegex(sweep.Blocked, "GPU 80% busy"):
                runner.run_job(job, {"path": "p"})
        load.assert_not_called()
        gpu.assert_not_called()

    def test_busy_retry_0_stays_paused_until_resume(self):  # IF-51
        sleeps = []

        def sleep(_):
            sleeps.append(1)
            if len(sleeps) == 5:
                sweep.send("r", "run", source="cli")  # `bench resume`
            self.assertLess(len(sleeps), 50, "wait_paused did not return")

        sweep.write_json(runstate.control_path("r"), {"cmd": "pause", "now": False, "ts": 1})
        runner = sweep.Runner("r", {"options": {"busy_retry_s": 0}, "env": {}}, mock.Mock())
        runner.ensure_ready = mock.Mock(return_value=(0, 0))
        with mock.patch.object(sweep, "environment", return_value={}), mock.patch.object(sweep, "log"), \
                mock.patch.object(sweep.time, "sleep", sleep):
            self.assertEqual(runner.wait_paused("GPU busy", auto=True), "run")
        self.assertEqual(len(sleeps), 5)  # no automatic check before the resume
        self.assertEqual(runner.ensure_ready.call_count, 1)


class AgentWaitTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patches = [mock.patch.object(runstate, "STATE", Path(self.dir.name) / "state"),
                        mock.patch.object(agent, "ROOT", Path(self.dir.name)),
                        mock.patch.object(agent, "harness_problem", lambda: None)]
        for p in self.patches:
            p.start()
        agent.USER_STOP.clear()

    def tearDown(self):
        agent.USER_STOP.clear()
        for p in self.patches:
            p.stop()
        self.dir.cleanup()
        progress.set_sink(None)

    def options(self, *extra):
        return cli.agent_parser().parse_args(["run", "--tasks", str(ROOT / "tasks" / "examples.json"),
                                              "--repeats", "1", "--models", "first,second", *extra])

    def test_waits_until_ready_then_loads_without_a_row(self):  # IF-52, IF-53, IF-54
        events, phases = [], []
        checks = [StepError("fail", "GPU 80% busy"), StepError("fail", "GPU 80% busy"), None, None]

        def machine_ready(*args):
            events.append("check")
            st = runstate.read_status(self.run_id())
            phases.append((st["phase"], st["state"], st.get("reason")))
            result = checks.pop(0)
            if result:
                raise result

        def run_model(a, model, *rest):
            events.append(f"load {model}")
            return [], {"attempts": [], "stopped": False}, {"model": model}

        with mock.patch.object(agent, "machine_ready", machine_ready), mock.patch.object(agent, "run_model", run_model):
            result = agent.run_tasks(self.options("--busy-retry", "1"))
        self.assertEqual(events, ["check", "check", "check", "load first", "check", "load second"])
        self.assertEqual(phases[1], (agent.WAITING_PHASE, "running", "GPU 80% busy"))  # IF-53: still running
        self.assertEqual(phases[3][0], "running")  # the phase is back after the wait
        self.assertEqual(result["rows"], [])  # IF-54: no row for the wait
        self.assertEqual(runstate.read_status(result["run"])["state"], "done")

    def run_id(self):
        return next((runstate.STATE / "runs").iterdir()).name

    def test_stop_while_waiting(self):  # IF-56
        def machine_ready(*args):
            raise StepError("fail", "a model is loaded that this run did not load")

        def stop_soon():
            time.sleep(0.3)
            runstate.send(self.run_id(), "stop", source="cli")

        with mock.patch.object(agent, "machine_ready", machine_ready), \
                mock.patch.object(agent, "run_model") as run_model:
            import threading
            threading.Thread(target=stop_soon).start()
            started = time.time()
            result = agent.run_tasks(self.options("--busy-retry", "60"))
            took = time.time() - started
        run_model.assert_not_called()
        self.assertLess(took, 2.5)
        self.assertEqual(result["rows"], [])
        self.assertEqual(runstate.read_status(result["run"])["state"], "stopped")

    def test_status_shows_the_wait(self):  # IF-53
        st = {"run": "r", "kind": "agent", "state": "running", "alive": True, "gone": False, "total": 2,
              "current": {"n": 1, "model": "first", "phase": agent.WAITING_PHASE, "elapsed_s": 5},
              "reason": "GPU 80% busy", "heartbeat_late_s": None, "pid": 1, "requested": None, "last_request": None}
        text = cli.status_text(st, False)
        self.assertRegex(text, r"now: model 1/2 first \([^)]*\), waiting for the machine")
        self.assertIn("reason: GPU 80% busy", text)


class BusyRetryOptionTest(unittest.TestCase):  # IF-55
    def test_default_and_refused_values(self):
        a = cli.agent_parser().parse_args(["run", "--model", "m"])
        self.assertEqual(a.busy_retry_s, 90)
        for bad in ("0", "-5"):
            with self.subTest(value=bad), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cli.agent_parser().parse_args(["run", "--model", "m", "--busy-retry", bad])

    def test_sequence_passes_it_to_the_agent_part(self):
        a = cli.bench_parser().parse_args(["sequence", "--grid", "g.json", "--agent-model", "m",
                                           "--agent-busy-retry", "30"])
        _, agent_opts = cli.sequence_parts(a)
        self.assertEqual(agent_opts.busy_retry_s, 30)
        self.assertEqual(a.busy_retry_s, sweep.BUSY_RETRY_S)  # the sweep part keeps its own


if __name__ == "__main__":
    unittest.main()
