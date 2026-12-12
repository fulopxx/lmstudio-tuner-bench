"""The web server against the fake command line (WEB-52): answers and errors (WEB-05 to WEB-07), the log read
(WEB-08), the request checks (WEB-20 to WEB-22) and the built interface (WEB-46). Needs the server's dependencies
(web/server/requirements.txt); without them the tests are skipped with a message."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from web.server.routes import ROUTES, arguments

try:
    from fastapi.testclient import TestClient
except ImportError:  # the server's virtual environment is not used
    TestClient = None

FAKE = Path(__file__).resolve().parent / "fake_bench.py"
BASE = "http://127.0.0.1:8770"


@unittest.skipIf(TestClient is None, "server dependencies missing: install web/server/requirements.txt (web/README.md)")
class ServerTest(unittest.TestCase):
    def setUp(self):
        from web.server.app import create_app
        from web.server.bench_cli import BenchCli
        self.tmp = tempfile.TemporaryDirectory()
        self.state = Path(self.tmp.name) / "state"
        self.dist = Path(self.tmp.name) / "dist"
        self.cli = BenchCli([sys.executable, str(FAKE)])
        self.client = TestClient(create_app(cli=self.cli, state_dir=self.state, dist=self.dist), base_url=BASE)

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def get(self, path, **kw):
        return self.client.get("/api/v1" + path, **kw)

    # ---- answers (WEB-01, WEB-05 to WEB-07)
    def test_web_117_rules_route_returns_the_rule_texts_of_the_core(self):
        r = self.get("/rules")
        self.assertEqual(r.status_code, 200)
        fixture = json.loads((FAKE.parent.parent / "fixtures" / "rules.json").read_text(encoding="utf-8"))
        self.assertEqual(r.json(), fixture["stdout"])
        self.assertTrue(all(rule["description_hu"] for rule in r.json()["rules"]))

    def test_web_05_document_unchanged_with_200(self):
        r = self.get("/runs")
        self.assertEqual(r.status_code, 200)
        fixture = json.loads((FAKE.parent.parent / "fixtures" / "runs.json").read_text(encoding="utf-8"))
        self.assertEqual(r.json(), fixture["stdout"])

    def test_web_05_result_document_with_another_code_is_200(self):
        r = self.get("/machine/check")  # exit code 1: machine not ready
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["ready"])

    def test_web_05_nested_error_field_is_not_an_error_document(self):
        r = self.get("/agent-runs/20261203_070224/attempts/t1-1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["row"]["error"], "tool timeout")

    def test_web_06_error_document_code_2_is_409(self):
        r = self.get("/runs/19990101_000000/status")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["error"]["code"], 2)

    def test_web_06_error_document_code_3_is_409(self):
        r = self.get("/agent-runs/20261203_070224/report")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["error"]["code"], 3)

    def test_web_07_no_document_is_500_with_standard_error(self):
        r = self.get("/runs/20261203_065828/evaluation", params={"in_tokens": 7})
        self.assertEqual(r.status_code, 500)
        self.assertIn("invented for the test", r.json()["error"]["message"])

    def test_web_71_reports_are_read_without_writing_a_file(self):
        # the fixtures match only an argv with --no-write: without it the fake command line has no answer (500)
        r = self.get("/runs/20261203_065828/evaluation", params={"in_tokens": 7})
        self.assertIn("invented for the test", r.json()["error"]["message"])
        self.assertEqual(self.get("/agent-runs/20261203_070224/report").status_code, 409)
        for path in ("/runs/{run}/evaluation", "/agent-runs/{run}/report"):
            route = next(r for r in ROUTES if r.path == path)
            with self.subTest(route=path):
                self.assertIn("--no-write", arguments(route, {"run": "x"}))

    def test_options_reach_the_command_line(self):
        self.assertEqual(self.get("/runs/current", params={"jobs": "true"}).json()["jobs"][0]["n"], 1)
        self.assertEqual(self.get("/models", params={"where": "tool_use,!vision"}).json()["where"], "tool_use,!vision")

    def test_timeout_is_504(self):
        from web.server.bench_cli import to_http
        args = ["models", "list", "--new", "999"]
        status, body = to_http(self.cli.run(args, 0.5), args, 0.5)
        self.assertEqual(status, 504)
        self.assertEqual(body["error"]["origin"], "server")

    def test_invalid_parameters_are_refused_before_the_command_line(self):
        self.assertEqual(self.get("/runs/--json/status").status_code, 422)  # no option smuggled in as an id
        self.assertEqual(self.get("/runs/x/evaluation", params={"in_tokens": "many"}).status_code, 422)
        self.assertEqual(self.get("/runs", params={"bogus": "1"}).status_code, 422)
        self.assertEqual(self.get("/models", params={"where": "-x"}).status_code, 422)

    def test_web_64_run_ids_take_letters_digits_underscore_and_hyphen_only(self):
        from web.server.routes import RUN_ID
        bad = ["a.b", "a:b", "a@b", "-x", "x" * 65, "%2E%2E", "a%2Fb"]
        routes = ["/runs/{}/status", "/runs/{}/log", "/runs/{}/evaluation", "/agent-runs/{}/report",
                  "/agent-runs/{}/attempts/direct-file-1"]
        for route in routes:
            for run in bad:
                with self.subTest(route=route, run=run):
                    self.assertIn(self.get(route.format(run)).status_code, (404, 422))  # never reaches the command
        for run in ("a.b", "a:b", "-x", "x" * 65):
            self.assertEqual(self.get(f"/runs/{run}/status").status_code, 422, run)
            self.assertEqual(self.get(f"/runs/{run}/log").status_code, 422, run)
        for route in routes:  # "$" alone would let a trailing newline through
            with self.subTest(route=route, run="abc%0A"):
                self.assertEqual(self.get(route.format("abc%0A")).status_code, 422)
        for run in ("20261203_065828", "x", "a-b_c", "x" * 64):
            self.assertIsNotNone(RUN_ID.fullmatch(run), run)

    def test_no_pattern_accepts_a_trailing_newline(self):
        self.assertEqual(self.get("/agent-runs/r1/attempts/x%0A").status_code, 422)  # ID
        self.assertEqual(self.get("/task-sets/x%0A").status_code, 422)  # ID
        self.assertEqual(self.get("/agent-runs/r1/attempts/x", params={"model": "m\n"}).status_code, 422)  # ID
        self.assertEqual(self.get("/models", params={"where": "tool_use\n"}).status_code, 422)  # WHERE

    def test_unknown_route_is_404_error_document(self):
        r = self.get("/nothing/here")
        self.assertEqual(r.status_code, 404)
        self.assertIn("error", r.json())

    # ---- log (WEB-08)
    def test_web_08_log_from_offset_complete_lines_only(self):
        log = self.state / "runs" / "20261203_065828" / "progress.log"
        log.parent.mkdir(parents=True)
        log.write_bytes("06:58:29 job 1 started\n06:58:40 job 1 ok\n06:58:41 job 2 sta".encode("utf-8"))
        before = log.read_bytes()
        first = self.get("/runs/20261203_065828/log").json()
        self.assertEqual(first["lines"], ["06:58:29 job 1 started", "06:58:40 job 1 ok"])
        with log.open("ab") as f:
            f.write(b"rted\n")
        second = self.get("/runs/20261203_065828/log", params={"offset": first["offset"]}).json()
        self.assertEqual(second["lines"], ["06:58:41 job 2 started"])
        self.assertEqual(log.read_bytes(), before + b"rted\n")  # read only

    def test_web_08_missing_log_and_bad_offset(self):
        self.assertEqual(self.get("/runs/20261203_000000/log").status_code, 404)
        self.assertEqual(self.get("/runs/x/log", params={"offset": "-1"}).status_code, 422)
        self.assertIn(self.get("/runs/..%2F..%2Fsecret/log").status_code, (404, 422))  # never a file outside

    # ---- request checks (WEB-20 to WEB-22)
    def test_web_20_foreign_host_is_refused(self):
        r = self.get("/runs", headers={"host": "attacker.example:8770"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.get("/runs", headers={"host": "localhost:8770"}).status_code, 200)

    def test_web_21_post_with_foreign_origin_is_refused(self):
        r = self.client.post("/api/v1/runs", headers={"origin": "http://attacker.example"})
        self.assertEqual(r.status_code, 403)
        r = self.client.post("/api/v1/runs", headers={"origin": BASE})
        self.assertNotEqual(r.status_code, 403)  # /runs has no POST route in step E: 404 or 405

    def test_web_22_no_cors_headers(self):
        r = self.get("/runs", headers={"origin": "http://attacker.example"})
        self.assertFalse([h for h in r.headers if h.lower().startswith("access-control-")])

    def test_state_folder_of_another_checkout(self):
        from unittest import mock
        from web.server.app import ENV_STATE, create_app
        log = self.state / "runs" / "r1" / "progress.log"
        log.parent.mkdir(parents=True)
        log.write_text("from the other checkout\n", encoding="utf-8")
        with mock.patch.dict("os.environ", {ENV_STATE: str(self.state)}), \
                TestClient(create_app(cli=self.cli, dist=self.dist), base_url=BASE) as c:
            self.assertEqual(c.get("/api/v1/runs/r1/log").json()["lines"], ["from the other checkout"])

    # ---- build id (WEB-74)
    def test_web_74_every_api_answer_names_the_build(self):
        import os
        from web.server.app import BUILD_HEADER, create_app
        self.assertNotIn(BUILD_HEADER, self.get("/runs").headers)  # no build: development with the Vite server
        self.dist.mkdir()
        index = self.dist / "index.html"
        index.write_text('<script src="/assets/index-aaaa.js"></script>', encoding="utf-8")
        with TestClient(create_app(cli=self.cli, state_dir=self.state, dist=self.dist), base_url=BASE) as c:
            first = c.get("/api/v1/runs").headers.get(BUILD_HEADER)
            self.assertTrue(first)
            self.assertEqual(c.get("/api/v1/nothing").headers.get(BUILD_HEADER), first)  # error answers too
            self.assertEqual(c.get("/api/v1/runs/x/evaluation", params={"in_tokens": "many"}).headers.get(BUILD_HEADER),
                             first)
            self.assertNotIn(BUILD_HEADER, c.get("/").headers)  # only the API
            index.write_text('<script src="/assets/index-bbbb.js"></script>', encoding="utf-8")  # a rebuild
            st = index.stat()
            os.utime(index, ns=(st.st_atime_ns, st.st_mtime_ns + 1_000_000_000))
            second = c.get("/api/v1/runs").headers.get(BUILD_HEADER)
            self.assertTrue(second)
            self.assertNotEqual(second, first)
            self.assertEqual(c.get("/api/v1/runs").headers.get(BUILD_HEADER), second)

    # ---- built interface (WEB-46)
    def test_web_46_serves_the_built_interface_with_fallback(self):
        from web.server.app import create_app
        self.dist.mkdir()
        (self.dist / "index.html").write_text("<!doctype html><title>bench</title>", encoding="utf-8")
        (self.dist / "app.js").write_text("console.log(1)", encoding="utf-8")
        with TestClient(create_app(cli=self.cli, state_dir=self.state, dist=self.dist), base_url=BASE) as c:
            self.assertIn("<title>bench</title>", c.get("/").text)
            self.assertIn("console.log", c.get("/app.js").text)
            self.assertIn("<title>bench</title>", c.get("/runs/20261203_065828").text)  # the interface's own route
            self.assertEqual(c.get("/api/v1/nothing").status_code, 404)  # the API is not covered by the fallback
            # index.html names the current build's assets: it must not be served from the browser cache
            for path in ("/", "/index.html", "/runs/20261203_065828"):
                self.assertEqual(c.get(path).headers.get("cache-control"), "no-cache", path)


@unittest.skipIf(TestClient is None, "server dependencies missing: install web/server/requirements.txt (web/README.md)")
class DistTypeTest(unittest.TestCase):
    def test_web_172_interface_types_do_not_depend_on_the_machine(self):
        """A machine whose registry says text/plain for .js (and everything else) still gets the right types."""
        import mimetypes
        from unittest import mock
        from web.server.app import create_app
        from web.server.bench_cli import BenchCli
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp) / "dist"
            (dist / "assets").mkdir(parents=True)
            files = {"index.html": "text/html", "assets/app.js": "text/javascript", "assets/m.mjs": "text/javascript",
                     "assets/app.css": "text/css", "assets/a.svg": "image/svg+xml", "assets/a.json": "application/json",
                     "assets/a.wasm": "application/wasm", "assets/f.woff2": "font/woff2"}
            for rel in files:
                (dist / rel).write_bytes(b"x")
            plain = lambda *a, **k: ("text/plain", None)
            with mock.patch.object(mimetypes, "guess_type", plain), \
                    mock.patch.object(mimetypes.MimeTypes, "guess_type", plain), \
                    TestClient(create_app(cli=BenchCli([sys.executable, str(FAKE)]), state_dir=Path(tmp) / "state",
                                          dist=dist), base_url=BASE) as c:
                for rel, want in files.items():
                    with self.subTest(rel=rel):
                        got = c.get("/" + rel).headers["content-type"].split(";")[0]
                        self.assertEqual(got, want)
                self.assertEqual(c.get("/runs/x").headers["content-type"].split(";")[0], "text/html")  # index.html


@unittest.skipIf(TestClient is None, "server dependencies missing: install web/server/requirements.txt (web/README.md)")
class StartTest(unittest.TestCase):
    def run_main(self, argv):
        from unittest import mock
        from web.server import __main__ as start
        with mock.patch.object(start.uvicorn, "run") as run:
            start.main(argv)
        return run.call_args.kwargs

    def test_web_158_no_line_per_request_and_no_colour_codes(self):
        kw = self.run_main([])
        self.assertEqual((kw["host"], kw["port"], kw["access_log"], kw["use_colors"]), ("127.0.0.1", 8770, False, False))
        self.assertTrue(self.run_main(["--access-log"])["access_log"])


if __name__ == "__main__":
    unittest.main()
