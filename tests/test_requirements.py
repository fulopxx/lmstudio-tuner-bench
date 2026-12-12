"""The requirement traceability check (tools/check_requirements.py): every rule on small documents, and the documents
and tests of the repository. The small documents use the made-up prefix ZZ, which the check of the repository ignores.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_requirements as check_tool  # noqa: E402

HEADERS = {"en": "| ID | Requirement | Reason | Verification | State |",
           "hu": "| Azonosító | Követelmény | Indok | Ellenőrzés | Állapot |"}


def row(identifier, verification="test", state="✅", text="text"):
    return f"| {identifier} | {text} | reason | {verification} | {state} |"


class Rules(unittest.TestCase):
    def run_check(self, en, hu=None, tests="", base_text=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "docs").mkdir()
            (root / "tests").mkdir()
            for lang, rows in (("en", en), ("hu", en if hu is None else hu)):
                (root / check_tool.DOCS[lang]).write_text(
                    "\n".join([HEADERS[lang], "|---|---|---|---|---|", *rows]) + "\n", encoding="utf-8")
            (root / "tests" / "test_x.py").write_text(tests, encoding="utf-8")
            return check_tool.check(root, base_text)

    def assertFinding(self, findings, *words):
        self.assertEqual(len(findings), 1, findings)
        for word in words:
            self.assertIn(word, findings[0])

    def test_clean_documents(self):
        rows = [row("ZZ-01"), row("ZZ-02", "review"), row("ZZ-03", state="⚪")]
        self.assertEqual(self.run_check(rows, tests="# ZZ-01, encoded as UTF-8"), ([], []))

    def test_duplicate_identifier(self):  # TR-01
        errors, _ = self.run_check([row("ZZ-01", "review"), row("ZZ-01", "review")],
                                   hu=[row("ZZ-01", "review")])
        self.assertFinding(errors, "ZZ-01", "duplicate")

    def test_language_pair(self):  # TR-02
        errors, _ = self.run_check([row("ZZ-01", "review")], hu=[row("ZZ-01", "review", "⚪")])
        self.assertFinding(errors, "ZZ-01", "state differs")
        errors, _ = self.run_check([row("ZZ-01", "review")], hu=[])
        self.assertFinding(errors, "ZZ-01", "only in")

    def test_verification_words_are_english_in_both_languages(self):  # TR-04
        self.assertEqual(self.run_check([row("ZZ-01", "test, live")], hu=[row("ZZ-01", "test, live")],
                                        tests="# ZZ-01"), ([], []))
        errors, _ = self.run_check([row("ZZ-01", "review")], hu=[row("ZZ-01", "átnézés")])
        self.assertTrue(any("unknown verification" in e for e in errors), errors)

    def test_broken_row(self):  # TR-03
        errors, _ = self.run_check([row("ZZ-01", text="en|hu")])
        self.assertEqual(len(errors), 2, errors)  # once per language
        self.assertIn("broken row", errors[0])

    def test_escaped_bar_is_not_a_cell_border(self):  # TR-03
        self.assertEqual(self.run_check([row("ZZ-01", "review", text=r"en\|hu")]), ([], []))

    def test_unknown_values(self):  # TR-04
        errors, _ = self.run_check([row("ZZ-01", "tets", "done")], hu=[row("ZZ-01", "tets", "done")])
        self.assertTrue(any("unknown verification" in e for e in errors), errors)
        self.assertTrue(any("unknown state" in e for e in errors), errors)

    def test_unknown_reference(self):  # TR-05
        errors, _ = self.run_check([row("ZZ-01")], tests="# ZZ-01 ZZ-07")
        self.assertFinding(errors, "ZZ-07", "test_x.py")

    def test_withdrawn_reference(self):  # TR-06
        rows = [row("ZZ-01", state="—", text="Withdrawn on 2026-01-01: replaced")]
        errors, _ = self.run_check(rows, tests="# ZZ-01")
        self.assertFinding(errors, "ZZ-01", "withdrawn")
        self.assertEqual(self.run_check(rows), ([], []))

    def test_missing_test(self):  # TR-07
        for state in ("✅", "🧪"):
            errors, _ = self.run_check([row("ZZ-01", "test, live", state)])
            self.assertFinding(errors, "ZZ-01", "no test names it")
        errors, warnings = self.run_check([row("ZZ-01", state="🟡")])
        self.assertEqual(errors, [])
        self.assertFinding(warnings, "ZZ-01")

    def test_the_name_of_a_test_is_a_link(self):  # TR-07
        self.assertEqual(self.run_check([row("ZZ-01")], tests="def test_zz_01_something(): pass"), ([], []))

    def test_the_harness_tests_count(self):  # TR-07
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("harness/agent/a.test.ts", "harness/node_modules/x/b.test.ts", "harness/agent/a.ts"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text("// ZZ-01", encoding="utf-8")
            self.assertEqual([p.name for p in check_tool.test_files(root)], ["a.test.ts"])

    def test_range_covers_the_numbers_inside_it(self):  # TR-07
        rows = [row("ZZ-01"), row("ZZ-02"), row("ZZ-03", state="—", text="Withdrawn on 2026-01-01"), row("ZZ-05")]
        self.assertEqual(self.run_check(rows, tests="# ZZ-01 to ZZ-05"), ([], []))

    def test_no_verification_column_is_a_warning(self):  # TR-07
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "docs").mkdir()
            for path in check_tool.DOCS.values():
                (Path(folder) / path).write_text("| ID | Requirement | State |\n|---|---|---|\n| ZZ-01 | t | ✅ |\n",
                                                 encoding="utf-8")
            errors, warnings = check_tool.check(Path(folder))
        self.assertEqual(errors, [])
        self.assertFinding(warnings, "no verification column")

    def test_removed_identifier(self):  # TR-08
        base = "\n".join([HEADERS["en"], "|---|---|---|---|---|", row("ZZ-01", "review"), row("ZZ-02", "review")])
        errors, _ = self.run_check([row("ZZ-01", "review")], base_text=base)
        self.assertFinding(errors, "ZZ-02", "gone")

    def test_next_identifier(self):  # TR-09
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "docs").mkdir()
            for path in check_tool.DOCS.values():
                (Path(folder) / path).write_text(f"{HEADERS['en']}\n|---|---|---|---|---|\n{row('ZZ-01')}\n"
                                                 f"{row('ZZ-09')}\n", encoding="utf-8")
            self.assertEqual(check_tool.next_identifier("ZZ", Path(folder)), "ZZ-10")
            self.assertEqual(check_tool.next_identifier("QQ", Path(folder)), "QQ-01")


class Repository(unittest.TestCase):
    def test_no_error(self):  # TR-11
        errors, _ = check_tool.check(ROOT)
        self.assertEqual(errors, [], "python tools/check_requirements.py lists them")

    def test_matrix_names_the_tests(self):  # TR-10
        line = next(x for x in check_tool.matrix(ROOT) if x.startswith("TR-10\t"))
        self.assertEqual(line.split("\t")[1:], ["test", "✅", "tests/test_requirements.py"])

    def test_version_of_the_design(self):  # TR-12
        for path, label in (("docs/traceability.md", "Design version:"), ("docs/traceability.hu.md", "Tervverzió:")):
            text = (ROOT / path).read_text(encoding="utf-8")
            self.assertEqual(re.search(rf"\*\*{label}\*\* (\S+)", text)[1], check_tool.VERSION, path)


if __name__ == "__main__":
    unittest.main()
