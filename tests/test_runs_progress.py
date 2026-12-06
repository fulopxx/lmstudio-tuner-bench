"""Offline tests of the progress of an agent run in `bench runs` (IF-75): `done` counts judged attempts only (the
same number as attempts_done of `bench status`), `total` is the size of the plan (attempts_total)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.core import results, runs, runstate, sweep  # noqa: E402
from tests.test_runs_check import StateDirTest  # noqa: E402


class AgentProgressTest(StateDirTest):
    def rows(self, run_id, statuses):
        for i, status in enumerate(statuses):
            sweep.append_row(sweep.ROOT / "results" / f"agent_{run_id}.jsonl",
                             results.envelope("agent", run_id, {"task": "t", "attempt": i + 1, "status": status}, {}))

    def listed(self, run_id):
        return next(r for r in runs.list_runs()["runs"] if r["run"] == run_id)

    def test_a_stopped_run_does_not_count_its_skipped_attempts(self):
        run_id = "20261206_190210"
        runstate.new_run_dir(run_id)
        runstate.write_json(runstate.status_path(run_id), {"run": run_id, "kind": "agent", "state": "stopped",
                                                           "attempts_done": 10, "attempts_total": 20})
        self.rows(run_id, ["done"] * 9 + ["aborted"] + ["skipped"] * 10)
        item = self.listed(run_id)
        self.assertEqual((item["done"], item["total"]), (10, 20))

    def test_a_finished_run_is_complete(self):
        run_id = "20261206_190211"
        runstate.new_run_dir(run_id)
        runstate.write_json(runstate.status_path(run_id), {"run": run_id, "kind": "agent", "state": "done",
                                                           "attempts_done": 3, "attempts_total": 3})
        self.rows(run_id, ["done"] * 3)
        item = self.listed(run_id)
        self.assertEqual((item["done"], item["total"]), (3, 3))

    def test_a_run_without_status_has_no_total(self):
        self.rows("20261206_190212", ["done"] * 2)
        item = self.listed("20261206_190212")
        self.assertEqual((item["done"], item["total"]), (2, None))


if __name__ == "__main__":
    unittest.main()
