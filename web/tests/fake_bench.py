"""A fake `bench` command line for the web tests (WEB-52): answers from the recorded documents in web/fixtures/.

    python web/tests/fake_bench.py [--fixtures DIR] <bench arguments ...>

A fixture is a JSON file {"argv": [...], "exit": n, "stdout": {...} | null, "stderr": "...", "sleep": seconds,
"lock": {"run": ..., "kind": ...}}; the fake prints the fixture whose argv equals its arguments. Without one it exits
with code 2 and no document, as an argument error of the real parser would. With "lock" it plays a run that holds the
GPU lock (WEB-11): it writes state/active.json of the folder named by BENCH_WEB_STATE, sleeps, and removes the lock
before it prints. Standard library only; it needs no GPU and no LM Studio."""
import json
import os
import sys
import time
from pathlib import Path

DEFAULT = Path(__file__).resolve().parents[1] / "fixtures"


def main(argv: list[str]) -> int:
    folder = DEFAULT
    if argv[:1] == ["--fixtures"]:
        folder, argv = Path(argv[1]), argv[2:]
    for path in sorted(folder.glob("*.json")):
        fixture = json.loads(path.read_text(encoding="utf-8"))
        if fixture.get("argv") == argv:
            lock = None
            if fixture.get("lock") and os.environ.get("BENCH_WEB_STATE"):
                lock = Path(os.environ["BENCH_WEB_STATE"]) / "active.json"
                lock.parent.mkdir(parents=True, exist_ok=True)
                lock.write_text(json.dumps({"schema_version": 1, **fixture["lock"], "pid": os.getpid(),
                                            "started": time.time()}), encoding="utf-8")
            time.sleep(fixture.get("sleep", 0))
            if lock is not None:
                lock.unlink(missing_ok=True)
            if fixture.get("stdout") is not None:
                sys.stdout.write(json.dumps(fixture["stdout"], ensure_ascii=False, indent=1) + "\n")
            sys.stderr.write(fixture.get("stderr", ""))
            return int(fixture.get("exit", 0))
    sys.stderr.write(f"fake bench: no fixture for {' '.join(argv)}\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
