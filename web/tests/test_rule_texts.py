"""WEB-91: the Hungarian rule texts of the interface (web/frontend/src/i18n/rules.hu.json) cover exactly the rules of
the core. The consumer checks the producer: a rule added, renamed or removed in the core fails this test (CI job `web`)
and points at the translation. The core is not imported (WEB-02): the constant table `RULES` is read from the source
of bench/core/failures.py as data, with `ast.literal_eval`, so no code of the core runs."""
import ast
import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CORE = REPO / "bench" / "core" / "failures.py"
HU = REPO / "web" / "frontend" / "src" / "i18n" / "rules.hu.json"


def core_rules(source: str) -> dict:
    """The literal `RULES = {...}` table of a module source; ValueError when it is missing or not a literal."""
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "RULES" for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError("no RULES table")


class RuleTextTest(unittest.TestCase):
    def test_reads_a_literal_table_and_refuses_anything_else(self):
        self.assertEqual(core_rules('X = 1\nRULES = {"a": "A " "b"}\n'), {"a": "A b"})
        with self.assertRaises(ValueError):
            core_rules("RULES = dict(a=1)\n")
        with self.assertRaises(ValueError):
            core_rules("OTHER = {}\n")

    def test_web_91_hungarian_rule_texts_match_the_rules_of_the_core(self):
        core = set(core_rules(CORE.read_text(encoding="utf-8")))
        hu = json.loads(HU.read_text(encoding="utf-8"))
        self.assertTrue(core, "the core has no rules")
        self.assertEqual(sorted(core - set(hu)), [], f"rules of the core without a Hungarian text in {HU.name}")
        self.assertEqual(sorted(set(hu) - core), [], f"Hungarian texts in {HU.name} for rules the core no longer has")
        self.assertEqual([k for k, v in hu.items() if not v.strip()], [], "empty Hungarian rule texts")

    def test_web_91_placeholders_match(self):
        hu = json.loads(HU.read_text(encoding="utf-8"))
        for rule, text in core_rules(CORE.read_text(encoding="utf-8")).items():
            if rule in hu:
                self.assertEqual("{n}" in text, "{n}" in hu[rule], rule)


if __name__ == "__main__":
    unittest.main()
