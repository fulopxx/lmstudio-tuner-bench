"""Offline tests of `bench status --run <id>` (WEB-31): the state of a given run, active or not, with the same fields
as `bench status`."""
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
from bench.core import progress, results, runstate, sweep  # noqa: E402
from bench.core.progress import CoreError  # noqa: E402


class StatusRunTest(unittest.TestCase):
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

    def sweep_run(self, run_id, done, total, state="done", **fields):
        runstate.new_run_dir(run_id)
        jobs = [{"n": i, "id": f"m|c{i}", "model": "m", "config": f"c{i}"} for i in range(1, total + 1)]
        runstate.write_json(runstate.run_dir(run_id) / "plan.json", {"jobs": jobs})
        for j in jobs[:done]:
            sweep.append_row(sweep.ROOT / "results" / f"sweep_{run_id}.jsonl",
                             results.envelope("sweep", run_id, {"job_id": j["id"], "model": "m", "config": j["config"], "status": "ok", "job_s": 10}, {}))
        runstate.write_json(runstate.status_path(run_id), {"run": run_id, "kind": "sweep", "state": state, **fields})

    def cli_json(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["status", *args, "--json"])
        return code, json.loads(out.getvalue())

    def test_a_given_sweep_instead_of_the_latest(self):
        self.sweep_run("20260101_000001", 2, 3, state="stopped")
        self.sweep_run("20260101_000002", 3, 3)
        sweep.latest_path().write_text("20260101_000002")
        code, doc = self.cli_json("--run", "20260101_000001")
        self.assertEqual(code, 0)
        self.assertEqual((doc["run"], doc["kind"], doc["state"], doc["total"], doc["finished_jobs"], doc["finished"]),
                         ("20260101_000001", "sweep", "stopped", 3, 2, True))

    def test_same_fields_as_without_run(self):
        self.sweep_run("20260101_000001", 2, 3)
        sweep.latest_path().write_text("20260101_000001")
        for jobs in (False, True):
            with self.subTest(jobs=jobs):
                self.assertEqual(sweep.run_status(jobs, "20260101_000001"), sweep.run_status(jobs))

    def test_jobs(self):
        self.sweep_run("20260101_000001", 1, 2)
        code, doc = self.cli_json("--run", "20260101_000001", "--jobs")
        self.assertEqual([j["status"] for j in doc["jobs"]], ["ok", None])

    def test_unknown_run_is_refused(self):
        code, doc = self.cli_json("--run", "20991231_000000")
        self.assertEqual(code, 2)
        self.assertIn("no run 20991231_000000", doc["error"]["message"])
        for bad in ("nonsense", "20260101_000001" + chr(13), "../state", "a/b", ""):
            with self.subTest(run=bad), self.assertRaises(CoreError):
                sweep.run_status(False, bad)

    def test_agent_run_without_status_file(self):  # written before per-run state: kind and state as in `bench runs`
        sweep.append_row(sweep.ROOT / "results" / "agent_20260101_000003.jsonl",
                         results.envelope("agent", "20260101_000003", {"task": "t", "attempt": 1, "status": "done"}, {}))
        code, doc = self.cli_json("--run", "20260101_000003")
        self.assertEqual((code, doc["kind"], doc["state"]), (0, "agent", "done"))

    def test_earliest_sweep_without_job_ids_and_plan(self):  # written before job ids (20261126_011344)
        sweep.append_row(sweep.ROOT / "results" / "sweep_20260101_000004.jsonl",
                         results.envelope("sweep", "20260101_000004", {"model": "m", "config": "c", "status": "ok"}, {}))
        code, doc = self.cli_json("--run", "20260101_000004")
        self.assertEqual((code, doc["kind"], doc["state"], doc["total"]), (0, "sweep", "unknown", 0))

    def test_sequence_and_its_runs(self):
        seq, child = "20260101_000010", "20260101_000011"
        self.sweep_run(child, 1, 1, parent=seq)
        runstate.new_run_dir(seq)
        runstate.write_json(runstate.status_path(seq), {"run": seq, "kind": "sequence", "state": "stopped",
                                                        "phase": "sweep", "sweep_run": child, "agent_run": None})
        _, doc = self.cli_json("--run", seq)
        self.assertEqual((doc["run"], doc["sequence"]["run"], doc["sequence"]["phase"]), (child, seq, "sweep"))
        _, doc = self.cli_json("--run", child)
        self.assertEqual((doc["run"], doc["sequence"]["run"]), (child, seq))

    def test_text_output(self):
        self.sweep_run("20260101_000001", 2, 3, state="stopped")
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["status", "--run", "20260101_000001"])
        self.assertEqual(code, 0)
        self.assertIn("20260101_000001", out.getvalue())


if __name__ == "__main__":
    unittest.main()
