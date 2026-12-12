"""Offline test of ranking, warnings and recommendations."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bench.core import evaluate  # noqa: E402


def row(config, prompt, decode, offload=1, ctx=4096, runs=None, status="ok", vram=None, model="m"):
    runs = runs or [{"prompt_tok_s": prompt, "decode_tok_s": decode}] * 2
    return {"job_id": f"{model}|{config}", "model": model, "config": config, "status": status, "vram_peak_mib": vram,
            "settings": {"context_length": ctx, "offload_ratio": offload, "eval_batch_size": 2048},
            "prompt_tok_s": prompt, "decode_tok_s": decode, "runs": runs, "vram_before_mib": 1000}


class EvaluateTest(unittest.TestCase):
    def test_estimate_flags_and_recommendation(self):
        rows = [row("full", 150, 14), row("off75", 520, 9, offload=0.75), row("off90", 400, 13, offload=0.9),
                row("noisy", 450, 12, offload=0.9, runs=[{"prompt_tok_s": 450, "decode_tok_s": 9},
                                                         {"prompt_tok_s": 450, "decode_tok_s": 15}])]
        a = {e["config"]: e for e in evaluate.analyze(rows, 2000, 500)["m"]}
        self.assertAlmostEqual(a["off75"]["est_s"], round(2000 / 520 + 500 / 9, 1))
        self.assertIn("spill?", a["full"]["flags"])
        self.assertNotIn("spill?", a["off75"]["flags"])
        self.assertIn("unstable", a["noisy"]["flags"])
        rec = evaluate.recommendations(evaluate.analyze(rows, 2000, 500))
        self.assertEqual([r["config"] for r in rec], ["off90"])
        self.assertEqual(rec[0]["alternative"], "")

    def test_flagged_fastest_wins_but_alternative_is_listed(self):
        rows = [row("fast-spilling", 190, 16, offload=0.9), row("clean", 520, 9, offload=0.75)]
        rec = evaluate.recommendations(evaluate.analyze(rows, 2000, 500))[0]
        self.assertEqual(rec["config"], "fast-spilling")  # measured estimate ranks, flags only warn
        self.assertIn("spill?", rec["flags"])
        self.assertTrue(rec["alternative"].startswith("clean "))

    def test_output_length_changes_the_choice(self):
        rows = [row("fast-decode", 300, 20), row("fast-prompt", 600, 12)]
        long_in = evaluate.recommendations(evaluate.analyze(rows, 8000, 50))
        long_out = evaluate.recommendations(evaluate.analyze(rows, 100, 2000))
        self.assertEqual(long_in[0]["config"], "fast-prompt")
        self.assertEqual(long_out[0]["config"], "fast-decode")

    def test_failed_rows_are_reported_not_ranked(self):
        rows = [row("ok", 300, 20), row("bad", None, None, status="timeout")]
        text = evaluate.report(rows, "x", 2000, 500)
        self.assertIn("1 failed job(s)", text)
        self.assertIn("| bad | 4096 | None | None | timeout |", text)

    def test_pareto_front_per_model(self):  # IF-60, WEB-33
        rows = [row("fast-big", 2000, 50, vram=8000), row("slow-small", 500, 10, vram=3000),
                row("dominated", 1000, 20, vram=9000), row("twin", 2000, 50, vram=8000),
                row("no-vram", 3000, 80), row("failed", None, None, status="timeout", vram=100),
                row("other-model", 100, 5, vram=20000, model="n")]
        a = evaluate.analyze(rows, 2000, 500)
        front = {e["config"]: e["pareto"] for e in a["m"]}
        self.assertEqual(front, {"fast-big": True, "slow-small": True, "dominated": False, "twin": True,
                                 "no-vram": False, "failed": False})
        self.assertTrue(a["n"][0]["pareto"])  # compared only within its own model
        text = evaluate.report(rows, "x", 2000, 500)
        self.assertIn("| Pareto front |", text)
        self.assertRegex(text, r"\| slow-small \|.*\| yes \|\r?\n")
        self.assertRegex(text, r"\| dominated \|.*\|  \|\r?\n")


class SetupTest(unittest.TestCase):
    """IF-67 to IF-71: the load settings and the setup lines of a recommendation."""

    def rec(self, settings=None):
        r = row("a", 400, 20)
        if settings is not None:
            r["settings"] = settings
        analysis = evaluate.analyze([r], 2000, 500)
        return evaluate.recommendations(analysis)[0], analysis

    def test_settings_are_those_of_the_result_row(self):  # IF-67
        settings = {"context_length": 8192, "offload_ratio": 0.75, "kv_quant": "q8_0", "threads": 6}
        rec, _ = self.rec(settings)
        self.assertEqual(rec["settings"], settings)

    def test_setup_has_key_label_hu_and_value_in_a_fixed_order(self):  # IF-68
        rec, _ = self.rec({"unified_kv": True, "context_length": 8192, "flash_attention": False})
        self.assertEqual([line["key"] for line in rec["setup"]], ["context_length", "flash_attention", "unified_kv"])
        first = rec["setup"][0]
        self.assertEqual(set(first), {"key", "label", "label_hu", "value"})
        self.assertEqual((first["label"], first["value"]), ("Context Length", 8192))
        self.assertTrue(first["label_hu"])
        self.assertIs(rec["setup"][1]["value"], False)

    def test_unknown_setting_is_kept_without_a_label(self):  # IF-68
        rec, _ = self.rec({"context_length": 4096, "future_option": 3})
        self.assertEqual(rec["setup"][-1], {"key": "future_option", "label": None, "label_hu": None, "value": 3})

    def test_table_has_an_entry_for_every_setting_a_grid_can_set(self):  # IF-69
        grid = json.loads((Path(__file__).resolve().parent.parent / "configs" / "quick.json")
                          .read_text(encoding="utf-8"))
        self.assertEqual({key for key, _, _ in evaluate.SETUP}, set(grid["defaults"]))
        for key, _, hu in evaluate.SETUP:
            self.assertTrue(hu, key)

    def test_a_label_exists_only_where_the_documentation_names_the_row(self):  # IF-70
        doc = (Path(__file__).resolve().parent.parent / "docs" / "lmstudio_load_parameters.md").read_text(
            encoding="utf-8")
        for key, label, _ in evaluate.SETUP:
            for name in label.split(", ") if label else []:
                self.assertIn(f"| {name} |", doc, key)
        self.assertEqual([k for k, label, _ in evaluate.SETUP if label is None],
                         ["eval_batch_size", "parallel", "offload_kv_cache_to_gpu"])

    def test_text_report_prints_the_setup_lines_under_the_recommendation(self):  # IF-71
        text = evaluate.report([row("a", 400, 20, ctx=8192)], "r1", 2000, 500)
        head = text.split("\n## ", 2)[1]  # the section the command prints on the terminal
        self.assertIn("Setup of m (a, context 8192):", head)
        self.assertIn("- Context Length: 8192", head)
        self.assertIn("- eval_batch_size: 2048", head)


if __name__ == "__main__":
    unittest.main()
