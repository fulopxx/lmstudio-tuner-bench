"""Records the documents of the fake command line (WEB-52) from the real one (WEB-53).

    python -m web.tests.record_fixtures           # writes the recorded fixtures of web/fixtures/
    python -m web.tests.record_fixtures --check   # exit code 1 if one of them differs from the real answer

The core finds its folders (state/, results/, configs/, tasks/, harness/) next to its own code and has no option for
another place. So the script copies the code of the repository as git tracks it into a temporary folder, puts the
prepared state of web/fixtures/prepared/ next to it, and runs `python -m bench.cli <command> --json` there: the real
command line on a small, fixed state that is the same on every machine and in CI. Nothing is imported from the core
(WEB-02).

A fixture that cannot come from the prepared state (it needs the GPU of the machine, an installed package or an answer
the real command line never gives) is listed in HAND_WRITTEN with its reason; test_fixtures.py fails on a fixture that
is neither recorded nor listed there. Standard library only."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "web" / "fixtures"
PREPARED = FIXTURES / "prepared"
# the parts of the repository the command line reads (tracked files only: no local tags, no node_modules)
CODE = ("bench", "configs", "tasks", "harness")

# Recorded: fixture file -> the arguments of `bench` (without --json, which every call gets)
RECORDED: dict[str, list[str]] = {
    "grids.json": ["grids"],
    "models.json": ["models", "list"],
    "models_where.json": ["models", "list", "--where", "tool_use,!vision"],
    "rules.json": ["rules"],
    "runs.json": ["runs"],
    "status.json": ["status"],
    "status_jobs.json": ["status", "--jobs"],
    "status_run.json": ["status", "--run", "20261203_065828"],
    "status_unknown.json": ["status", "--run", "19990101_000000"],
    "task_sets.json": ["agent", "tasks"],
    # step F: refusals of the core (WEB-126, WEB-130, WEB-135); the successful plans need LM Studio or Node.js
    "plan_sequence_no_agent.json": ["sequence", "--dry-run", "--grid", "configs/quick.json", "--models", "qwen3-1.7b",
                                    "--agent-tasks", "tasks/m1.json"],
    # (pause_ok.json and stop_now_ok.json are the accepted requests: other arguments, so the fake can tell them apart)
    "pause_no_run.json": ["pause", "--source", "web", "--now"],
    "stop_no_run.json": ["stop", "--source", "web"],
    "resume_unknown.json": ["resume", "--source", "web", "--run", "19990101_000000"],
    "close_done.json": ["close", "20261203_065828"],
}

# Hand-written: fixture file -> why it is not recorded (English, as the code)
HAND_WRITTEN: dict[str, str] = {
    "agent_report_failed.json": "a failed step of `bench agent report` (exit code 3); the prepared runs report without one",
    "agent_show_nested_error.json": "an attempt with a nested `error` field (WEB-05); no prepared attempt has one",
    "check_not_ready.json": "`bench check` reads the GPU and LM Studio of the machine, so its answer differs per machine",
    "evaluate_argument_error.json": "an argument error without a JSON document (WEB-07), which the real parser gives on "
                                    "stderr in a form that changes with Python",
    "export_formats.json": "depends on whether XlsxWriter is installed where it runs",
    "models_slow.json": "an answer delayed by 5 s for the time limit of the interface; the real command answers at once",
    # step F (2026-12-06)
    "plan_sweep.json": "`bench run --dry-run` reads the model list of LM Studio (`lms ls`); taken from the development "
                       "machine",
    "plan_agent.json": "`bench agent run --dry-run` needs Node.js for the harness; taken from the development machine",
    "plan_sequence.json": "both of the above; taken from the development machine",
    "start_sweep.json": "a run that takes the GPU lock (WEB-11); a real run needs the GPU",
    "start_agent.json": "as start_sweep.json, for an agent run",
    "start_sequence.json": "as start_sweep.json, for a sequence",
    "start_refused.json": "a start refused because another run holds the lock; the prepared state has no active run",
    "start_silent.json": "a start that neither takes the lock nor ends within the waiting time; the real command does "
                         "not behave so",
    "resume_paused.json": "a living paused sweep asked to continue; the prepared state has no living run",
    "pause_ok.json": "a pause accepted by a living sweep; the prepared state has no living run",
    "stop_now_ok.json": "a stop accepted by a living sweep; the prepared state has no living run",
    "close_stopped.json": "the close of a stopped run; the prepared state has no stopped run",
    "models_refresh.json": "`bench models refresh` reads the model list of LM Studio, which differs per machine",
}


def tracked_files(folders=CODE) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z", "--", *folders], cwd=REPO, capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def prepare(root: Path) -> None:
    """The temporary repository: the tracked code and the prepared state, every text file with the line ends git
    stores (LF). A checkout may convert them to CRLF (core.autocrlf on Windows, as in CI), and the core hashes some
    files byte by byte, e.g. the task set hash of `bench agent tasks`: without this the answer would depend on the
    checkout."""
    for rel in tracked_files():
        _copy(REPO / rel, root / rel)
    for path in PREPARED.rglob("*"):
        if path.is_file():
            _copy(path, root / path.relative_to(PREPARED))


def _copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    data = source.read_bytes()
    if b"\0" not in data:  # a text file
        data = data.replace(b"\r\n", b"\n")
    target.write_bytes(data)


def run(root: Path, args: list[str]) -> dict:
    """One call of the real command line in the temporary repository, as a fixture."""
    env = {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "SYSTEMROOT": _systemroot(), "PATH": ""}
    p = subprocess.run([sys.executable, "-E", "-s", "-m", "bench.cli", *args, "--json"], cwd=root, env=env,
                       capture_output=True, text=True, encoding="utf-8", timeout=120)
    text = p.stdout.strip().lstrip("﻿")
    doc = relative(json.loads(text), root) if text else None
    fixture = {"argv": [*args, "--json"], "exit": p.returncode, "stdout": doc}
    if doc is None:
        fixture["stderr"] = p.stderr
    return fixture


def relative(value, root: Path):
    """Every text that starts with the temporary folder, as a path relative to it with "/" (some commands, such as
    `bench agent tasks`, give absolute paths): the only change made to an answer, so that a fixture does not depend
    on the machine or the temporary folder that recorded it."""
    if isinstance(value, dict):
        return {k: relative(v, root) for k, v in value.items()}
    if isinstance(value, list):
        return [relative(v, root) for v in value]
    if isinstance(value, str):
        for prefix in (str(root), root.as_posix()):
            if value == prefix:
                return "."
            if value.startswith(prefix + "\\") or value.startswith(prefix + "/"):
                return value[len(prefix) + 1:].replace("\\", "/")
    return value


def _systemroot() -> str:
    import os
    return os.environ.get("SYSTEMROOT", "")


def record_all() -> dict[str, dict]:
    with tempfile.TemporaryDirectory(prefix="bench-fixtures-") as tmp:
        # resolved: the temporary folder may be given by a short (8.3) name, e.g. C:\Users\RUNNER~1 in CI, while the
        # core prints the long one
        root = Path(tmp).resolve()
        prepare(root)
        return {name: run(root, args) for name, args in RECORDED.items()}


def dump(fixture: dict) -> str:
    return json.dumps(fixture, indent=1, ensure_ascii=False) + "\n"


def differences() -> list[str]:
    """The recorded fixtures whose file differs from the real answer."""
    out = []
    for name, fixture in record_all().items():
        path = FIXTURES / name
        stored = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
        if stored != fixture:
            out.append(name)
    return out


def main(argv: list[str]) -> int:
    if argv == ["--check"]:
        diff = differences()
        for name in diff:
            print(f"differs from the real command line: web/fixtures/{name} (run python -m web.tests.record_fixtures)")
        return 1 if diff else 0
    if argv:
        print(__doc__)
        return 2
    for name, fixture in record_all().items():
        (FIXTURES / name).write_text(dump(fixture), encoding="utf-8")
        print(f"written: web/fixtures/{name} (exit {fixture['exit']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
