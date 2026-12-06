"""Starting a long run as a process detached from the server (architecture section 11.5; WEB-10, WEB-11, WEB-120).

The server starts `bench run`, `bench agent run`, `bench sequence` or `bench resume` with --json, writes its standard
output and standard error into files of their own below web/.runtime/starts/, and then reads the GPU lock
state/active.json every 0.25 s for at most 10 s (architecture section 11.1, decision 2: the lock is only read):

- a lock that was not there before the start, taken after it, names the run that was started: 202 with its id;
- when the process ends first, its document is the answer (a refusal, a living paused sweep asked to continue);
- otherwise 504: the process is left running, and the answer names its output files.

The lock is recognised by its time, not by its process id: on Windows the Python of a virtual environment starts the
interpreter as a child process of its own, so the id of the started process is not the id in the lock. For each run
id the starts are recorded in web/.runtime/runs/<run>.jsonl (WEB-120): a run can be started more than once (resume)."""
import json
import os
import secrets
import subprocess
import time
from pathlib import Path

from .bench_cli import REPO, SCHEMA_VERSION, BenchCli, CliResult, parse_document, server_error, to_http
from .routes import RUN_ID

RUNTIME = REPO / "web" / ".runtime"
WAIT_S = 10.0   # WEB-11
POLL_S = 0.25
# Windows creation flags: a process group and a console of its own (Ctrl+C in the server's console does not reach it),
# no window, and out of the job object of the server when the job allows it (a job closes all its processes with it)
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_NO_WINDOW = 0x08000000
CREATE_BREAKAWAY_FROM_JOB = 0x01000000


def new_start_id() -> str:
    """The name of the output files of one start: the time to the second and six random hex digits."""
    return time.strftime("%Y%m%d_%H%M%S") + "_" + secrets.token_hex(3)


class Spawner:
    def __init__(self, cli: BenchCli, state_dir: Path, runtime: Path = RUNTIME, wait_s: float = WAIT_S,
                 poll_s: float = POLL_S):
        self.cli = cli
        self.lock = state_dir / "active.json"
        self.runtime = runtime
        self.wait_s = wait_s
        self.poll_s = poll_s
        self._children: list[subprocess.Popen] = []  # kept, so that a running child is not reported as lost

    def start(self, args: list[str]) -> tuple[int, dict]:
        """Starts `bench <args> --json` detached and answers within wait_s seconds (WEB-11)."""
        start_id = new_start_id()
        starts = self.runtime / "starts"
        starts.mkdir(parents=True, exist_ok=True)
        out_path, err_path = starts / f"{start_id}.out", starts / f"{start_id}.err"
        before = self._read_lock()
        t0 = time.time()
        with out_path.open("wb") as out, err_path.open("wb") as err:
            proc = self._popen([*self.cli.command, *args, "--json"], out, err)
        self._children = [c for c in self._children if c.poll() is None] + [proc]
        deadline = t0 + self.wait_s
        while True:
            lock = self._read_lock()
            if lock and lock != before and float(lock.get("started") or 0) >= t0 - 1 \
                    and RUN_ID.fullmatch(str(lock.get("run", ""))):
                self._record(lock["run"], start_id, args)
                return 202, {"schema_version": SCHEMA_VERSION, "run": lock["run"], "kind": lock.get("kind"),
                             "start": start_id}
            code = proc.poll()
            if code is not None:
                result = CliResult(code, parse_document(_read(out_path)), _read(err_path))
                run = (result.document or {}).get("run")
                if isinstance(run, str) and RUN_ID.fullmatch(run):
                    self._record(run, start_id, args)
                return to_http(result, args, self.wait_s)
            if time.time() >= deadline:
                break
            time.sleep(self.poll_s)
        return 504, server_error(f"bench {' '.join(args)} was started, but no run took the GPU lock within "
                                 f"{self.wait_s:g} s; it may still be running; its output: web/.runtime/starts/"
                                 f"{start_id}.out and .err")

    def _popen(self, command: list[str], out, err) -> subprocess.Popen:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        kw = dict(cwd=self.cli.cwd, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=err, close_fds=True)
        if os.name != "nt":
            return subprocess.Popen(command, start_new_session=True, **kw)
        flags = CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
        try:
            return subprocess.Popen(command, creationflags=flags | CREATE_BREAKAWAY_FROM_JOB, **kw)
        except OSError:  # the job of the server does not allow a breakaway: start inside it
            return subprocess.Popen(command, creationflags=flags, **kw)

    def _read_lock(self) -> dict | None:
        try:
            value = json.loads(self.lock.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return value if isinstance(value, dict) else None

    def _record(self, run: str, start_id: str, args: list[str]) -> None:
        """WEB-120: one line per start of the run, naming its output files."""
        runs = self.runtime / "runs"
        runs.mkdir(parents=True, exist_ok=True)
        line = {"start": start_id, "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "argv": [*args, "--json"],
                "stdout": f"starts/{start_id}.out", "stderr": f"starts/{start_id}.err"}
        with (runs / f"{run}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")
