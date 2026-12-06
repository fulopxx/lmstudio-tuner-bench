"""WEB-53: the documents of the fake command line come from the real one. Every fixture is either recorded by
record_fixtures.py from the prepared state or listed there as hand-written with its reason; the recorded ones must
equal what the real command line answers now, so a change of a `--json` output is seen in the web tests."""
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from web.tests import record_fixtures as rec


class FixtureTest(unittest.TestCase):
    def test_web_53_every_fixture_is_recorded_or_hand_written(self):
        files = {p.name for p in rec.FIXTURES.glob("*.json")}
        recorded, hand = set(rec.RECORDED), set(rec.HAND_WRITTEN)
        self.assertEqual(recorded & hand, set(), "a fixture is both recorded and hand-written")
        self.assertEqual(files - recorded - hand, set(), "classify the new fixture in record_fixtures.py")
        self.assertEqual((recorded | hand) - files, set(), "a classified fixture does not exist")
        for name, reason in rec.HAND_WRITTEN.items():
            with self.subTest(fixture=name):
                self.assertTrue(reason.strip())

    def test_web_53_recorded_fixtures_equal_the_real_command_line(self):
        self.assertEqual(rec.differences(), [], "run python -m web.tests.record_fixtures and review the change")

    def test_web_53_check_finds_a_changed_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "fixtures"
            shutil.copytree(rec.FIXTURES, copy, ignore=shutil.ignore_patterns("prepared"))
            doc = json.loads((copy / "runs.json").read_text(encoding="utf-8"))
            doc["stdout"]["runs"][0]["state"] = "running"
            (copy / "runs.json").write_text(json.dumps(doc), encoding="utf-8")
            with mock.patch.object(rec, "FIXTURES", copy):
                self.assertEqual(rec.differences(), ["runs.json"])

    def test_web_53_prepared_state_holds_no_machine_path(self):
        # the prepared state is committed: no drive letter, user folder or absolute path of the machine it came from
        # a drive letter not part of a word (so "https://" does not count), a user folder of Windows or Linux
        pattern = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/](?![\\/])|[\\/]Users[\\/]|[\\/]home[\\/]", re.IGNORECASE)
        for path in rec.PREPARED.rglob("*"):
            if path.is_file():
                with self.subTest(file=str(path.relative_to(rec.PREPARED))):
                    self.assertIsNone(pattern.search(path.read_text(encoding="utf-8", errors="replace")))

    def test_relative_paths_of_the_temporary_folder(self):
        root = Path(tempfile.gettempdir()) / "bench-fixtures-x"
        doc = {"folder": str(root / "tasks"), "list": [str(root / "tasks" / "m1.json"), "tasks/m1.json"], "n": 1}
        self.assertEqual(rec.relative(doc, root), {"folder": "tasks", "list": ["tasks/m1.json", "tasks/m1.json"], "n": 1})


if __name__ == "__main__":
    unittest.main()
