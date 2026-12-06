"""Offline tests of the errors a command reports as a document instead of a traceback (IF-72, IF-73): a grid file that
cannot be read, and a step outside the program (`lms` not found) that fails."""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.cli import main as cli  # noqa: E402
from bench.core import progress, sweep  # noqa: E402

NO_LMS = str(Path(tempfile.gettempdir()) / "no-such-dir" / "lms-does-not-exist.exe")


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = cli.main(argv)
    progress.set_sink(None)
    return code, out.getvalue(), err.getvalue()


class GridErrorTest(unittest.TestCase):
    def test_missing_grid_is_an_error_document(self):  # IF-72
        code, out, err = run_cli(["run", "--dry-run", "--grid", "configs/no-such-grid.json", "--json"])
        self.assertEqual(code, 2)
        error = json.loads(out)["error"]
        self.assertEqual(error["code"], 2)
        self.assertIn("cannot read the grid", error["message"])
        self.assertNotIn("Traceback", err)

    def test_grid_that_is_not_json_is_an_error_document(self):  # IF-72
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "broken.json"
            path.write_text("{not json", encoding="utf-8")
            code, out, _ = run_cli(["run", "--dry-run", "--grid", str(path), "--json"])
        self.assertEqual(code, 2)
        self.assertIn("cannot read the grid", json.loads(out)["error"]["message"])

    def test_text_mode_names_the_problem(self):  # IF-72
        code, out, err = run_cli(["run", "--dry-run", "--grid", "configs/no-such-grid.json"])
        self.assertEqual(code, 2)
        self.assertIn("cannot read the grid", out + err)


class StepErrorTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(sweep, "LMS", NO_LMS)
        patcher.start()
        self.addCleanup(patcher.stop)

    def check(self, argv):
        code, out, err = run_cli(argv)
        self.assertEqual(code, 3, (out, err))
        error = json.loads(out)["error"]
        self.assertEqual(error["code"], 3)
        self.assertIn("executable not found", error["message"])
        self.assertNotIn("Traceback", err)

    def test_dry_run_without_lms(self):  # IF-73
        self.check(["run", "--dry-run", "--grid", "configs/quick.json", "--models", "qwen3-1.7b", "--json"])

    def test_models_refresh_without_lms(self):  # IF-73
        self.check(["models", "refresh", "--json"])

    def test_text_mode_exit_code(self):  # IF-73
        code, out, err = run_cli(["run", "--dry-run", "--grid", "configs/quick.json", "--models", "qwen3-1.7b"])
        self.assertEqual(code, 3)
        self.assertIn("failed", out + err)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
