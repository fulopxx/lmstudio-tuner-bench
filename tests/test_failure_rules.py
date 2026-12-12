"""IF-62: the rule table of the failure taxonomy covers every rule a detector can name, and nothing else."""
import ast
import unittest
from pathlib import Path

from bench.core import failures

SOURCE = Path(failures.__file__)


def named_rules():
    """The rule ids written at the `_finding(...)` calls; an f-string id becomes its `{name}` template."""
    rules = set()
    for node in ast.walk(ast.parse(SOURCE.read_text(encoding="utf-8"))):
        if not (isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_finding"):
            continue
        if len(node.args) == 2 and all(isinstance(a, ast.Name) for a in node.args):  # the definition's own body
            continue
        rule = node.args[3]
        if isinstance(rule, ast.Constant):
            rules.add(rule.value)
        elif isinstance(rule, ast.JoinedStr):
            rules.add("".join(v.value if isinstance(v, ast.Constant) else "{" + ast.unparse(v.value) + "}"
                              for v in rule.values))
        else:
            raise AssertionError(f"line {node.lineno}: the rule id must be written out, not computed")
    return rules


class RuleTableTest(unittest.TestCase):
    def test_every_named_rule_has_a_description_and_no_description_is_unused(self):
        named = named_rules()
        self.assertGreater(len(named), 20)
        self.assertEqual(sorted(named - set(failures.RULES)), [], "rules without a description in RULES")
        self.assertEqual(sorted(set(failures.RULES) - named), [], "descriptions of rules no detector names")

    def test_descriptions_are_short_sentences(self):
        for rule, text in failures.RULES.items():
            self.assertTrue(text and text[0].isupper() and text.endswith("."), rule)
            self.assertLessEqual(len(text), 160, rule)

    def test_lookup_fills_in_a_numbered_id(self):
        self.assertEqual(failures.rule_description("empty_answer"), failures.RULES["empty_answer"])
        self.assertEqual(failures.rule_description("same_call_4_times"),
                         "The model made the same call (same tool, same arguments) 4 times.")
        self.assertIsNone(failures.rule_description("same_call_x_times"))
        self.assertIsNone(failures.rule_description("no_such_rule"))
        self.assertIsNone(failures.rule_description(None))

    def test_classify_names_only_rules_with_a_description(self):  # FA-32
        task = {"prompt": "p", "expected_calls": [{"name": "get"}]}
        events = [{"seq": 1, "event": "task_start"}, {"seq": 2, "event": "prediction", "toolCalls": 0, "answer": "x"},
                  {"seq": 3, "event": "task_end"}]
        result = failures.classify(task, {"status": "ok", "answer": "x"}, events, False)
        self.assertEqual(result["evidence"]["rule"], "no_call_although_expected")
        for finding in [result["evidence"]] + result["secondary"]:
            self.assertIsNotNone(failures.rule_description(finding["rule"]))


class HungarianTextsTest(unittest.TestCase):
    """IF-65: every rule has a Hungarian text and the placeholder is the same."""

    def test_same_rules_in_both_languages(self):
        self.assertEqual(sorted(set(failures.RULES) - set(failures.RULES_HU)), [], "rules without a Hungarian text")
        self.assertEqual(sorted(set(failures.RULES_HU) - set(failures.RULES)), [], "Hungarian texts without a rule")

    def test_placeholder_is_the_same(self):
        for rule, text in failures.RULES.items():
            self.assertEqual("{n}" in text, "{n}" in failures.RULES_HU[rule], rule)
            self.assertTrue(failures.RULES_HU[rule].strip().endswith("."), rule)

    def test_listing(self):
        listing = failures.rules_listing()["rules"]
        self.assertEqual([r["id"] for r in listing], list(failures.RULES))
        self.assertTrue(all(r["description"] and r["description_hu"] for r in listing))


if __name__ == "__main__":
    unittest.main()
