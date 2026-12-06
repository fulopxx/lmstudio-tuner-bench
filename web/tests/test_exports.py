"""The export routes of the server (WEB-100 to WEB-104) against a fake command line that writes files into the folder
given with --out, as `bench export` does. Needs the server's dependencies (web/server/requirements.txt)."""
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from web.server.bench_cli import CliResult

try:
    from fastapi.testclient import TestClient
except ImportError:  # the server's virtual environment is not used
    TestClient = None

BASE = "http://127.0.0.1:8770"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


class FakeExportCli:
    """Answers `export ... --out DIR` by writing one file per table (csv) or one file, and a manifest like the core's.
    `refuse` makes it answer with the core's refusal (exit code 2) and write nothing."""

    def __init__(self):
        self.calls: list[list[str]] = []
        self.refuse: str | None = None

    def run(self, args, timeout_s):
        self.calls.append(list(args))
        if "--list-formats" in args:
            doc = json.loads((FIXTURES / "export_formats.json").read_text(encoding="utf-8"))["stdout"]
            return CliResult(0, doc, "")
        if self.refuse:
            return CliResult(2, {"error": {"message": self.refuse, "code": 2}}, "")
        out = Path(args[args.index("--out") + 1])
        fmt = args[args.index("--format") + 1]
        out.mkdir(parents=True, exist_ok=True)
        names = ["runs.csv", "sweep_results.csv"] if fmt == "csv" else [f"bench-export.{fmt}"]
        files = []
        for name in names:
            (out / name).write_bytes(f"content of {name}\n".encode())
            files.append({"path": str(out / name), "table": name.split(".")[0], "bytes": (out / name).stat().st_size})
        doc = {"export_schema_version": 1, "format": fmt, "language": None, "partial": False,
               "runs": [{"run": "20261127_022416", "kind": "agent", "state": "done", "done": 10, "total": 10,
                         "partial": False}], "files": files}
        return CliResult(0, doc, "")


@unittest.skipIf(TestClient is None, "server dependencies missing: install web/server/requirements.txt (web/README.md)")
class ExportRouteTest(unittest.TestCase):
    def setUp(self):
        from web.server.app import create_app
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "report" / "web"
        self.cli = FakeExportCli()
        self.client = TestClient(create_app(cli=self.cli, state_dir=Path(self.tmp.name) / "state",
                                            dist=Path(self.tmp.name) / "dist", export_dir=self.root), base_url=BASE)

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def post(self, body, **kw):
        return self.client.post("/api/v1/exports", json=body, **kw)

    # ---- WEB-100: the command with the chosen runs and options, the manifest unchanged
    def test_web_100_runs_the_export_and_returns_its_manifest(self):
        r = self.post({"runs": ["20261127_022416", "20261126_013626"], "format": "xlsx", "lang": "hu",
                       "with_events": True})
        self.assertEqual(r.status_code, 200)
        args = self.cli.calls[-1]
        self.assertEqual(args[:3], ["export", "20261127_022416", "20261126_013626"])
        self.assertEqual(args[args.index("--format") + 1], "xlsx")
        self.assertEqual(args[args.index("--lang") + 1], "hu")
        self.assertIn("--with-events", args)
        self.assertEqual(r.json()["format"], "xlsx")
        self.assertEqual(len(r.json()["files"]), 1)

    def test_web_100_no_lang_and_no_events_when_not_given(self):
        self.post({"runs": ["20261127_022416"], "format": "csv"})
        args = self.cli.calls[-1]
        self.assertNotIn("--lang", args)
        self.assertNotIn("--with-events", args)

    def test_web_100_bad_requests_are_422_and_run_nothing(self):
        for body in ({"format": "csv"}, {"runs": [], "format": "csv"}, {"runs": "20261127_022416", "format": "csv"},
                     {"runs": ["-rf"], "format": "csv"}, {"runs": ["../x"], "format": "csv"},
                     {"runs": ["r1"], "format": "csv", "out": "C:/elsewhere"},
                     {"runs": ["r1"], "format": "csv", "with_events": "yes"}, ["r1"]):
            with self.subTest(body=body):
                self.assertEqual(self.post(body).status_code, 422)
        self.assertEqual(self.client.post("/api/v1/exports", content=b"{not json").status_code, 422)
        self.assertEqual(self.cli.calls, [])

    def test_web_100_refusal_of_the_core_is_409_and_leaves_no_folder(self):
        self.cli.refuse = "run 20261127_022416 is running; export it when it has finished or after pausing it"
        r = self.post({"runs": ["20261127_022416"], "format": "csv"})
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["error"]["message"], self.cli.refuse)
        self.assertFalse(self.root.exists() and any(self.root.iterdir()))

    def test_web_100_time_limit_names_an_incomplete_folder(self):
        real = self.cli.run

        def slow(args, timeout_s):
            real(args, timeout_s)  # writes some files, then the time limit ends the command
            return CliResult(None, None, "")
        self.cli.run = slow
        r = self.post({"runs": ["20261127_022416"], "format": "csv"})
        self.assertEqual(r.status_code, 504)
        message = r.json()["error"]["message"]
        self.assertRegex(message, r"gave no answer within 300 s; the folder report/web/\d{8}_\d{6}_[0-9a-f]{6} may hold "
                                  r"incomplete files$")
        self.assertNotIn(str(self.root), message)  # no local path in the answer

    def test_formats_route_passes_list_formats(self):
        r = self.client.get("/api/v1/exports/formats")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.cli.calls[-1], ["export", "--list-formats"])
        self.assertEqual([f["format"] for f in r.json()["formats"]], ["xlsx", "csv", "md", "json"])

    # ---- WEB-101: POST only, with the Origin check of WEB-21
    def test_web_101_post_only(self):
        self.assertIn(self.client.get("/api/v1/exports").status_code, (404, 405))
        r = self.post({"runs": ["20261127_022416"], "format": "csv"}, headers={"origin": "http://attacker.example"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.cli.calls, [])

    # ---- WEB-102: a new folder below report/web/ for every export
    def test_web_102_every_export_gets_a_new_folder(self):
        ids = set()
        for _ in range(3):
            r = self.post({"runs": ["20261127_022416"], "format": "md"})
            ids.add(r.headers["X-Bench-Export"])
            out = Path(self.cli.calls[-1][self.cli.calls[-1].index("--out") + 1])
            self.assertEqual(out.parent, self.root)
            self.assertEqual(out.name, r.headers["X-Bench-Export"])
        self.assertEqual(len(ids), 3)

    # ---- WEB-103: one file as it is, several as one zip
    def test_web_103_one_file_is_returned_as_it_is(self):
        export_id = self.post({"runs": ["20261127_022416"], "format": "xlsx"}).headers["X-Bench-Export"]
        r = self.client.get(f"/api/v1/exports/{export_id}/download")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content, b"content of bench-export.xlsx\n")
        self.assertIn("bench-export.xlsx", r.headers["content-disposition"])

    def test_web_103_several_files_come_as_one_zip(self):
        export_id = self.post({"runs": ["20261127_022416"], "format": "csv"}).headers["X-Bench-Export"]
        r = self.client.get(f"/api/v1/exports/{export_id}/download")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers["content-type"], "application/zip")
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            self.assertEqual(sorted(z.namelist()), ["runs.csv", "sweep_results.csv"])
            self.assertEqual(z.read("runs.csv"), b"content of runs.csv\n")

    # ---- WEB-104: nothing but the folders of the server
    def test_web_104_unknown_or_foreign_ids_are_404(self):
        (self.root / "20261206_101010_abcdef").mkdir(parents=True)  # an empty folder: no export
        secret = Path(self.tmp.name) / "secret.txt"
        secret.write_bytes(b"TOP-SECRET-CONTENT")
        for export_id in ("20261206_101010_abcdef", "20261206_101010_000000", "..", "..%2F..%2Fsecret.txt",
                          "secret.txt", "export_20261206_101010"):
            with self.subTest(export_id=export_id):
                r = self.client.get(f"/api/v1/exports/{export_id}/download")
                self.assertEqual(r.status_code, 404)
                self.assertNotIn(b"TOP-SECRET-CONTENT", r.content)

    def test_web_104_subfolders_are_not_returned(self):
        export_id = self.post({"runs": ["20261127_022416"], "format": "xlsx"}).headers["X-Bench-Export"]
        sub = self.root / export_id / "sub"
        sub.mkdir()
        (sub / "other.txt").write_text("other", encoding="utf-8")
        r = self.client.get(f"/api/v1/exports/{export_id}/download")
        self.assertEqual(r.content, b"content of bench-export.xlsx\n")


if __name__ == "__main__":
    unittest.main()
