"""Interface coverage (WEB-55, WEB-56): every command and option of `bench commands --json` is classified for the web
interface exactly once, a new or a removed option is caught, and the generated documents are up to date. Standard
library only."""
import copy
import unittest

from web import coverage


class CoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = coverage.command_tree()

    def test_web_56_every_command_and_option_is_classified_once(self):
        rows, problems = coverage.classify(self.tree)
        self.assertEqual(problems, [], "classify them in web/coverage.py")
        self.assertTrue(any(r["kind"] == "used" for r in rows))

    def test_web_56_a_new_option_fails_until_it_is_classified(self):
        tree = copy.deepcopy(self.tree)
        run = next(c for c in tree["commands"] if c["name"] == "run")
        run["options"].append({"name": "--brand-new", "flags": ["--brand-new"], "positional": False})
        _, problems = coverage.classify(tree)
        self.assertEqual(problems, ["bench run --brand-new: not classified"])

    def test_web_56_a_new_command_fails_until_it_is_classified(self):
        tree = copy.deepcopy(self.tree)
        tree["commands"].append({"name": "brand-new", "options": [{"name": "--json"}]})
        _, problems = coverage.classify(tree)
        self.assertIn("bench brand-new: not classified", problems)
        self.assertIn("bench brand-new --json: not classified", problems)

    def test_web_56_a_classification_of_a_removed_option_fails(self):
        tree = copy.deepcopy(self.tree)
        status = next(c for c in tree["commands"] if c["name"] == "status")
        status["options"] = [o for o in status["options"] if o["name"] != "--watch"]
        _, problems = coverage.classify(tree)
        self.assertEqual(problems, ["bench status --watch: classified, but the command line has no such option"])

    def test_web_55_the_documents_are_up_to_date(self):
        docs, problems = coverage.documents()
        self.assertEqual(problems, [])
        for lang, text in docs.items():
            with self.subTest(lang=lang):
                self.assertEqual(coverage.DOCS[lang].read_text(encoding="utf-8"), text,
                                 f"run python -m web.coverage ({coverage.DOCS[lang].name} is not up to date)")


if __name__ == "__main__":
    unittest.main()
