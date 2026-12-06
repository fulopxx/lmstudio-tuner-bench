"""Offline tests of `bench export` (EX-01 to EX-21) on synthetic runs in a temporary folder."""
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
from bench.core import agent_report, export, results, runstate, sweep  # noqa: E402
from bench.core.progress import CoreError  # noqa: E402

SWEEP, AGENT = "20260101_000001", "20260101_000002"
SETTINGS = {"context_length": 8192, "offload_ratio": 1, "new_setting": 3}


def sweep_row(job, ctx, decode, status="ok"):
    return {"job_id": f"m|{job}", "model": "m", "config": job, "settings": {**SETTINGS, "context_length": ctx},
            "runtime": "rt", "driver": "d", "app_version": "1", "load_s": 2.5, "status": status, "ttft_s": 0.4,
            "decode_tok_s": decode, "prompt_tok_s": 4000.0, "vram_peak_mib": 5000.0, "vram_delta_mib": 3000,
            "vram_before_mib": 1000, "near_vram_limit": False, "runs": [{}, {}], "job_s": 10.0,
            "finished": "2026-01-01T00:00:10"}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "results").mkdir()
        self.root = root
        for p in (mock.patch.object(runstate, "STATE", root / "state"), mock.patch.object(sweep, "ROOT", root),
                  mock.patch.object(export, "ROOT", root), mock.patch.object(agent_report, "RESULTS", root / "results"),
                  mock.patch.object(export, "REPORT_DIR", root / "report")):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)
        env = {"gpu": "G"}
        for row in (sweep_row("a", 8192, 100.0), sweep_row("b", 16384, 50.0)):
            sweep.append_row(root / "results" / f"sweep_{SWEEP}.jsonl", results.envelope("sweep", SWEEP, row, env))
        runstate.write_json(runstate.status_path(SWEEP), {"run": SWEEP, "kind": "sweep", "state": "done"})
        long_answer = "x" * 1500
        for i, (passed, answer) in enumerate([(True, "ok"), (False, long_answer)], 1):
            row = {"model": "m", "tasks_hash": "h", "context": 8192, "task": "t", "attempt": i, "status": "done",
                   "passed": passed, "primary": None if passed else "wrong_result", "subcode": None, "silent": False,
                   "sampling": {"temperature": 0.6, "topP": 0.95, "source": "profile: url"}, "answer": answer,
                   "rounds": 2, "tool_calls": 1, "seconds": 1.5, "trace": None}
            sweep.append_row(root / "results" / f"agent_{AGENT}.jsonl", results.envelope("agent", AGENT, row, env))
        runstate.write_json(runstate.status_path(AGENT), {"run": AGENT, "kind": "agent", "state": "done"})

    def set_state(self, run, kind, state):
        runstate.write_json(runstate.status_path(run), {"run": run, "kind": kind, "state": state})


class ExportTest(Fixture):
    def test_model_has_run_kind_model_columns_and_setting_columns(self):  # EX-02, EX-03
        model = export.build([SWEEP, AGENT])
        for name in ("sweep_jobs", "agent_attempts"):
            cols = [c["id"] for c in model["tables"][name]["columns"]]
            self.assertEqual(cols[:3], ["run", "kind", "model"])
        cols = [c["id"] for c in model["tables"]["sweep_jobs"]["columns"]]
        self.assertTrue({"context_length", "offload_ratio", "new_setting"} <= set(cols))  # taken from the rows
        self.assertEqual(model["tables"]["sweep_jobs"]["rows"][0]["new_setting"], 3)

    def test_every_column_has_a_description_in_both_languages(self):  # EX-05
        model = export.build([SWEEP, AGENT], with_events=True)
        for name, table in model["tables"].items():
            for c in table["columns"]:
                self.assertTrue(c["description"] and c["description_hu"], f"{name}.{c['id']}")

    def test_schema_version_and_estimates(self):  # EX-04
        model = export.build([SWEEP])
        self.assertEqual(model["export_schema_version"], export.EXPORT_SCHEMA_VERSION)
        est = {r["config"]: r["est_s"] for r in model["tables"]["sweep_jobs"]["rows"]}
        self.assertLess(est["a"], est["b"])
        self.assertEqual(model["tables"]["summary"]["rows"][0]["recommended_config"], "a")

    def test_long_texts_are_shortened_and_events_need_the_option(self):  # EX-10
        model = export.build([AGENT])
        answers = [r["answer"] for r in model["tables"]["agent_attempts"]["rows"]]
        self.assertIn("[shortened from 1500 characters]", answers[1])
        self.assertLess(len(answers[1]), 1100)
        self.assertNotIn("events", model["tables"])
        self.assertIn("events", export.build([AGENT], with_events=True)["tables"])

    def test_csv_has_bom_decimal_point_and_a_manifest(self):  # EX-12, EX-16, EX-17
        out = self.root / "out"
        manifest = export.export([SWEEP], "csv", out=str(out))
        self.assertEqual(manifest["format"], "csv")
        self.assertEqual({f["table"] for f in manifest["files"]} >= {"sweep_jobs", "runs", "rules"}, True)
        data = (out / "sweep_jobs.csv").read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))
        text = data.decode("utf-8-sig")
        self.assertIn("5000.0", text)
        self.assertTrue(all(f["bytes"] == Path(f["path"]).stat().st_size for f in manifest["files"]))

    def test_default_folder_is_under_report(self):  # EX-17
        manifest = export.export([SWEEP], "json")
        self.assertTrue(Path(manifest["files"][0]["path"]).is_relative_to(self.root / "report"))

    def test_json_is_language_neutral_and_md_follows_the_language(self):  # EX-11, EX-13
        manifest = export.export([SWEEP], "json", out=str(self.root / "j"))
        doc = json.loads(Path(manifest["files"][0]["path"]).read_text(encoding="utf-8"))
        self.assertEqual(doc["export_schema_version"], 1)
        self.assertNotIn("description_hu", doc["tables"]["runs"]["columns"][0])
        en = export.export([SWEEP], "md", out=str(self.root / "en"))
        hu = export.export([SWEEP], "md", lang="hu", out=str(self.root / "hu"))
        self.assertIn("## Conclusions", Path(en["files"][0]["path"]).read_text(encoding="utf-8"))
        self.assertIn("## Következtetések", Path(hu["files"][0]["path"]).read_text(encoding="utf-8"))
        self.assertIsNone(manifest["language"])

    def test_language_only_for_xlsx_and_md(self):  # EX-21
        for fmt in ("csv", "json"):
            with self.assertRaises(CoreError) as e:
                export.export([SWEEP], fmt, lang="hu")
            self.assertEqual(e.exception.code, 2)

    def test_a_running_run_is_refused_and_a_stopped_one_is_partial(self):  # EX-19, EX-20
        self.set_state(SWEEP, "sweep", "running")
        with mock.patch.object(runstate, "runner_alive", return_value=True):
            with self.assertRaises(CoreError) as e:
                export.export([SWEEP], "md", out=str(self.root / "r"))
        self.assertEqual(e.exception.code, 2)
        self.assertEqual(str(e.exception), f"run {SWEEP} is running; export it when it has finished or after pausing it")
        self.set_state(SWEEP, "sweep", "stopped")
        manifest = export.export([SWEEP], "md", out=str(self.root / "p"))
        self.assertTrue(manifest["partial"])
        self.assertIn("PARTIAL RESULTS", Path(manifest["files"][0]["path"]).read_text(encoding="utf-8"))
        self.assertFalse(export.export([AGENT], "md", out=str(self.root / "f"))["partial"])

    def test_unknown_run_is_refused(self):
        with self.assertRaises(CoreError):
            export.build(["nosuch"])

    def test_formats_and_the_missing_dependency(self):  # EX-14, EX-18
        with mock.patch.object(export.importlib.util, "find_spec", return_value=None):
            by = {f["format"]: f for f in export.formats()["formats"]}
            self.assertFalse(by["xlsx"]["available"])
            self.assertIn("pip install", by["xlsx"]["install"])
            self.assertTrue(by["csv"]["available"] and by["md"]["available"] and by["json"]["available"])
            with self.assertRaises(CoreError) as e:
                export.export([SWEEP], "xlsx")
        self.assertIn("pip install", str(e.exception))

    def test_command_line(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(["export", SWEEP, "--format", "csv", "--out", str(self.root / "c"), "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(buf.getvalue())["format"], "csv")
        buf = io.StringIO()
        with redirect_stdout(buf):
            self.assertEqual(cli.main(["export", "--list-formats", "--json"]), 0)
        self.assertEqual(len(json.loads(buf.getvalue())["formats"]), 4)


if __name__ == "__main__":
    unittest.main()

@unittest.skipUnless(export.importlib.util.find_spec("xlsxwriter"), "XlsxWriter is not installed "
                     "(python -m pip install -r requirements.txt)")
class XlsxTest(Fixture):
    """EX-06 to EX-09 on the workbook, read back from its zip structure."""

    def book(self, runs=(SWEEP, AGENT), **kw):
        import re
        import zipfile
        manifest = export.export(list(runs), "xlsx", out=str(self.root / "x"), **kw)
        z = zipfile.ZipFile(manifest["files"][0]["path"])
        names = re.findall(r'<sheet name="([^"]+)"', z.read("xl/workbook.xml").decode())
        strings = re.findall(r"<t[^>]*>([^<]*)</t>", z.read("xl/sharedStrings.xml").decode())
        return z, names, strings, manifest

    def test_sheets_tables_and_charts(self):  # EX-06, EX-08, EX-09
        z, names, strings, _ = self.book()
        self.assertEqual(names[:3], ["About", "Summary", "Charts"])
        self.assertTrue({"sweep_jobs", "agent_attempts", "failure_categories", "rules"} <= set(names))
        files = z.namelist()
        self.assertGreaterEqual(len([f for f in files if f.startswith("xl/tables/table") and f.endswith(".xml")]), 5)
        self.assertGreaterEqual(len([f for f in files if f.startswith("xl/charts/chart") and f.endswith(".xml")]), 2)
        for needed in ("run", "wrong_result", SWEEP, "Column glossary", "The harness skipped the attempt."):
            self.assertIn(needed, strings)

    def test_numbers_are_numeric_cells(self):  # EX-08
        z, names, _, _ = self.book()
        sheet = z.read(f"xl/worksheets/sheet{names.index('sweep_jobs') + 1}.xml").decode()
        self.assertIn("<v>5000</v>", sheet)  # a stored number, not a shared string

    def test_language_and_partial_marker(self):  # EX-11, EX-20
        self.set_state(SWEEP, "sweep", "stopped")
        _, _, strings, manifest = self.book(lang="hu")
        self.assertTrue(any(x.startswith("RÉSZLEGES EREDMÉNYEK") for x in strings))
        self.assertTrue(manifest["partial"])
        self.assertIn("Oszlopszótár", strings)

