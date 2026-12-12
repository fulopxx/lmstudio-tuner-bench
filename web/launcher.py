"""Start the web interface from a clone: start_web.cmd [--yes] [--lang en|hu] [--no-browser]

Checks the prerequisites and installs none of them (Python, Node.js 24 or newer, the `lms` of LM Studio); on the first
start it lists the packages it will install into the project's own folders and asks (--yes does not ask); it builds the
interface when its build is missing or older than its sources; then it starts the server on 127.0.0.1 and opens the
browser. A second start installs and builds nothing. Standard library only (WEB-161 to WEB-171)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 8770
TESTED_PYTHON = (3, 15)        # the version web/server/requirements.txt is resolved for (CI uses 3.15.2)
MIN_NODE = 24                  # engines of harness/package.json and web/frontend/package.json
STAMP = ".bench-installed"     # inside the ignored folder it describes, so a clone stays clean
WAIT_S = 60.0

TEXT = {
    "en": {
        "missing.python": "Python {want} is needed (found {found}). Install it from https://www.python.org/ and start again.",
        "warn.python": "Note: tested with Python {want}; this is Python {found}. The server packages may not install.",
        "missing.node": "Node.js {want} or newer is needed (found: {found}). Install it from https://nodejs.org/ and start again.",
        "missing.lms": "The lms command of LM Studio does not answer ({detail}). Install LM Studio, start it once, and start again.",
        "install.list": "These are missing or differ from the pinned versions; they are installed into the project folder only (nothing system-wide):",
        "install.venv": "  - web\\.venv: a Python environment with web\\server\\requirements.txt",
        "install.harness": "  - harness\\node_modules: npm ci --ignore-scripts",
        "install.frontend": "  - web\\frontend\\node_modules: npm ci --ignore-scripts",
        "install.ask": "Install them now? [Y/n] ",
        "install.no": "Nothing installed. Start again when you want to install them.",
        "install.failed": "This step failed: {cmd}",
        "build": "Building the interface (web\\frontend\\dist)...",
        "port.ours": "The server already runs on http://127.0.0.1:{port}; opening the browser.",
        "port.other": "Port {port} is used by another program. Stop it and start again.",
        "server.start": "Starting the server on http://127.0.0.1:{port} ...",
        "server.late": "The server did not answer within {s} s; see the messages above.",
        "server.open": "The interface is open on http://127.0.0.1:{port}.",
        "server.window": "Closing this window stops the server. A measurement started from the web may stop with it: do not close this window while a measurement runs. Ctrl+C stops the server.",
    },
    "hu": {
        "missing.python": "Python {want} kell (talált: {found}). Telepítsd a https://www.python.org/ oldalról, és indítsd újra.",
        "warn.python": "Megjegyzés: Python {want} verzióval teszteltük; ez Python {found}. A szerver csomagjai lehet, hogy nem települnek.",
        "missing.node": "Node.js {want} vagy újabb kell (talált: {found}). Telepítsd a https://nodejs.org/ oldalról, és indítsd újra.",
        "missing.lms": "Az LM Studio lms parancsa nem válaszol ({detail}). Telepítsd az LM Studiót, indítsd el egyszer, és indítsd újra.",
        "install.list": "Ezek hiányoznak, vagy eltérnek a rögzített verzióktól; csak a projektmappába települnek (semmi rendszerszintű):",
        "install.venv": "  - web\\.venv: Python-környezet a web\\server\\requirements.txt csomagjaival",
        "install.harness": "  - harness\\node_modules: npm ci --ignore-scripts",
        "install.frontend": "  - web\\frontend\\node_modules: npm ci --ignore-scripts",
        "install.ask": "Telepítsem most? [I/n] ",
        "install.no": "Nem telepítettem semmit. Indítsd újra, ha telepíteni szeretnéd.",
        "install.failed": "Ez a lépés nem sikerült: {cmd}",
        "build": "A felület buildelése (web\\frontend\\dist)...",
        "port.ours": "A szerver már fut a http://127.0.0.1:{port} címen; megnyitom a böngészőt.",
        "port.other": "A {port}-es portot egy másik program használja. Állítsd le, és indítsd újra.",
        "server.start": "A szerver indul a http://127.0.0.1:{port} címen...",
        "server.late": "A szerver {s} s alatt nem válaszolt; lásd a fenti üzeneteket.",
        "server.open": "A felület megnyílt: http://127.0.0.1:{port}.",
        "server.window": "Az ablak bezárása leállítja a szervert. A webről indított mérés is leállhat vele: mérés közben ne zárd be ezt az ablakot. A Ctrl+C leállítja a szervert.",
    },
}
YES = {"en": ("", "y", "yes"), "hu": ("", "i", "igen", "y", "yes")}  # Enter installs (WEB-163)


def say(lang: str, key: str, **kw) -> str:
    return TEXT[lang][key].format(**kw)


# ---- prerequisites (WEB-162, WEB-163)
def parse_node_version(text: str) -> tuple[int, ...] | None:
    """`node --version` prints for example "v24.1.0"."""
    t = text.strip().lstrip("v")
    try:
        return tuple(int(p) for p in t.split("."))
    except ValueError:
        return None


def python_note(version: tuple[int, ...] = tuple(sys.version_info[:2])) -> str | None:
    """No hard minimum: a warning when the running Python is not the tested minor version."""
    return None if tuple(version[:2]) == TESTED_PYTHON else "warn.python"


def node_problem(which=shutil.which, run=subprocess.run) -> str | None:
    """The found version as text when Node.js is missing or too old, otherwise None."""
    node = which("node")
    if not node:
        return "-"
    try:
        out = run([node, "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return "-"
    v = parse_node_version(out)
    return None if v and v[0] >= MIN_NODE else (out.strip() or "-")


def lms_problem(root: Path, run=subprocess.run) -> str | None:
    """None when the core finds `lms` and it answers; otherwise the core's own words. Asked through the command line
    (`bench check --json`, its "lms" finding), as everything in web/ (WEB-02); the other findings of the check (VRAM,
    harness, an active run) are not prerequisites of the launcher."""
    env = dict(os.environ, PYTHONPATH=str(root) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    try:
        out = run([sys.executable, "-m", "bench.cli", "check", "--json"], cwd=root, env=env, capture_output=True,
                  text=True, encoding="utf-8", timeout=120).stdout
        doc = json.loads(out)
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        return f"bench check: {e}"
    lms = next((f for f in doc.get("findings", []) if f.get("check") == "lms"), None)
    if lms is None:
        return "bench check: no lms finding"
    return None if lms.get("level") == "ok" else str(lms.get("detail") or lms.get("level"))


# ---- install (WEB-164, WEB-165, WEB-167)
def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parts(root: Path) -> list[dict]:
    """The three installs: the folder, its pinned file and the stamp that records the pinned file's hash."""
    venv = root / "web" / ".venv"
    return [
        {"key": "install.venv", "folder": venv, "pinned": root / "web" / "server" / "requirements.txt",
         "stamp": venv / STAMP},
        {"key": "install.harness", "folder": root / "harness" / "node_modules",
         "pinned": root / "harness" / "package-lock.json", "stamp": root / "harness" / "node_modules" / STAMP},
        {"key": "install.frontend", "folder": root / "web" / "frontend" / "node_modules",
         "pinned": root / "web" / "frontend" / "package-lock.json",
         "stamp": root / "web" / "frontend" / "node_modules" / STAMP},
    ]


def needs_install(part: dict) -> bool:
    stamp = part["stamp"]
    return not stamp.is_file() or stamp.read_text(encoding="utf-8").strip() != file_hash(part["pinned"])


def venv_python(root: Path) -> Path:
    return root / "web" / ".venv" / "Scripts" / "python.exe"


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def pinned_requirements(path: Path) -> dict[str, str]:
    """`name==version` lines of a requirements file; comments and environment markers left out."""
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].split(";", 1)[0].strip()
        if "==" in line:
            name, version = line.split("==", 1)
            pins[_norm(name.split("[", 1)[0])] = version.strip()
    return pins


def npm_matches(part: dict) -> bool | None:
    """An install made without the launcher matches when npm's own record of node_modules (.package-lock.json) has
    every package of the lock file with its version; a package marked optional may be missing (another platform).
    None when there is no record to compare with."""
    record = part["folder"] / ".package-lock.json"
    if not record.is_file():
        return None
    try:
        have = json.loads(record.read_text(encoding="utf-8")).get("packages", {})
        want = json.loads(part["pinned"].read_text(encoding="utf-8")).get("packages", {})
    except ValueError:
        return None
    for path, meta in want.items():
        if not path.startswith("node_modules/"):
            continue
        got = have.get(path)
        if got is None:
            if not meta.get("optional"):
                return False
        elif got.get("version") != meta.get("version"):
            return False
    return True


VENV_LIST = ("import importlib.metadata as m, json; "
             "print(json.dumps({d.metadata['Name']: d.version for d in m.distributions()}))")


def venv_matches(part: dict, root: Path, run=subprocess.run) -> bool | None:
    """The packages of web\\.venv against the pinned versions; None when the environment cannot be asked."""
    py = venv_python(root)
    if not py.is_file():
        return None
    try:
        out = run([str(py), "-c", VENV_LIST], capture_output=True, text=True, timeout=120).stdout
        have = {_norm(k): v for k, v in json.loads(out).items()}
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return all(have.get(name) == version for name, version in pinned_requirements(part["pinned"]).items())


def installed_matches(part: dict, root: Path, run=subprocess.run) -> bool | None:
    """WEB-171: an existing install that matches the pinned file counts as installed."""
    return venv_matches(part, root, run) if part["key"] == "install.venv" else npm_matches(part)


def install_commands(part: dict, root: Path, npm: str) -> list[tuple[list[str], Path]]:
    if part["key"] == "install.venv":
        return [([sys.executable, "-m", "venv", str(part["folder"])], root),
                ([str(venv_python(root)), "-m", "pip", "install", "-r", str(part["pinned"])], root)]
    return [([npm, "ci", "--ignore-scripts"], part["folder"].parent)]


# ---- build (WEB-166)
BUILD_INPUTS = ("src", "public", "index.html", "package-lock.json", "package.json", "vite.config.ts", "tsconfig.json")


def needs_build(frontend: Path) -> bool:
    """When dist/index.html is missing or older than any source of the interface."""
    built = frontend / "dist" / "index.html"
    if not built.is_file():
        return True
    stamp = built.stat().st_mtime
    for name in BUILD_INPUTS:
        p = frontend / name
        files = [p] if p.is_file() else (f for f in p.rglob("*") if f.is_file()) if p.is_dir() else []
        if any(f.stat().st_mtime > stamp for f in files):
            return True
    return False


# ---- server (WEB-168, WEB-169)
def port_state(port: int = PORT, opener=urllib.request.urlopen) -> str:
    """"free", "ours" (our server answers with a JSON document) or "other"."""
    try:
        with opener(f"http://127.0.0.1:{port}/api/v1/runs", timeout=2) as r:
            doc = json.loads(r.read().decode("utf-8"))
        return "ours" if isinstance(doc, dict) and "schema_version" in doc else "other"
    except urllib.error.HTTPError:
        return "other"
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
        return "free"
    except ValueError:
        return "other"


def wait_for_server(port: int, proc, wait_s: float = WAIT_S, state=port_state) -> bool:
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        if proc.poll() is not None:
            return False
        if state(port) == "ours":
            return True
        time.sleep(0.5)
    return False


def run_step(cmd: list[str], cwd: Path, lang: str) -> bool:
    if subprocess.run(cmd, cwd=cwd).returncode != 0:
        print(say(lang, "install.failed", cmd=" ".join(cmd)))
        return False
    return True


def main(argv=None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(prog="start_web.cmd", description=__doc__.splitlines()[0])
    ap.add_argument("--yes", action="store_true", help="install without asking")
    ap.add_argument("--lang", choices=("en", "hu"), default="en", help="language of the messages (default en)")
    ap.add_argument("--no-browser", action="store_true", help="start the server without opening the browser")
    a = ap.parse_args(argv)
    lang = a.lang
    want_py = ".".join(map(str, TESTED_PYTHON))

    note = python_note()
    if note:
        print(say(lang, note, want=want_py, found=".".join(map(str, sys.version_info[:3]))))
    found = node_problem()
    if found:
        print(say(lang, "missing.node", want=MIN_NODE, found=found))
        return 1
    problem = lms_problem(root)
    if problem:
        print(say(lang, "missing.lms", detail=problem))
        return 1

    todo = []
    for p in parts(root):
        if not needs_install(p):
            continue
        if installed_matches(p, root):  # installed before the launcher, the same versions: only record it
            p["stamp"].write_text(file_hash(p["pinned"]), encoding="utf-8")
        else:
            todo.append(p)
    if todo:
        print(say(lang, "install.list"))
        for p in todo:
            print(say(lang, p["key"]))
        if not a.yes and input(say(lang, "install.ask")).strip().lower() not in YES[lang]:
            print(say(lang, "install.no"))
            return 1
        npm = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
        for p in todo:
            for cmd, cwd in install_commands(p, root, npm):
                if not run_step(cmd, cwd, lang):
                    return 1
            p["stamp"].write_text(file_hash(p["pinned"]), encoding="utf-8")

    frontend = root / "web" / "frontend"
    if needs_build(frontend):
        print(say(lang, "build"))
        npm = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
        if not run_step([npm, "run", "build"], frontend, lang):
            return 1

    state = port_state(PORT)
    if state == "ours":
        print(say(lang, "port.ours", port=PORT))
        if not a.no_browser:
            webbrowser.open(f"http://127.0.0.1:{PORT}/")
        return 0
    if state == "other":
        print(say(lang, "port.other", port=PORT))
        return 1

    print(say(lang, "server.start", port=PORT))
    env = dict(os.environ, PYTHONPATH=str(root) + os.pathsep + os.environ.get("PYTHONPATH", ""))
    proc = subprocess.Popen([str(venv_python(root)), "-m", "web.server", "--port", str(PORT)], cwd=root, env=env)
    try:
        if not wait_for_server(PORT, proc):
            print(say(lang, "server.late", s=int(WAIT_S)))
            proc.terminate()
            return 1
        print(say(lang, "server.open", port=PORT))
        print(say(lang, "server.window"))
        if not a.no_browser:
            webbrowser.open(f"http://127.0.0.1:{PORT}/")
        return proc.wait()
    except KeyboardInterrupt:  # Ctrl+C reaches the server in the same console too
        return proc.wait()


if __name__ == "__main__":
    sys.exit(main())
