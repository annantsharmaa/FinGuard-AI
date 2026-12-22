import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import config
from agents.pipeline import run_pipeline
from db import db

SAMPLE = Path(__file__).parents[1] / "data/sample_docs/invoice_clean.txt"

class PipelineTests(unittest.TestCase):
    def test_invoice_pipeline_and_review_only_model_flag(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(config,"DB_PATH",str(Path(directory)/"test.db")):
            db.init_db()
            plain, report = run_pipeline(str(SAMPLE),use_llm=False)
            self.assertTrue(report)
            self.assertTrue(db.get_agent_log(plain))
            plain_score = db.get_risk_score(plain)["score"]
            with patch("agents.pipeline.call_llm", return_value="Unusual policy language; review needed."):
                model, _ = run_pipeline(str(SAMPLE),use_llm=True)
            self.assertEqual(db.get_risk_score(model)["score"],plain_score)
            self.assertEqual(db.get_risk_score(model)["status"],"pending_review")
            self.assertTrue(any(f["rule_name"]=="policy_violation" and not f["passed"] for f in db.get_findings(model)))

    def test_payment_terms_no_partial_numeric_match(self):
        from compliance.rules import check_payment_terms
        self.assertFalse(check_payment_terms("Payment terms: Net 150")["passed"])
        self.assertTrue(check_payment_terms("Payment terms: Net 15")["passed"])
