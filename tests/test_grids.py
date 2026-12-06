"""Offline tests of `bench grids` (WEB-32): every grid file of configs/ with its number of jobs, or the problem a run
would refuse it for."""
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
from bench.core import models, progress, sweep  # noqa: E402

GRID = {"defaults": {"context_length": 4096}, "models": ["small", "big"],
        "configs": [{"id": "a"}, {"id": "b", "context_length": 8192}, {"id": "only-12b", "only_params": ["12B"]}]}
REGISTRY = {"schema_version": 2, "taken": "2026-01-01T00:00:00", "gone": {},
            "models": {"small": {"params": "4B"}, "big": {"params": "12B"}}}


class GridsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        (self.root / "configs").mkdir()
        snapshot = self.root / "state" / "models.json"
        snapshot.parent.mkdir()
        snapshot.write_text(json.dumps(REGISTRY), encoding="utf-8")
        self.patches = [mock.patch.object(sweep, "ROOT", self.root), mock.patch.object(models, "SNAPSHOT", snapshot)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.dir.cleanup()
        progress.set_sink(None)

    def write(self, name, content):
        text = content if isinstance(content, str) else json.dumps(content)
        (self.root / "configs" / name).write_text(text, encoding="utf-8")

    def grids(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main(["grids", "--json"])
        self.assertEqual(code, 0)
        return {g["name"]: g for g in json.loads(out.getvalue())["grids"]}

    def test_jobs_counted_with_only_params(self):
        self.write("quick.json", GRID)
        g = self.grids()["quick"]
        # small: a, b; big: a, b, only-12b
        self.assertEqual((g["jobs"], g["models"], g["configs"], g["problem"], g["default"]), (5, 2, 3, None, True))
        self.assertEqual(g["file"], "configs/quick.json")

    def test_same_jobs_as_a_dry_run(self):
        self.write("quick.json", GRID)
        catalog = {"small": {"paramsString": "4B"}, "big": {"paramsString": "12B"}}
        with mock.patch.object(sweep, "model_catalog", return_value=catalog), \
                mock.patch.object(sweep, "environment", return_value={"runtime": "llama.cpp-win-x86_64-nvidia-cuda13-avx2@2.83.0"}):
            planned = sweep.plan_run(str(self.root / "configs" / "quick.json"))
        self.assertEqual(self.grids()["quick"]["jobs"], len(planned["jobs"]))

    def test_other_config_files_are_not_grids(self):
        for name in ("machine.example.json", "models.local.json", "sampling.json", "spec-probe.local.json"):
            self.write(name, {"comment": "x"})
        self.write("quick.json", GRID)
        self.assertEqual(list(self.grids()), ["quick"])

    def test_refused_files_with_their_problem(self):
        bad = {
            "broken": "{not json",
            "list": [1, 2],
            "no-defaults": {"configs": [{"id": "a"}]},
            "no-configs": {"defaults": {}, "configs": []},
            "no-id": {"defaults": {}, "configs": [{"context_length": 1}]},
            "twice": {"defaults": {}, "configs": [{"id": "a"}, {"id": "a"}]},
            "bad-models": {"defaults": {}, "configs": [{"id": "a"}], "models": "small"},
        }
        for name, content in bad.items():
            self.write(f"{name}.json", content)
        grids = self.grids()
        self.assertEqual(sorted(grids), sorted(bad))
        for name in bad:
            with self.subTest(name=name):
                self.assertTrue(grids[name]["problem"])
                self.assertIsNone(grids[name]["jobs"])
        self.assertIn("JSON", grids["broken"]["problem"])
        self.assertIn("unique", grids["twice"]["problem"])

    def test_no_job_count_without_model_list_or_registry_entry(self):
        self.write("validate.json", {"defaults": {}, "configs": [{"id": "a"}]})
        self.write("unknown.json", {**GRID, "models": ["small", "missing"]})
        grids = self.grids()
        self.assertEqual((grids["validate"]["jobs"], grids["validate"]["problem"]), (None, None))
        self.assertIn("--models", grids["validate"]["note"])
        self.assertEqual(grids["unknown"]["jobs"], None)
        self.assertIn("missing", grids["unknown"]["note"])

    def test_text_output(self):
        self.write("quick.json", GRID)
        self.write("broken.json", "{")
        out = io.StringIO()
        with redirect_stdout(out):
            cli.main(["grids"])
        text = out.getvalue()
        self.assertIn("* quick", text)
        self.assertIn("5 jobs", text)
        self.assertIn("broken", text)
        self.assertIn("refused", text)


if __name__ == "__main__":
    unittest.main()


class BeginnerGridTest(unittest.TestCase):
    """WEB-34: the beginner grid of the repository (configs/beginner.json), read from the real file."""

    def setUp(self):
        self.grid = json.loads((Path(__file__).resolve().parent.parent / "configs" / "beginner.json")
                               .read_text(encoding="utf-8"))

    def test_valid_grid_with_three_context_lengths(self):
        self.assertIsNone(sweep.grid_problem(self.grid))
        jobs = sweep.build_jobs(self.grid, ["m"], {"m": {"paramsString": "8B"}})
        self.assertEqual([j["settings"]["context_length"] for j in jobs], [4096, 8192, 16384])

    def test_only_the_context_length_differs(self):
        jobs = sweep.build_jobs(self.grid, ["m"], {"m": {"paramsString": "8B"}})
        rest = [{k: v for k, v in j["settings"].items() if k != "context_length"} for j in jobs]
        self.assertEqual(rest[0], rest[1])
        self.assertEqual(rest[0], rest[2])

    def test_no_model_list(self):
        self.assertNotIn("models", self.grid)
