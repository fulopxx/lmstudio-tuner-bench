"""The launcher of a clone (WEB-161 to WEB-171) on fake folders and fake programs: the prerequisite checks, the
install and build decisions, the port and the options. Nothing is installed, built or started. Standard library only."""
import io
import json
import os
import subprocess
import tempfile
import time
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from web import launcher


def done(out: str):
    return subprocess.CompletedProcess([], 0, stdout=out, stderr="")


class PrerequisiteTest(unittest.TestCase):
    def test_web_162_node_version_text_is_parsed(self):
        self.assertEqual(launcher.parse_node_version("v24.1.0\n"), (24, 1, 0))
        self.assertEqual(launcher.parse_node_version("v26.13.0"), (26, 13, 0))
        self.assertIsNone(launcher.parse_node_version("not node"))

    def test_web_162_node_missing_or_too_old_is_named_with_the_found_version(self):
        self.assertEqual(launcher.node_problem(which=lambda name: None), "-")
        old = launcher.node_problem(which=lambda name: "node.exe", run=lambda *a, **k: done("v22.9.0\n"))
        self.assertEqual(old, "v22.9.0")
        self.assertIsNone(launcher.node_problem(which=lambda name: "node.exe", run=lambda *a, **k: done("v24.0.0")))

    def test_web_162_lms_is_asked_through_the_command_line(self):
        def check(level, detail):
            doc = {"schema_version": 1, "ready": False, "findings": [
                {"check": "lms", "level": level, "value": None, "detail": detail},
                {"check": "free_vram_mib", "level": "fail", "value": 100, "detail": "not a prerequisite"}]}
            return lambda cmd, **kw: (self.assertEqual(cmd[1:], ["-m", "bench.cli", "check", "--json"]),
                                      done(json.dumps(doc)))[1]
        self.assertIsNone(launcher.lms_problem(Path("."), run=check("ok", "lms answers")))
        self.assertEqual(launcher.lms_problem(Path("."), run=check("fail", "lms not found: C:/x/lms.exe")),
                         "lms not found: C:/x/lms.exe")
        self.assertIn("bench check", launcher.lms_problem(Path("."), run=lambda cmd, **kw: done("Traceback ...")))

    def test_web_162_another_python_only_warns(self):
        self.assertIsNone(launcher.python_note(launcher.TESTED_PYTHON))
        self.assertEqual(launcher.python_note((3, 12)), "warn.python")

    def test_web_162_a_missing_prerequisite_stops_before_any_install(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(launcher, "node_problem", return_value="-"), \
                mock.patch.object(launcher.subprocess, "run") as run, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(launcher.main(["--yes"], root=Path(tmp)), 1)
        run.assert_not_called()
        self.assertIn("Node.js 24 or newer is needed", out.getvalue())

    def test_web_162_lms_not_answering_stops_with_the_cores_words(self):
        with tempfile.TemporaryDirectory() as tmp,                 mock.patch.object(launcher, "node_problem", return_value=None),                 mock.patch.object(launcher, "lms_problem", return_value="lms not found"),                 mock.patch.object(launcher.subprocess, "run") as run, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(launcher.main(["--lang", "hu"], root=Path(tmp)), 1)
        run.assert_not_called()
        self.assertIn("Az LM Studio lms parancsa nem válaszol (lms not found)", out.getvalue())


def clone(tmp: str) -> Path:
    """The pinned files of a fresh clone, without anything installed or built."""
    root = Path(tmp)
    for rel, text in (("web/server/requirements.txt", "fastapi==1\n"), ("harness/package-lock.json", "{}"),
                      ("web/frontend/package-lock.json", "{}"), ("web/frontend/src/main.tsx", "x"),
                      ("web/frontend/index.html", "<html>")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    return root


class InstallTest(unittest.TestCase):
    def test_web_165_a_fresh_clone_needs_every_install_and_a_stamp_ends_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            parts = launcher.parts(clone(tmp))
            self.assertEqual([launcher.needs_install(p) for p in parts], [True, True, True])
            for p in parts:
                p["stamp"].parent.mkdir(parents=True, exist_ok=True)
                p["stamp"].write_text(launcher.file_hash(p["pinned"]), encoding="utf-8")
            self.assertEqual([launcher.needs_install(p) for p in parts], [False, False, False])

    def test_web_165_a_changed_pinned_file_needs_the_install_again(self):
        with tempfile.TemporaryDirectory() as tmp:
            venv = launcher.parts(clone(tmp))[0]
            venv["stamp"].parent.mkdir(parents=True)
            venv["stamp"].write_text(launcher.file_hash(venv["pinned"]), encoding="utf-8")
            venv["pinned"].write_text("fastapi==2\n", encoding="utf-8")
            self.assertTrue(launcher.needs_install(venv))

    def test_web_165_the_stamps_are_inside_ignored_folders(self):
        root = launcher.ROOT
        for p in launcher.parts(root):
            rel = p["stamp"].relative_to(root).as_posix()
            ignored = subprocess.run(["git", "check-ignore", "-q", rel], cwd=root).returncode == 0
            self.assertTrue(ignored, f"{rel} would show in git status")

    def test_web_164_the_installs_are_pinned_and_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = clone(tmp)
            venv, harness, frontend = launcher.parts(root)
            cmds = launcher.install_commands(venv, root, "npm.cmd")
            self.assertEqual(cmds[0][0][1:], ["-m", "venv", str(root / "web" / ".venv")])
            self.assertEqual(cmds[1][0][1:], ["-m", "pip", "install", "-r", str(root / "web/server/requirements.txt")])
            self.assertEqual(launcher.install_commands(harness, root, "npm.cmd"), [(["npm.cmd", "ci", "--ignore-scripts"], root / "harness")])
            self.assertEqual(launcher.install_commands(frontend, root, "npm.cmd")[0][1], root / "web" / "frontend")

    def test_web_163_the_first_start_lists_and_asks_and_no_installs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(launcher, "node_problem", return_value=None), \
                mock.patch.object(launcher, "lms_problem", return_value=None), \
                mock.patch("builtins.input", return_value="n") as ask, \
                mock.patch.object(launcher.subprocess, "run") as run, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(launcher.main([], root=clone(tmp)), 1)
        ask.assert_called_once()
        run.assert_not_called()
        self.assertIn("web\\.venv", out.getvalue())
        self.assertIn("harness\\node_modules", out.getvalue())

    def test_web_163_yes_installs_without_asking_and_writes_the_stamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = clone(tmp)

            def fake_run(cmd, cwd=None, **kw):  # the installs create their folders, as the real ones do
                for p in launcher.parts(root):
                    p["folder"].mkdir(parents=True, exist_ok=True)
                return subprocess.CompletedProcess(cmd, 0)
            with mock.patch.object(launcher, "node_problem", return_value=None), \
                    mock.patch.object(launcher, "lms_problem", return_value=None), \
                    mock.patch("builtins.input") as ask, \
                    mock.patch.object(launcher.subprocess, "run", side_effect=fake_run) as run, \
                    mock.patch.object(launcher, "needs_build", return_value=False), \
                    mock.patch.object(launcher, "port_state", return_value="ours"), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(launcher.main(["--yes", "--no-browser"], root=root), 0)
            ask.assert_not_called()
            self.assertEqual(run.call_count, 4)  # venv, pip, two npm ci
            self.assertEqual([launcher.needs_install(p) for p in launcher.parts(root)], [False, False, False])


class ExistingInstallTest(unittest.TestCase):
    LOCK = {"packages": {"": {"name": "x"}, "node_modules/a": {"version": "1.0.0"},
                         "node_modules/@esbuild/linux-x64": {"version": "0.1.0", "optional": True}}}

    def npm_part(self, tmp, record):
        root = clone(tmp)
        part = launcher.parts(root)[1]
        part["pinned"].write_text(json.dumps(self.LOCK), encoding="utf-8")
        if record is not None:
            part["folder"].mkdir(parents=True)
            (part["folder"] / ".package-lock.json").write_text(json.dumps({"packages": record}), encoding="utf-8")
        return part

    def test_web_171_npm_install_matching_the_lock_counts_as_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(launcher.npm_matches(self.npm_part(tmp, {"node_modules/a": {"version": "1.0.0"}})))

    def test_web_171_npm_install_with_another_version_or_without_a_record_does_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(launcher.npm_matches(self.npm_part(tmp, {"node_modules/a": {"version": "2.0.0"}})))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(launcher.npm_matches(self.npm_part(tmp, {})))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(launcher.npm_matches(self.npm_part(tmp, None)))

    def test_web_171_venv_compares_the_pinned_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = clone(tmp)
            part = launcher.parts(root)[0]
            part["pinned"].write_text("# pinned\nFastAPI==1.2\npydantic_core==2.0 ; python_version>'3'\n", encoding="utf-8")
            self.assertEqual(launcher.pinned_requirements(part["pinned"]), {"fastapi": "1.2", "pydantic-core": "2.0"})
            self.assertIsNone(launcher.venv_matches(part, root))  # no web\.venv yet
            py = launcher.venv_python(root)
            py.parent.mkdir(parents=True)
            py.write_bytes(b"")
            listed = lambda out: (lambda cmd, **kw: done(json.dumps(out)))
            self.assertTrue(launcher.venv_matches(part, root, listed({"fastapi": "1.2", "pydantic-core": "2.0", "pip": "26"})))
            self.assertFalse(launcher.venv_matches(part, root, listed({"fastapi": "1.1", "pydantic-core": "2.0"})))

    def test_web_171_a_matching_install_is_recorded_without_installing(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(launcher, "node_problem", return_value=None), \
                mock.patch.object(launcher, "lms_problem", return_value=None), \
                mock.patch.object(launcher, "installed_matches", return_value=True), \
                mock.patch.object(launcher, "needs_build", return_value=False), \
                mock.patch.object(launcher, "port_state", return_value="ours"), \
                mock.patch("builtins.input") as ask, \
                mock.patch.object(launcher.subprocess, "run") as run, redirect_stdout(io.StringIO()):
            root = clone(tmp)
            for p in launcher.parts(root):
                p["folder"].mkdir(parents=True, exist_ok=True)
            self.assertEqual(launcher.main(["--no-browser"], root=root), 0)
            self.assertEqual([launcher.needs_install(p) for p in launcher.parts(root)], [False, False, False])
        ask.assert_not_called()
        run.assert_not_called()

    def test_web_163_enter_answers_yes(self):
        self.assertIn("", launcher.YES["en"])
        self.assertIn("", launcher.YES["hu"])
        self.assertIn("[Y/n]", launcher.TEXT["en"]["install.ask"])
        self.assertIn("[I/n]", launcher.TEXT["hu"]["install.ask"])


class BuildTest(unittest.TestCase):
    def test_web_166_missing_build_needs_a_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(launcher.needs_build(clone(tmp) / "web" / "frontend"))

    def test_web_166_a_source_newer_than_the_build_needs_a_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            frontend = clone(tmp) / "web" / "frontend"
            built = frontend / "dist" / "index.html"
            built.parent.mkdir()
            built.write_text("<html>", encoding="utf-8")
            # explicit times, not the order of the writes: a coarse file clock can give the build and a source the
            # same time
            build_time = time.time() - 1000
            for f in frontend.rglob("*"):
                if f.is_file():
                    t = build_time if f == built else build_time - 100
                    os.utime(f, (t, t))
            self.assertFalse(launcher.needs_build(frontend))
            os.utime(frontend / "src" / "main.tsx", (build_time + 100, build_time + 100))
            self.assertTrue(launcher.needs_build(frontend))


class FakeAnswer(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class PortTest(unittest.TestCase):
    def test_web_167_the_port_is_free_ours_or_another_programs(self):
        def refused(url, timeout):
            raise urllib.error.URLError("refused")
        self.assertEqual(launcher.port_state(opener=refused), "free")
        ours = lambda url, timeout: FakeAnswer(json.dumps({"schema_version": 1, "runs": []}).encode())
        self.assertEqual(launcher.port_state(opener=ours), "ours")
        other = lambda url, timeout: FakeAnswer(b"<html>hello</html>")
        self.assertEqual(launcher.port_state(opener=other), "other")

    def test_web_168_the_server_listens_on_127_0_0_1_only(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(launcher, "node_problem", return_value=None), \
                mock.patch.object(launcher, "lms_problem", return_value=None), \
                mock.patch.object(launcher, "needs_install", return_value=False), \
                mock.patch.object(launcher, "needs_build", return_value=False), \
                mock.patch.object(launcher, "port_state", return_value="free"), \
                mock.patch.object(launcher, "wait_for_server", return_value=True), \
                mock.patch.object(launcher.webbrowser, "open") as browser, \
                mock.patch.object(launcher.subprocess, "Popen") as popen, redirect_stdout(io.StringIO()) as out:
            popen.return_value.wait.return_value = 0
            self.assertEqual(launcher.main([], root=Path(tmp)), 0)
        cmd = popen.call_args.args[0]
        self.assertEqual(cmd[1:], ["-m", "web.server", "--port", "8770"])  # web.server binds 127.0.0.1 only (IF-03)
        browser.assert_called_once_with("http://127.0.0.1:8770/")
        self.assertIn("do not close this window while a measurement runs", out.getvalue())  # WEB-169

    def test_web_167_a_second_start_with_the_server_running_only_opens_the_browser(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(launcher, "node_problem", return_value=None), \
                mock.patch.object(launcher, "lms_problem", return_value=None), \
                mock.patch.object(launcher, "needs_install", return_value=False), \
                mock.patch.object(launcher, "needs_build", return_value=False), \
                mock.patch.object(launcher, "port_state", return_value="ours"), \
                mock.patch.object(launcher.webbrowser, "open") as browser, \
                mock.patch.object(launcher.subprocess, "run") as run, \
                mock.patch.object(launcher.subprocess, "Popen") as popen, redirect_stdout(io.StringIO()):
            self.assertEqual(launcher.main([], root=Path(tmp)), 0)
        run.assert_not_called()
        popen.assert_not_called()
        browser.assert_called_once()

    def test_web_167_another_program_on_the_port_stops(self):
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(launcher, "node_problem", return_value=None), \
                mock.patch.object(launcher, "lms_problem", return_value=None), \
                mock.patch.object(launcher, "needs_install", return_value=False), \
                mock.patch.object(launcher, "needs_build", return_value=False), \
                mock.patch.object(launcher, "port_state", return_value="other"), \
                mock.patch.object(launcher.subprocess, "Popen") as popen, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(launcher.main([], root=Path(tmp)), 1)
        popen.assert_not_called()
        self.assertIn("Port 8770 is used by another program", out.getvalue())


class TextTest(unittest.TestCase):
    def test_web_170_every_message_in_english_and_hungarian(self):
        self.assertEqual(set(launcher.TEXT["en"]), set(launcher.TEXT["hu"]))
        for lang in ("en", "hu"):
            for key, text in launcher.TEXT[lang].items():
                self.assertTrue(text.strip(), f"{lang} {key}")


if __name__ == "__main__":
    unittest.main()
