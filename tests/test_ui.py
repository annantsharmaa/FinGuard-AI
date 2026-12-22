"""Streamlit entry-point smoke and synthetic TXT upload integration tests."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
try:
    from streamlit.testing.v1 import AppTest
except ImportError:
    AppTest = None
import config
from evaluation.generate_dataset import generate

@unittest.skipIf(AppTest is None, "Install Streamlit for entry-point tests")
class TestStreamlit(unittest.TestCase):
    def test_dashboard_and_duplicate_screening(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(config, "DB_PATH", str(Path(directory)/"ui.db")):
            app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()
            self.assertFalse(app.exception)
            app.radio(key="nav_page").set_value("Evaluation Dashboard").run()
            self.assertFalse(app.exception)
            app.radio(key="eval_split").set_value("holdout").run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.dataframe),2)
            self.assertEqual(app.dataframe[0].value["Pairs"].tolist(), [28,28])
            app.radio(key="nav_page").set_value("Duplicate Screening").run()
            self.assertFalse(app.exception)
            controls = app.get("file_uploader")
            self.assertEqual(len(controls),2)
            if not hasattr(controls[0],"upload"):
                self.skipTest("Streamlit version lacks AppTest file upload support")
            example = generate()["pairs"][0]
            controls[0].upload("invoice-a.txt",example["left_text"].encode(),"text/plain")
            controls[1].upload("invoice-b.txt",example["right_text"].encode(),"text/plain")
            app.run()
            self.assertFalse(app.exception)
            next(b for b in app.button if b.label == "Compare invoices").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.metric[0].value, "Likely Duplicate")
