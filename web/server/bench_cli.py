"""The only way from the server to the core (WEB-01): run `bench <command> --json` as a separate process and turn its
document and exit code into an HTTP answer (architecture section 11.7; WEB-05 to WEB-07)."""
import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = 1
CREATE_NO_WINDOW = 0x08000000  # Windows: no console window for the child process
ENV_CLI = "BENCH_WEB_CLI"  # JSON list that replaces the command line, e.g. the fake of the tests (WEB-52)


def default_command() -> list[str]:
    """`python -m bench.cli`, or the command named by the environment variable BENCH_WEB_CLI."""
    given = os.environ.get(ENV_CLI)
    if given:
        command = json.loads(given)
        if not (isinstance(command, list) and command and all(isinstance(x, str) for x in command)):
            raise ValueError(f"{ENV_CLI} must be a JSON list of strings")
        return command
    return [sys.executable, "-m", "bench.cli"]


@dataclass(frozen=True)
class CliResult:
    code: int | None          # exit code; None when the time limit ended the process
    document: dict | None     # the JSON document on standard output, None if there is none
    stderr: str


def server_error(message: str) -> dict:
    """An error document of the server itself, in the shape of the error documents of the command line."""
    return {"schema_version": SCHEMA_VERSION, "error": {"message": message, "code": None, "origin": "server"}}


class BenchCli:
    def __init__(self, command: list[str] | None = None, cwd: Path = REPO):
        self.command = command or default_command()
        self.cwd = cwd

    def run(self, args: list[str], timeout_s: float) -> CliResult:
        """Runs one command with --json and waits for it, at most timeout_s seconds."""
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        flags = CREATE_NO_WINDOW if os.name == "nt" else 0
        try:
            p = subprocess.run([*self.command, *args, "--json"], cwd=self.cwd, env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=timeout_s,
                               creationflags=flags, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired as e:
            return CliResult(None, None, (e.stderr or "") if isinstance(e.stderr, str) else "")
        return CliResult(p.returncode, parse_document(p.stdout), p.stderr)


def parse_document(stdout: str) -> dict | None:
    """The one JSON document a command prints with --json, or None."""
    text = stdout.strip()
    if not text:
        return None
    try:
        doc = json.loads(text)
    except json.JSONDecodeError:
        return None
    return doc if isinstance(doc, dict) else None


def to_http(result: CliResult, args: list[str], timeout_s: float) -> tuple[int, dict]:
    """HTTP status and body for a finished command (architecture section 11.7). Only a top-level `error` field makes
    a document an error document; a nested one, as in result rows, does not (WEB-05, WEB-06)."""
    command = "bench " + " ".join(args)
    if result.code is None:
        return 504, server_error(f"{command} gave no answer within {timeout_s:g} s")
    doc = result.document
    if doc is not None and "error" in doc:
        if result.code != 0:
            return 409, doc  # a refusal of the core (2) or a failed step of `bench agent` (3)
        return 500, server_error(f"{command} exited with code 0 but printed an error document")
    if doc is not None:
        return 200, doc  # code 0, or a result document with another code (check not ready, an aborted run)
    detail = result.stderr.strip()[-2000:] or "no output"
    return 500, server_error(f"{command} exited with code {result.code} without a JSON document: {detail}")
