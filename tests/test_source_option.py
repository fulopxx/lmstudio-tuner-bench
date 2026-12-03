"""Offline tests of `--source` on `bench pause`, `bench stop` and `bench resume` (WEB-30): the web server runs the
command line with `--source web`, and the request records that source (IF-14)."""
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.cli import main as cli  # noqa: E402
from bench.core import progress, runstate, sweep  # noqa: E402

WINDOWS = os.name == "nt"


class SourceOptionTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        self.patches = [mock.patch.object(runstate, "STATE", root / "state"), mock.patch.object(sweep, "ROOT", root)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.dir.cleanup()
        progress.set_sink(None)

    def active_sweep(self, state="running", run="busy"):
        runstate.new_run_dir(run)
        runstate.init_files(run)
        runstate.write_json(runstate.active_path(), {"run": run, "kind": "sweep", "pid": os.getpid(),
                                                     "pid_created": runstate.process_created(os.getpid())})
        runstate.write_json(runstate.status_path(run), {"run": run, "kind": "sweep", "state": state,
                                                        "heartbeat": time.time(), "pid": os.getpid(),
                                                        "pid_created": runstate.process_created(os.getpid())})
        return run

    def cli_json(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = cli.main([*args, "--json"])
        return code, json.loads(out.getvalue())

    @unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
    def test_pause_and_stop_record_the_source(self):
        run = self.active_sweep()
        for cmd, source in (("pause", "web"), ("stop", "web"), ("pause", "cli")):
            with self.subTest(cmd=cmd, source=source):
                code, doc = self.cli_json(cmd, "--source", source)
                self.assertEqual((code, doc["source"]), (0, source))
                self.assertEqual((runstate.control(run)["cmd"], runstate.control(run)["source"]), (cmd, source))
        self.assertEqual(sweep.run_status()["last_request"]["source"], "cli")

    @unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
    def test_cli_is_the_default(self):
        run = self.active_sweep()
        self.cli_json("stop")
        self.assertEqual(runstate.control(run)["source"], "cli")

    @unittest.skipUnless(WINDOWS, "the process check is implemented for Windows")
    def test_resume_of_a_paused_run_records_the_source(self):
        run = self.active_sweep(state="paused")
        code, doc = self.cli_json("resume", "--source", "web")
        self.assertEqual((code, doc["message"]), (0, "resume requested"))
        self.assertEqual((runstate.control(run)["cmd"], runstate.control(run)["source"]), ("run", "web"))

    def test_resume_from_disk_passes_the_source_to_the_restarted_run(self):
        run = "20260101_000001"
        runstate.new_run_dir(run)
        runstate.write_json(runstate.run_dir(run) / "plan.json", {"jobs": [], "options": {}})
        runstate.write_json(runstate.status_path(run), {"run": run, "kind": "sweep", "state": "stopped"})
        seen = {}

        def fake_execute(run_id, redo_failed=False, source=None):
            seen.update(run=run_id, source=source)
            return 0

        with mock.patch.object(sweep, "execute", fake_execute):
            code, doc = self.cli_json("resume", "--run", run, "--source", "web")
        self.assertEqual((code, seen), (0, {"run": run, "source": "web"}))

    def test_other_sources_are_refused_by_the_parser(self):
        for cmd in ("pause", "stop", "resume"):
            with self.subTest(cmd=cmd), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
                cli.main([cmd, "--source", "runner"])
            self.assertEqual(e.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
