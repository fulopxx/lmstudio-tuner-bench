"""Step F1: the control routes of the server (architecture sections 11.4, 11.5 and 11.9). The plans and control requests
run the fake command line and are waited for; the starts run it detached and are recognised by the GPU lock it writes
(WEB-10, WEB-11, WEB-119, WEB-120, WEB-12)."""
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path
from unittest import mock

from web.server.bench_cli import BenchCli
from web.server.routes import ROUTES, ParamError, arguments, body_values
from web.server.spawn import Spawner

try:
    from fastapi.testclient import TestClient
except ImportError:  # the server's virtual environment is not used
    TestClient = None

REPO = Path(__file__).resolve().parents[2]
FAKE = Path(__file__).resolve().parent / "fake_bench.py"
FIXTURES = REPO / "web" / "fixtures"
BASE = "http://127.0.0.1:8770"


def route(method, path):
    return next(r for r in ROUTES if r.method == method and r.path == path)


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class ArgumentTest(unittest.TestCase):
    def test_web_119_pause_stop_and_resume_carry_source_web(self):
        for path in ("/runs/current/pause", "/runs/current/stop", "/runs/{run}/resume"):
            with self.subTest(route=path):
                args = arguments(route("POST", path), {"run": "20261206_120000"})
                i = args.index("--source")
                self.assertEqual(args[i + 1], "web")

    def test_models_are_joined_with_a_comma(self):
        r = route("POST", "/plans")
        values = body_values(r, {"grid": "configs/quick.json", "models": ["qwen3-1.7b", "qwen3-8b"], "repeats": 3})
        self.assertEqual(arguments(r, values), ["run", "--dry-run", "--grid", "configs/quick.json", "--models",
                                                "qwen3-1.7b,qwen3-8b", "--repeats", "3"])

    def test_a_model_with_a_comma_or_a_leading_dash_is_refused(self):
        r = route("POST", "/plans")
        for bad in (["a,b"], ["--grid"], [""]):
            with self.subTest(models=bad), self.assertRaises(ParamError):
                body_values(r, {"models": bad})

    def test_grid_and_task_files_as_the_core_lists_them(self):
        """`bench agent tasks` gives the absolute path of a task set (with a drive, backslashes and maybe spaces),
        `bench grids` a relative one; both reach the command line as one argument."""
        r = route("POST", "/sequence-plans")
        good = {"grid": "configs/quick.json", "agent_tasks": r"F:\LMstudio bench\tasks\m1.json"}
        self.assertEqual(body_values(r, good), good)
        self.assertEqual(body_values(route("POST", "/agent-plans"), {"tasks": "/home/u/bench/tasks/m1.json"}),
                         {"tasks": "/home/u/bench/tasks/m1.json"})
        for bad in ("--json", "-x", ".hidden.json", "a\nb", ""):
            with self.subTest(grid=bad), self.assertRaises(ParamError):
                body_values(r, {"grid": bad})

    def test_body_values_are_typed(self):
        r = route("POST", "/agent-plans")
        self.assertEqual(body_values(r, {"temperature": 0.6, "repeats": 5}), {"temperature": 0.6, "repeats": 5})
        for bad in ({"repeats": "5"}, {"repeats": 2.5}, {"repeats": True}, {"repeats": -1}, {"unknown": 1},
                    {"temperature": float("inf")}):
            with self.subTest(body=bad), self.assertRaises(ParamError):
                body_values(r, bad)

    def test_close_reason_is_one_line_not_an_option(self):
        r = route("POST", "/runs/{run}/close")
        self.assertEqual(body_values(r, {"reason": "measured again later"}), {"reason": "measured again later"})
        for bad in ("-x", "two\nlines", "x" * 201):
            with self.subTest(reason=bad), self.assertRaises(ParamError):
                body_values(r, {"reason": bad})

    def test_web_12_no_start_offers_a_scripted_run(self):
        flags = {p.flag for r in ROUTES if r.step == "F" for p in r.params}
        self.assertFalse({"--scripted", "--agent-scripted"} & flags)


class SpawnTest(unittest.TestCase):
    """The detached start with the fake command line: it writes the lock of BENCH_WEB_STATE like a real run."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.state, self.runtime = root / "state", root / ".runtime"
        self.state.mkdir()
        env = mock.patch.dict(os.environ, {"BENCH_WEB_STATE": str(self.state)})
        env.start()
        self.addCleanup(env.stop)
        self.spawner = Spawner(BenchCli([sys.executable, str(FAKE)]), self.state, runtime=self.runtime)

    def tearDown(self):
        for child in self.spawner._children:  # the fake runs end within 3 s; their output files can go only then
            child.wait(15)
        for _ in range(40):  # the run of test_web_10 is not a child of this process: it removes its lock at its end
            if not (self.state / "active.json").exists():
                break
            time.sleep(0.1)
        time.sleep(0.3)
        self.tmp.cleanup()

    def test_web_11_a_run_that_takes_the_lock_is_answered_202_with_its_id(self):
        t0 = time.time()
        status, doc = self.spawner.start(["run", "--grid", "configs/quick.json", "--models", "qwen3-1.7b"])
        self.assertEqual(status, 202)
        self.assertEqual((doc["run"], doc["kind"]), ("20261206_120000", "sweep"))
        self.assertLess(time.time() - t0, 10)

    def test_web_120_the_output_files_of_each_start_are_recorded_by_run(self):
        _, doc = self.spawner.start(["run", "--grid", "configs/quick.json", "--models", "qwen3-1.7b"])
        lines = (self.runtime / "runs" / "20261206_120000.jsonl").read_text(encoding="utf-8").splitlines()
        entry = json.loads(lines[-1])
        self.assertEqual(entry["start"], doc["start"])
        self.assertTrue((self.runtime / entry["stdout"]).is_file())
        self.assertTrue((self.runtime / entry["stderr"]).is_file())
        for _ in range(60):  # the run ends after 3 s and its document reaches its own output file
            if (self.runtime / entry["stdout"]).read_text(encoding="utf-8").strip():
                break
            time.sleep(0.1)
        self.assertEqual(json.loads((self.runtime / entry["stdout"]).read_text(encoding="utf-8"))["run"],
                         "20261206_120000")

    def test_web_11_a_refused_start_is_answered_with_its_document(self):
        status, doc = self.spawner.start(["run", "--grid", "configs/beginner.json", "--models", "qwen3-1.7b"])
        self.assertEqual(status, 409)
        self.assertEqual(doc, fixture("start_refused.json")["stdout"])

    def test_web_11_a_command_that_ends_at_once_gives_its_document(self):
        status, doc = self.spawner.start(["resume", "--source", "web", "--run", "20261206_120000"])
        self.assertEqual((status, doc["message"]), (200, "resume requested"))
        self.assertTrue((self.runtime / "runs" / "20261206_120000.jsonl").is_file())

    def test_web_11_no_lock_within_the_waiting_time_is_504(self):
        self.spawner.wait_s = 0.5
        status, doc = self.spawner.start(["run", "--grid", "configs/quick.json", "--models", "qwen3-8b"])
        self.assertEqual(status, 504)
        self.assertIn("web/.runtime/starts/", doc["error"]["message"])

    def test_web_11_a_lock_held_before_the_start_does_not_count(self):
        old = {"schema_version": 1, "run": "20261201_000000", "kind": "sweep", "pid": 1, "started": time.time() - 60}
        (self.state / "active.json").write_text(json.dumps(old), encoding="utf-8")
        self.spawner.wait_s = 0.5
        status, _ = self.spawner.start(["run", "--grid", "configs/quick.json", "--models", "qwen3-8b"])
        self.assertEqual(status, 504)
        (self.state / "active.json").unlink()

    def test_web_10_the_run_survives_the_end_of_the_process_that_started_it(self):
        # a short-lived "server" starts the fake run and exits at once; the run must go on and finish by itself
        script = textwrap.dedent(f"""
            import sys
            from pathlib import Path
            sys.path.insert(0, {str(REPO)!r})
            from web.server.bench_cli import BenchCli
            from web.server.spawn import Spawner
            s = Spawner(BenchCli([sys.executable, {str(FAKE)!r}]), Path({str(self.state)!r}),
                        runtime=Path({str(self.runtime)!r}))
            status, doc = s.start(["run", "--grid", "configs/quick.json", "--models", "qwen3-1.7b"])
            print(status, doc["start"])
        """)
        p = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, timeout=30)
        status, start = p.stdout.split()
        self.assertEqual(status, "202")
        self.assertTrue((self.state / "active.json").exists(), "the run ended with the process that started it")
        out = self.runtime / "starts" / f"{start}.out"
        for _ in range(60):
            if out.read_text(encoding="utf-8").strip():
                break
            time.sleep(0.1)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["run"], "20261206_120000")


@unittest.skipIf(TestClient is None, "server dependencies missing: install web/server/requirements.txt (web/README.md)")
class ControlRouteTest(unittest.TestCase):
    def setUp(self):
        from web.server.app import create_app
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.state = root / "state"
        self.state.mkdir()
        env = mock.patch.dict(os.environ, {"BENCH_WEB_STATE": str(self.state)})
        env.start()
        self.addCleanup(env.stop)
        app = create_app(cli=BenchCli([sys.executable, str(FAKE)]), state_dir=self.state, dist=root / "dist",
                         runtime=root / ".runtime")
        self.client = TestClient(app, base_url=BASE)

    def tearDown(self):
        self.client.close()
        for _ in range(40):
            if not (self.state / "active.json").exists():
                break
            time.sleep(0.1)
        time.sleep(0.3)
        self.tmp.cleanup()

    def post(self, path, body=None, **kw):
        return self.client.post("/api/v1" + path, json=body, **kw)

    def test_web_125_plans_return_the_dry_run_document(self):
        cases = [("/plans", {"grid": "configs/quick.json", "models": ["qwen3-1.7b"]}, "plan_sweep.json"),
                 ("/agent-plans", {"models": ["qwen3-1.7b"], "tasks": "tasks/m1.json"}, "plan_agent.json"),
                 ("/sequence-plans", {"grid": "configs/quick.json", "models": ["qwen3-1.7b"],
                                      "agent_models": ["qwen3-1.7b"], "agent_tasks": "tasks/m1.json"},
                  "plan_sequence.json")]
        for path, body, name in cases:
            with self.subTest(route=path):
                r = self.post(path, body)
                self.assertEqual(r.status_code, 200, r.text)
                self.assertEqual(r.json(), fixture(name)["stdout"])

    def test_web_126_a_refused_plan_is_409_with_the_core_message(self):
        r = self.post("/sequence-plans", {"grid": "configs/quick.json", "models": ["qwen3-1.7b"],
                                          "agent_tasks": "tasks/m1.json"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json(), fixture("plan_sequence_no_agent.json")["stdout"])

    def test_web_11_starts_answer_202_with_the_run_id(self):
        r = self.post("/runs", {"grid": "configs/quick.json", "models": ["qwen3-1.7b"]})
        self.assertEqual(r.status_code, 202, r.text)
        self.assertEqual(r.json()["run"], "20261206_120000")

    def test_control_requests_and_their_refusals(self):
        cases = [("/runs/current/pause", None, 200, "pause_ok.json"),
                 ("/runs/current/stop", {"now": True}, 200, "stop_now_ok.json"),
                 ("/runs/20261206_120000/close", {"reason": "measured again later"}, 200, "close_stopped.json"),
                 ("/runs/20261203_065828/close", None, 409, "close_done.json"),
                 ("/runs/19990101_000000/resume", None, 409, "resume_unknown.json"),
                 ("/models/refresh", None, 200, "models_refresh.json")]
        for path, body, status, name in cases:
            with self.subTest(route=path):
                r = self.post(path, body)
                self.assertEqual(r.status_code, status, r.text)
                self.assertEqual(r.json(), fixture(name)["stdout"])

    def test_invalid_bodies_and_query_parameters_are_422(self):
        for path, body, kw in [("/runs/current/pause", {"now": "yes"}, {}), ("/plans", {"grids": "x"}, {}),
                               ("/runs/bad.id/close", None, {}), ("/runs/current/stop", None, {"params": {"now": 1}})]:
            with self.subTest(route=path, body=body):
                self.assertEqual(self.post(path, body, **kw).status_code, 422)

    def test_web_21_a_start_from_a_foreign_page_is_refused(self):
        r = self.post("/runs", {"grid": "configs/quick.json", "models": ["qwen3-1.7b"]},
                      headers={"Origin": "http://evil.example"})
        self.assertEqual(r.status_code, 403)
        self.assertFalse((self.state / "active.json").exists())


if __name__ == "__main__":
    unittest.main()
