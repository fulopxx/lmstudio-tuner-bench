"""Offline tests of `env` and `env_change` in the status documents (IF-76): what a run was measured with, and what
changed when the core aborted or kept paused a run because of the environment."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.cli import main as cli  # noqa: E402
from bench.core import progress, runstate, sweep  # noqa: E402

OLD = {"runtime": "cuda@2.83.0", "driver": "560.94", "loader": "@lmstudio/sdk 2.1.0", "app": "1.2.0+2"}
NEW = {"runtime": "cuda@2.90.0", "driver": "560.94", "loader": "@lmstudio/sdk 2.1.0", "app": "1.2.4+1"}


class EnvDiffTest(unittest.TestCase):
    def test_names_every_changed_field_with_both_values(self):
        diff = sweep.env_diff(OLD, NEW)
        self.assertEqual(diff["runtime"], {"plan": "cuda@2.83.0", "now": "cuda@2.90.0"})
        self.assertEqual(diff["app"], {"plan": "1.2.0+2", "now": "1.2.4+1"})
        self.assertNotIn("driver", diff)

    def test_the_application_version_alone_is_no_change(self):
        self.assertIsNone(sweep.env_diff(OLD, {**OLD, "app": "1.2.4+1"}))

    def test_an_unknown_application_version_is_not_guessed(self):
        self.assertNotIn("app", sweep.env_diff(OLD, {**NEW, "app": None}))
        self.assertNotIn("app", sweep.env_diff({k: v for k, v in OLD.items() if k != "app"}, NEW))


class StateBase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        self.patches = [mock.patch.object(runstate, "STATE", root / "state"), mock.patch.object(sweep, "ROOT", root)]
        for p in self.patches:
            p.start()
        (root / "results").mkdir()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.dir.cleanup()
        progress.set_sink(None)

    def write_run(self, run_id, kind="sweep", env=OLD, **fields):
        runstate.new_run_dir(run_id)
        runstate.write_json(runstate.run_dir(run_id) / "plan.json", {"jobs": [], "env": env})
        runstate.write_json(runstate.status_path(run_id), {"run": run_id, "kind": kind, **fields})

    def status_json(self, run_id):
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["status", "--run", run_id, "--json"])
        return json.loads(out.getvalue())


class StatusTest(StateBase):
    def test_env_is_what_the_run_was_measured_with(self):
        self.write_run("r_env", state="running")
        self.assertEqual(self.status_json("r_env")["env"], OLD)

    def test_an_aborted_or_paused_run_gives_the_change(self):
        diff = sweep.env_diff(OLD, NEW)
        for state in ("aborted", "paused"):
            self.write_run(f"r_{state}", state=state, env_change=diff)
            self.assertEqual(self.status_json(f"r_{state}")["env_change"], diff)

    def test_null_in_every_other_state(self):
        diff = sweep.env_diff(OLD, NEW)
        for state in ("running", "stopped", "done"):
            self.write_run(f"r_{state}", state=state, env_change=diff)  # a stale value must not show
            self.assertIsNone(self.status_json(f"r_{state}")["env_change"])

    def test_old_plan_without_env_and_agent_run_have_null(self):
        runstate.new_run_dir("r_old")
        runstate.write_json(runstate.run_dir("r_old") / "plan.json", {"jobs": []})
        runstate.write_json(runstate.status_path("r_old"), {"run": "r_old", "kind": "sweep", "state": "done"})
        self.write_run("a_run", kind="agent", state="aborted", env_change={"x": 1})
        self.assertIsNone(self.status_json("r_old")["env"])
        self.assertIsNone(self.status_json("a_run")["env"])

    def test_sequence_takes_env_and_change_of_its_sweep(self):
        diff = sweep.env_diff(OLD, NEW)
        self.write_run("seq_1", kind="sequence", state="aborted", phase="sweep", sweep_run="sw_1")
        self.write_run("sw_1", state="aborted", env_change=diff)
        out = sweep.sequence_status("seq_1", False)
        self.assertEqual((out["env"], out["env_change"]), (OLD, diff))
        self.assertEqual((out["sequence"]["env"], out["sequence"]["env_change"]), (OLD, diff))


class RefusalTest(StateBase):
    def test_a_resume_over_a_changed_environment_is_refused_and_says_what_changed(self):
        runstate.new_run_dir("r_ref")
        runstate.write_json(runstate.run_dir("r_ref") / "plan.json", {"jobs": [], "env": OLD, "options": {}})
        with mock.patch.object(sweep, "environment", return_value=NEW), mock.patch.object(sweep.shutil, "which",
                                                                                         return_value="node"), \
                mock.patch.object(sweep, "log"), mock.patch.object(sweep.machine, "fingerprint", return_value={}):
            code = sweep.execute("r_ref")
        self.assertEqual(code, 3)
        doc = self.status_json("r_ref")
        self.assertEqual((doc["state"], doc["env_change"]), ("aborted", sweep.env_diff(OLD, NEW)))
        self.assertIn("runtime/driver changed", doc["reason"])

    def test_an_abort_for_another_reason_has_no_change(self):
        runstate.new_run_dir("r_other")
        runstate.write_json(runstate.run_dir("r_other") / "plan.json", {"jobs": [], "env": OLD, "options": {}})
        with mock.patch.object(sweep, "environment", return_value={**OLD, "loader": None}), \
                mock.patch.object(sweep.shutil, "which", return_value="node"), mock.patch.object(sweep, "log"):
            sweep.execute("r_other")  # no loader: the run aborts before the comparison
        self.assertIsNone(self.status_json("r_other")["env_change"])


class PauseTest(unittest.TestCase):
    def test_a_kept_pause_over_a_changed_environment_gives_the_change(self):
        r = object.__new__(sweep.Runner)
        r.release = lambda: None
        r.o, r.run_id, r.status, r.plan = {}, "x", mock.Mock(), {"env": OLD}
        calls = iter([{"cmd": "run", "ts": 1}] * 3)
        with mock.patch.object(sweep, "control", side_effect=lambda _id: next(calls, {"cmd": "stop", "ts": 9})), \
                mock.patch.object(sweep, "environment", return_value={k: v for k, v in NEW.items() if k != "app"}), \
                mock.patch.object(sweep, "app_version", return_value=NEW["app"]), \
                mock.patch.object(sweep, "send"), mock.patch.object(sweep, "log"), \
                mock.patch.object(sweep.time, "sleep"):
            self.assertEqual(r.wait_paused("busy", auto=True), "stop")
        changes = [c.kwargs["env_change"] for c in r.status.update.call_args_list if "env_change" in c.kwargs]
        self.assertIn(sweep.env_diff(OLD, NEW), changes)


if __name__ == "__main__":
    unittest.main()
