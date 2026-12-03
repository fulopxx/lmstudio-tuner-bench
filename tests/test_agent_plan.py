"""Offline tests of the agent preview `bench agent run --dry-run` (IF-24 to IF-27)."""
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
from bench.core import agent, progress, runstate, sweep  # noqa: E402
from bench.core.smoke import StepError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
M1 = str(ROOT / "tasks" / "m1.json")


def options(*argv):
    return cli.agent_parser().parse_args(["run", *argv])


class Isolated(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.patches = [mock.patch.object(runstate, "STATE", Path(self.dir.name)),
                        mock.patch.object(agent, "harness_problem", return_value=None),
                        # IF-25: nothing may touch LM Studio, the GPU or the harness
                        mock.patch.object(sweep, "sdk_load", side_effect=AssertionError("model loaded")),
                        mock.patch.object(sweep, "model_catalog", side_effect=AssertionError("lms called")),
                        mock.patch.object(agent, "run_harness", side_effect=AssertionError("harness started")),
                        mock.patch.object(agent.subprocess, "Popen", side_effect=AssertionError("process started"))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.dir.cleanup()
        progress.set_sink(None)


class PlanTest(Isolated):
    def test_plan_has_every_value_of_if_26(self):
        a = options("--models", "qwen3-8b,qwen2.5-coder-7b-instruct", "--tasks", M1, "--only", "direct-lookup,chain-2",
                    "--repeats", "3", "--context", "4096", "--dry-run")
        data, digest = agent.load_tasks(M1)
        plan = agent.plan_tasks(a)
        self.assertEqual(plan["tasks_hash"], digest)
        self.assertEqual(plan["tasks_file"], M1)
        self.assertEqual(sorted(plan["tasks"]), ["chain-2", "direct-lookup"])
        self.assertEqual((plan["repeats"], plan["context"]), (3, 4096))
        self.assertEqual((plan["attempts_per_model"], plan["attempts_total"]), (6, 12))
        self.assertEqual([m["model"] for m in plan["models"]], ["qwen3-8b", "qwen2.5-coder-7b-instruct"])
        tasks = [t for t in data["tasks"] if t["id"] in ("direct-lookup", "chain-2")]
        for m in plan["models"]:
            self.assertEqual(m["sampling"], agent.sampling_for(m["model"]))
            self.assertEqual(m["time_limit_s"], agent.run_timeout(a, data, tasks))

    def test_plan_equals_what_the_run_would_resolve(self):
        a = options("--model", "qwen3-8b", "--tasks", M1, "--repeats", "2", "--run-timeout", "777",
                    "--temperature", "0.3")
        r = agent.resolve(a)
        plan = agent.plan_tasks(a)
        self.assertEqual(plan["tasks"], [t["id"] for t in r["tasks"]])
        self.assertEqual([m["model"] for m in plan["models"]], r["models"])
        self.assertEqual(plan["models"][0]["time_limit_s"], 777)
        self.assertEqual(plan["models"][0]["sampling"]["temperature"], 0.3)

    def test_scripted_plan(self):
        plan = agent.plan_tasks(options("--scripted", str(ROOT / "tests" / "agent_scripted.json"), "--repeats", "1"))
        self.assertTrue(plan["scripted"])
        self.assertIsNone(plan["context"])
        self.assertEqual([m["model"] for m in plan["models"]], ["scripted"])

    def test_where_selects_from_the_registry(self):
        with mock.patch.object(agent.registry, "select_fresh", return_value=["a", "b"]) as select:
            plan = agent.plan_tasks(options("--where", "tool_use", "--tasks", M1))
        select.assert_called_once_with("tool_use", None)
        self.assertEqual([m["model"] for m in plan["models"]], ["a", "b"])

    def test_dry_run_creates_no_run_and_takes_no_lock(self):  # IF-25
        before = sorted(ROOT.joinpath("results").glob("agent_*.jsonl")) if ROOT.joinpath("results").is_dir() else []
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["agent", "run", "--model", "qwen3-8b", "--tasks", M1, "--dry-run"])
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("dry run, nothing started", out.getvalue())
        self.assertEqual(list(Path(self.dir.name).iterdir()), [])  # no run folder, no lock
        after = sorted(ROOT.joinpath("results").glob("agent_*.jsonl")) if ROOT.joinpath("results").is_dir() else []
        self.assertEqual(before, after)

    def test_json(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["agent", "run", "--json", "--model", "qwen3-8b", "--tasks", M1, "--dry-run"])
        doc = json.loads(out.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(doc["schema_version"], 1)
        self.assertTrue(doc["dry_run"])
        self.assertEqual(doc["models"][0]["model"], "qwen3-8b")


class SameErrorsTest(Isolated):
    """IF-27: the preview refuses what the run refuses, with the same message."""

    def both(self, *argv):
        messages = []
        for fn in (agent.plan_tasks, agent.run_tasks):
            with mock.patch.object(runstate, "acquire", side_effect=AssertionError("lock taken")):
                with self.assertRaises(StepError) as e:
                    fn(options(*argv))
            messages.append(str(e.exception))
        self.assertEqual(messages[0], messages[1])
        return messages[0]

    def test_no_model(self):
        self.assertIn("--model, --models or --where is required", self.both("--tasks", M1))

    def test_unknown_task_id(self):
        self.assertIn("no task matches --only nope", self.both("--model", "x", "--tasks", M1, "--only", "nope"))

    def test_harness_problem(self):
        with mock.patch.object(agent, "harness_problem", return_value="Node.js was not found"):
            self.assertIn("Node.js was not found", self.both("--model", "x", "--tasks", M1))

    def test_broken_task_file(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text(json.dumps({"schema_version": 1, "tasks": []}), encoding="utf-8")
            self.assertIn("schema_version must be", self.both("--model", "x", "--tasks", str(bad)))

    def test_cli_exit_code_and_json_error(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["agent", "run", "--json", "--tasks", M1, "--dry-run"])
        self.assertEqual(code, 3)
        self.assertIn("--model, --models or --where", json.loads(out.getvalue())["error"]["message"])


if __name__ == "__main__":
    unittest.main()
