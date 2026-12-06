"""Offline tests of the self-describing command line (task 30, CL-01, CL-02, CL-04 to CL-09): the version, the help
of every command and option with its default, and the command tree of `bench commands`."""
import io
import json
import re
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bench  # noqa: E402
from bench.cli import main as cli  # noqa: E402
from bench.core import machine, progress  # noqa: E402

TOP_LEVEL = ["run", "status", "pause", "stop", "resume", "evaluate", "check", "export", "rules", "runs", "grids", "close", "sequence", "agent",
             "models", "commands"]


def call(argv):
    """Runs the command line; returns (exit code, standard output). argparse exits through SystemExit."""
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        try:
            code = cli.main(argv)
        except SystemExit as e:
            code = e.code
    progress.set_sink(None)
    return code, out.getvalue()


def flat(text):
    return " ".join(text.split())


def every_parser(name="bench", parser=None):
    """(command path, parser, description) of the whole tree, the root included."""
    parser = parser or cli.bench_parser()
    found = [(name, parser, parser.description)]
    for cmd, p, _ in cli.subcommands(parser):
        found += every_parser(f"{name} {cmd}", p)
    return found


class VersionTest(unittest.TestCase):
    def test_version_prints_the_program_version_and_exits_0(self):  # CL-01
        code, out = call(["--version"])
        self.assertEqual(code, 0)
        self.assertRegex(bench.__version__, r"^\d+\.\d+\.\d+$")
        self.assertIn(f"bench {bench.__version__}", out.splitlines())

    def test_version_prints_the_harness_version(self):  # CL-02
        with mock.patch.object(machine, "harness_version", return_value="9.8.7"):
            code, out = call(["--version"])
        self.assertEqual(code, 0)
        self.assertIn("harness 9.8.7", out.splitlines())

    def test_harness_version_is_read_from_the_harness(self):  # CL-02: the real source, not a copy
        self.assertIn(f"harness {machine.harness_version()}", call(["--version"])[1].splitlines())


class HelpTest(unittest.TestCase):
    def test_top_level_help_lists_every_command(self):  # CL-04
        code, out = call(["--help"])
        self.assertEqual(code, 0)
        listed = re.findall(r"^    (\S+)\s", out, re.M)
        self.assertEqual(listed, TOP_LEVEL)

    def test_the_tree_parser_has_the_commands_main_runs(self):  # CL-04: agent and models are parsed apart
        names = [n for n, _, _ in cli.subcommands(cli.bench_parser())]
        self.assertEqual(names, TOP_LEVEL)
        self.assertEqual([n for n, _, _ in cli.subcommands(cli.agent_parser())], ["run", "tasks", "report", "show"])
        self.assertEqual([n for n, _, _ in cli.subcommands(cli.models_parser())], ["refresh", "list"])

    def test_every_subcommand_has_a_one_line_description_in_its_parents_help(self):  # CL-05
        for name, parser, _ in every_parser():
            help_text = flat(parser.format_help())
            for cmd, _, text in cli.subcommands(parser):
                with self.subTest(command=f"{name} {cmd}"):
                    self.assertTrue(text and "\n" not in text)
                    self.assertIn(flat(text), help_text)

    def test_every_command_has_a_description(self):  # CL-05: also in its own help
        for name, parser, text in every_parser():
            with self.subTest(command=name):
                self.assertTrue(text and "\n" not in text)
                self.assertIn(flat(text), flat(parser.format_help()))

    def test_every_option_has_a_one_line_description(self):  # CL-06
        for name, parser, _ in every_parser():
            help_text = flat(parser.format_help())
            for action in parser._actions:
                if isinstance(action, cli.argparse._SubParsersAction):
                    continue
                with self.subTest(command=name, option=action.option_strings or action.dest):
                    self.assertTrue(action.help and "\n" not in action.help)
                    self.assertIn(flat(action.help), help_text)

    def test_every_default_is_shown(self):  # CL-07
        checked = 0
        for name, parser, _ in every_parser():
            help_text = flat(parser.format_help())
            for action in cli.options(parser):
                if action.default in (None, False, cli.argparse.SUPPRESS) and not getattr(action, "default_rule", None):
                    continue
                with self.subTest(command=name, option=action.option_strings):
                    self.assertIn(flat(f"(default: {cli.default_text(action)})"), help_text)
                    checked += 1
        self.assertGreater(checked, 20)

    def test_defaults_computed_at_run_time_show_their_rule(self):  # CL-07
        run_help = flat(call(["run", "--help"])[1])
        self.assertIn("(default: configs/quick.local.json if it exists, else configs/quick.json)", run_help)
        self.assertIn("(default: 2)", run_help)
        agent_help = flat({n: p for n, p, _ in cli.subcommands(cli.agent_parser())}["run"].format_help())
        self.assertIn("(default: tasks/examples.json in the program folder)", agent_help)
        self.assertNotIn(str(cli.agent.ROOT), agent_help)  # no machine-specific path


class CommandTreeTest(unittest.TestCase):
    def tree(self):
        code, out = call(["commands", "--json"])
        self.assertEqual(code, 0)
        return json.loads(out)  # fails on anything but one document

    def test_json_tree_has_the_version_and_schema_version(self):  # CL-08
        doc = self.tree()
        self.assertEqual(doc["schema_version"], cli.JSON_SCHEMA_VERSION)
        self.assertEqual(doc["version"], bench.__version__)
        self.assertEqual(doc["harness_version"], machine.harness_version())
        self.assertEqual([c["name"] for c in doc["commands"]], TOP_LEVEL)

    def test_every_option_has_description_type_default_and_required(self):  # CL-08
        def walk(node):
            yield node
            for child in node["commands"]:
                yield from walk(child)

        nodes = list(walk(self.tree()))
        self.assertIn("bench agent run", [n["path"] for n in nodes])
        self.assertIn("bench models list", [n["path"] for n in nodes])
        for node in nodes:
            self.assertTrue(node["description"], node["path"])
            for o in node["options"]:
                with self.subTest(command=node["path"], option=o["name"]):
                    self.assertTrue({"description", "type", "default", "default_rule", "required"} <= set(o))
                    self.assertTrue(o["description"])
        grid = next(o for o in nodes[1]["options"] if o["name"] == "--grid")
        self.assertEqual((grid["default"], grid["required"], grid["type"]), (None, False, "str"))
        self.assertIn("configs/quick.json", grid["default_rule"])
        close = next(n for n in nodes if n["path"] == "bench close")
        self.assertTrue(next(o for o in close["options"] if o["name"] == "run")["required"])

    def test_readable_tree_lists_every_command_and_option(self):  # CL-08
        code, out = call(["commands"])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[0], f"bench {bench.__version__} (harness {machine.harness_version()})")
        for name, parser, _ in every_parser():
            with self.subTest(command=name):
                self.assertIn(f"\n{name}  -  ", out)
                for action in cli.options(parser):
                    self.assertIn(action.option_strings[-1] if action.option_strings else action.dest, out)

    def test_tree_is_read_from_the_parser(self):  # CL-09
        tree = cli.command_tree()
        nodes = {}

        def walk(node):
            nodes[node["path"]] = node
            for child in node["commands"]:
                walk(child)

        walk(tree)
        for name, parser, _ in every_parser():
            with self.subTest(command=name):
                self.assertEqual([o["flags"] for o in nodes[name]["options"]],
                                 [a.option_strings for a in cli.options(parser)])
                self.assertEqual([c["name"] for c in nodes[name]["commands"]],
                                 [n for n, _, _ in cli.subcommands(parser)])
        self.assertEqual(len(nodes), len(every_parser()))

    def test_a_change_of_the_parser_shows_in_the_tree(self):  # CL-09: no separate list to keep in step
        parser = cli.bench_parser()
        run = dict((n, p) for n, p, _ in cli.subcommands(parser))["run"]
        run.add_argument("--probe", type=int, default=7, help="a probe option")
        node = next(c for c in cli.command_tree(parser)["commands"] if c["name"] == "run")
        probe = next(o for o in node["options"] if o["name"] == "--probe")
        self.assertEqual((probe["type"], probe["default"], probe["description"]), ("int", 7, "a probe option"))


if __name__ == "__main__":
    unittest.main()
