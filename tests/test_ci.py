"""The CI workflow and the skip rule of the harness tests (requirements CI-01 to CI-17)."""
import os
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness_skip  # noqa: E402
from bench.core import agent  # noqa: E402

WORKFLOW = ROOT / ".github" / "workflows" / "offline-tests.yml"


class HarnessSkipTest(unittest.TestCase):
    def decorated(self):
        class Probe(unittest.TestCase):
            def test_x(self):
                pass
        return harness_skip.needs_harness()(Probe)

    def test_skipped_without_harness_on_a_development_machine(self):
        with mock.patch.dict(os.environ, {harness_skip.REQUIRE_ENV: ""}), \
                mock.patch.object(agent, "harness_problem", return_value="no node"):
            self.assertTrue(getattr(self.decorated(), "__unittest_skip__", False))

    def test_never_skipped_when_required(self):  # CI-08
        with mock.patch.dict(os.environ, {harness_skip.REQUIRE_ENV: "1"}), \
                mock.patch.object(agent, "harness_problem", return_value="no node"):
            self.assertFalse(getattr(self.decorated(), "__unittest_skip__", False))


class WorkflowTest(unittest.TestCase):
    """Text checks of the workflow file; the standard library has no YAML reader."""

    @classmethod
    def setUpClass(cls):
        cls.text = WORKFLOW.read_text(encoding="utf-8")

    def test_triggers(self):  # CI-01, CI-02
        self.assertRegex(self.text, r"(?m)^on:\n  push:\n  pull_request:\n")

    def test_checks(self):  # CI-03 to CI-05, CI-11
        for cmd in ("python -m unittest discover -s tests", "npm test", "npm run typecheck", "npm ci --ignore-scripts"):
            self.assertIn(f"run: {cmd}", self.text)

    def test_web_checks(self):  # CI-15 to CI-17
        web = self.text[self.text.index("\n  web:\n"):]
        for cmd in ("python -m pip install --no-deps -r web/server/requirements.txt",
                    "python -m unittest discover -s web/tests -t .", "npm ci --ignore-scripts", "npm run typecheck",
                    "npm test"):
            self.assertIn(f"run: {cmd}", web)
        self.assertEqual(web.count("working-directory: web/frontend"), 6)

    def test_end_to_end_steps(self):  # CI-19
        web = self.text[self.text.index("\n  web:\n"):]
        steps = re.split(r"\n      - name: ", web)
        pinned = next(s for s in steps if "run: npm run e2e -- --project=chromium" in s)
        self.assertNotIn("continue-on-error", pinned)
        chrome = next(s for s in steps if "run: npx playwright test --project=chrome" in s)
        self.assertIn("continue-on-error: true", chrome)
        self.assertIn("run: npx playwright install --only-shell chromium", web)

    def test_hosted_windows_runner_with_fixed_image(self):  # CI-06, CI-10
        self.assertEqual(re.findall(r"runs-on: (\S+)", self.text), ["windows-2025", "windows-2025"])

    def test_versions_fixed(self):  # CI-10
        uses = re.findall(r"uses: (\S+)", self.text)
        self.assertTrue(uses)
        for u in uses:
            self.assertRegex(u, r"^[\w-]+/[\w-]+@[0-9a-f]{40}$")
        self.assertRegex(self.text, r'python-version: "\d+\.\d+\.\d+"')
        self.assertRegex(self.text, r'node-version: "\d+\.\d+\.\d+"')

    def test_harness_required(self):  # CI-08
        self.assertIn(f'{harness_skip.REQUIRE_ENV}: "1"', self.text)

    def test_read_only_token_and_no_secrets(self):  # CI-12
        self.assertRegex(self.text, r"(?m)^permissions:\n  contents: read\n")
        self.assertNotIn("secrets.", self.text)

    def test_time_limit(self):  # CI-13
        self.assertEqual(re.findall(r"timeout-minutes: (\d+)", self.text), ["20", "20"])


if __name__ == "__main__":
    unittest.main()
