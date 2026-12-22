import json
from pathlib import Path
import unittest
from compliance.duplicates import compare_texts, parse_invoice, DUPLICATE, DISTINCT, REVIEW
from evaluation.generate_dataset import DATASET_PATH, generate, BASE, render
from evaluation.benchmark import run_benchmark, summarize

class DuplicateTests(unittest.TestCase):
    def test_dataset_reproducible(self):
        self.assertEqual(json.loads(DATASET_PATH.read_text(encoding="utf-8")), generate())

    def test_expected_triage_for_every_pair(self):
        for p in generate()["pairs"]:
            with self.subTest(case=p["case_id"]):
                self.assertEqual(compare_texts(p["left_text"], p["right_text"])["label"], p["expected"])

    def test_symmetry(self):
        for p in generate()["pairs"]:
            self.assertEqual(compare_texts(p["left_text"], p["right_text"]),
                             compare_texts(p["right_text"], p["left_text"]))

    def test_blank_and_unstructured(self):
        self.assertEqual(compare_texts("", "some text")["label"], REVIEW)

    def test_precision_recall_calculation(self):
        metrics = summarize([(DUPLICATE,DUPLICATE),(DUPLICATE,DISTINCT),(DISTINCT,DUPLICATE),(REVIEW,REVIEW)])
        self.assertEqual(metrics["duplicate_precision"], .5)
        self.assertEqual(metrics["duplicate_recall"], .5)
        self.assertEqual(metrics["duplicate_f1"], .5)
        self.assertEqual(metrics["unsafe_clear_count"], 1)

    def test_zero_denominator(self):
        metrics = summarize([(DISTINCT, DISTINCT)])
        self.assertIsNone(metrics["duplicate_precision"])
        self.assertIsNone(metrics["duplicate_recall"])

    def test_report_matches_current_code(self):
        actual = run_benchmark(generate())
        saved = json.loads((Path(__file__).parents[1]/"evaluation/results_v1.json").read_text())
        self.assertEqual(actual, saved)
        self.assertFalse(actual["llm_executed"])

    def test_currency_without_amount_fails_closed(self):
        l = render(BASE,"dev_a")
        r = render({**BASE,"total":"NOT A TOTAL\nCurrency: INR"},"dev_b")
        self.assertEqual(compare_texts(l,r)["label"], REVIEW)

    def test_model_mode_is_optional_and_experimental(self):
        # Fake model checks interface behavior only, never reported as model performance.
        result = run_benchmark(generate(), lambda _: "distinct")
        self.assertTrue(result["llm_executed"])
        self.assertIn("hybrid_experimental", result["results_by_split"]["holdout"])

if __name__ == "__main__":
    unittest.main()
