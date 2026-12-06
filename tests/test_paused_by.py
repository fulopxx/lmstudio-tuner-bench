"""Offline tests of the `paused_by` field of the status documents (IF-74): who paused a run (a request or the
machine), for a sweep and for a sequence in its sweep phase."""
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


class PausedByTest(unittest.TestCase):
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

    def write_run(self, run_id, kind="sweep", **fields):
        runstate.new_run_dir(run_id)
        runstate.write_json(runstate.run_dir(run_id) / "plan.json", {"jobs": []})
        runstate.write_json(runstate.status_path(run_id), {"run": run_id, "kind": kind, **fields})

    def status_json(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["status", *args, "--json"])
        return json.loads(out.getvalue())

    def test_a_paused_run_names_who_paused_it(self):
        for by in ("request", "machine"):
            self.write_run(f"r_{by}", state="paused", paused_by=by)
            self.assertEqual(self.status_json("--run", f"r_{by}")["paused_by"], by)

    def test_null_when_the_run_is_not_paused(self):
        # a stale value in the file must not show once the state is no longer paused
        self.write_run("r_run", state="running", paused_by="machine")
        self.write_run("r_none", state="done")
        self.assertIsNone(self.status_json("--run", "r_run")["paused_by"])
        self.assertIsNone(self.status_json("--run", "r_none")["paused_by"])

    def test_agent_run_is_never_paused_by_anyone(self):
        self.write_run("a_run", kind="agent", state="running")
        self.assertIsNone(self.status_json("--run", "a_run")["paused_by"])

    def test_sequence_in_its_sweep_phase_takes_the_value_of_its_sweep(self):
        self.write_run("seq_1", kind="sequence", state="paused", phase="sweep", sweep_run="sw_1")
        self.write_run("sw_1", state="paused", paused_by="machine")
        out = sweep.sequence_status("seq_1", False)
        self.assertEqual(out["paused_by"], "machine")
        self.assertEqual(out["sequence"]["paused_by"], "machine")

    def test_sequence_that_is_not_paused_has_null(self):
        self.write_run("seq_2", kind="sequence", state="running", phase="sweep", sweep_run="sw_2")
        self.write_run("sw_2", state="running", paused_by="request")
        out = sweep.sequence_status("seq_2", False)
        self.assertIsNone(out["paused_by"])
        self.assertIsNone(out["sequence"]["paused_by"])


class WaitPausedTest(unittest.TestCase):
    """The runner sets the field when it pauses: the machine case with auto=True, a request otherwise."""

    def runner(self):
        r = object.__new__(sweep.Runner)
        r.release = lambda: None
        r.o = {}
        r.run_id = "x"
        r.status = mock.Mock()
        return r

    def paused_by(self, auto):
        r = self.runner()
        with mock.patch.object(sweep, "control", return_value={"cmd": "stop"}), mock.patch.object(sweep, "log"):
            self.assertEqual(r.wait_paused("why", auto=auto), "stop")
        return r.status.update.call_args_list[0].kwargs

    def test_machine_not_ready_is_machine(self):
        self.assertEqual(self.paused_by(True)["paused_by"], "machine")

    def test_pause_request_is_request(self):
        self.assertEqual(self.paused_by(False)["paused_by"], "request")

    def test_pause_request_during_an_automatic_pause_turns_it_into_request(self):
        r = self.runner()
        calls = [{"cmd": "run", "ts": 1}, {"cmd": "pause", "ts": 2}, {"cmd": "stop", "ts": 3}]
        with mock.patch.object(sweep, "control", side_effect=calls), mock.patch.object(sweep, "log"),                 mock.patch.object(sweep.time, "sleep"):
            r.wait_paused("machine busy", auto=True)
        updates = [c.kwargs for c in r.status.update.call_args_list]
        self.assertEqual(updates[0]["paused_by"], "machine")
        self.assertEqual(updates[1]["paused_by"], "request")


if __name__ == "__main__":
    unittest.main()
