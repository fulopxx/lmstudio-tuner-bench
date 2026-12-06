"""Parity of the server with the command line: no import of the core (WEB-02), one route table (WEB-03), every route
names an existing command (WEB-04) and only options of that command (WEB-54). Standard library only: it reads the
real command tree with `bench commands --json`."""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

from web.server.routes import ROUTES

REPO = Path(__file__).resolve().parents[2]
WEB = REPO / "web"
SKIP_DIRS = {"node_modules", ".venv", "dist", "__pycache__"}


def command_tree() -> dict:
    out = subprocess.run([sys.executable, "-m", "bench.cli", "commands", "--json"], cwd=REPO, capture_output=True,
                         text=True, encoding="utf-8", check=True).stdout
    return json.loads(out)


def commands_by_path(tree: dict) -> dict[tuple[str, ...], dict]:
    found = {}

    def walk(node, prefix):
        for c in node.get("commands", []):
            path = (*prefix, c["name"])
            found[path] = c
            walk(c, path)
    walk(tree, ())
    return found


class ImportTest(unittest.TestCase):
    def test_web_02_no_module_in_web_imports_the_core_or_the_cli(self):
        pattern = re.compile(r"^\s*(from|import)\s+bench(\.|\s|$)", re.M)
        offenders = []
        for path in WEB.rglob("*.py"):
            if SKIP_DIRS & set(path.relative_to(WEB).parts):
                continue
            if pattern.search(path.read_text(encoding="utf-8")):
                offenders.append(str(path.relative_to(REPO)))
        self.assertEqual(offenders, [], "web/ must reach the core only through the command line")


class RouteTableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.commands = commands_by_path(command_tree())

    def test_web_03_routes_are_unique(self):
        keys = [(r.method, r.path) for r in ROUTES]
        self.assertEqual(len(keys), len(set(keys)))

    def test_web_04_every_command_exists(self):
        for r in ROUTES:
            if r.command is None:
                continue
            with self.subTest(route=r.path):
                self.assertIn(r.command, self.commands, f"{r.path}: no command bench {' '.join(r.command)}")

    def test_web_54_every_option_exists_for_its_command(self):
        for r in ROUTES:
            if r.command is None:
                continue
            options = self.commands[r.command]["options"]
            flags = {f for o in options if not o["positional"] for f in o["flags"]}
            positional = [o["name"] for o in options if o["positional"]]
            used_positional = [p.name for p in r.params if p.flag is None]
            fixed_flags = [f for f in r.fixed if f.startswith("-")]  # "web" of "--source web" is a value
            for flag in [p.flag for p in r.params if p.flag is not None] + fixed_flags:
                with self.subTest(route=r.path, option=flag):
                    self.assertIn(flag, flags)
            with self.subTest(route=r.path, positional=used_positional):
                self.assertEqual(used_positional, positional[:len(used_positional)],
                                 "positional arguments in the order of the command")

    def test_direct_reads_are_only_the_agreed_ones(self):
        # architecture section 11.1, decision 2: the log of a run (WEB-08), the files of an export (WEB-103); the lock
        # comes with the starts of step F
        self.assertEqual([r.name for r in ROUTES if r.command is None], ["log", "download"])

    def test_no_route_passes_json_or_scripted(self):
        # --json is added by the adapter; a scripted agent run is not offered (WEB-12)
        flags = {p.flag for r in ROUTES for p in r.params} | {f for r in ROUTES for f in r.fixed}
        self.assertNotIn("--json", flags)
        self.assertNotIn("--scripted", flags)


if __name__ == "__main__":
    unittest.main()
