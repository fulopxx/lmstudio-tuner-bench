"""Offline tests of the task set listing `bench agent tasks [<name>]` (IF-32, IF-33)."""
import hashlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.cli import main as cli  # noqa: E402
from bench.core import agent, progress  # noqa: E402
from bench.core.smoke import StepError  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def run_cli(argv):
    out = io.StringIO()
    with redirect_stdout(out):
        code = cli.main(argv)
    progress.set_sink(None)
    return code, out.getvalue()


class TaskSetsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.folder = Path(self.dir.name)
        shutil.copyfile(ROOT / "tasks" / "m1.json", self.folder / "m1.json")
        (self.folder / "broken.json").write_text("{not json", encoding="utf-8")
        (self.folder / "old.json").write_text(json.dumps({"schema_version": 1, "comment": "old", "tasks": [{"id": "a"}]}),
                                              encoding="utf-8")
        (self.folder / "notes.txt").write_text("not a task file", encoding="utf-8")
        self.patch = mock.patch.object(agent, "TASKS_DIR", self.folder)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.dir.cleanup()

    def test_every_task_file_is_listed_with_its_values(self):  # IF-32
        sets = {s["name"]: s for s in agent.list_task_sets()["task_sets"]}
        self.assertEqual(sorted(sets), ["broken", "m1", "old"])
        m1 = sets["m1"]
        data, digest = agent.load_tasks(self.folder / "m1.json")
        self.assertEqual((m1["tasks"], m1["tasks_schema_version"], m1["comment"], m1["hash"]),
                         (20, 2, data["comment"], digest))
        self.assertEqual(m1["hash"], hashlib.sha256((self.folder / "m1.json").read_bytes()).hexdigest()[:16])
        self.assertIsNone(m1["problem"])
        self.assertIn("schema_version must be 2", sets["old"]["problem"])
        self.assertEqual((sets["old"]["tasks"], sets["old"]["tasks_schema_version"]), (1, 1))
        self.assertTrue(sets["broken"]["problem"])
        self.assertIsNone(sets["broken"]["tasks"])

    def test_tasks_of_one_set(self):  # IF-33
        result = agent.task_set("m1")
        data, digest = agent.load_tasks(self.folder / "m1.json")
        self.assertEqual(result["hash"], digest)
        self.assertEqual([t["id"] for t in result["tasks"]], [t["id"] for t in data["tasks"]])
        first = data["tasks"][0]
        self.assertEqual(result["tasks"][0], {"id": first["id"], "chain_length": first.get("chain_length"),
                                              "tools": first["tools"]})

    def test_a_path_also_works_and_unknown_names_are_refused(self):
        self.assertEqual(agent.task_set(str(ROOT / "tasks" / "examples.json"))["name"], "examples")
        with self.assertRaises(StepError) as e:
            agent.task_set("nope")
        self.assertIn("broken, m1, old", str(e.exception))
        with self.assertRaises(StepError):
            agent.task_set("old")  # a set the run would refuse cannot be listed either

    def test_cli(self):
        code, text = run_cli(["agent", "tasks"])
        self.assertEqual(code, 0)
        self.assertIn("UNUSABLE", text)
        self.assertIn("3 task set(s)", text)
        code, text = run_cli(["agent", "tasks", "m1"])
        self.assertEqual(code, 0)
        self.assertIn("20 task(s)", text)
        code, text = run_cli(["agent", "tasks", "--json", "m1"])
        doc = json.loads(text)
        self.assertEqual((code, doc["schema_version"], doc["tasks_schema_version"], doc["name"]), (0, 1, 2, "m1"))
        code, text = run_cli(["agent", "tasks", "--json"])
        self.assertEqual(len(json.loads(text)["task_sets"]), 3)
        code, text = run_cli(["agent", "tasks", "--json", "nope"])
        self.assertEqual(code, 3)
        self.assertIn("no task set", json.loads(text)["error"]["message"])

    def test_the_real_task_folder(self):
        self.patch.stop()
        try:
            sets = agent.list_task_sets()["task_sets"]
        finally:
            self.patch.start()
        self.assertIn("examples", [s["name"] for s in sets])
        self.assertTrue(all(s["problem"] is None for s in sets))


if __name__ == "__main__":
    unittest.main()
