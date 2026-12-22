import unittest
try:
    from fastapi.testclient import TestClient
    from api import app
except ImportError:
    TestClient = None
from evaluation.generate_dataset import generate

@unittest.skipIf(TestClient is None, "Install requirements-api.txt for API checks")
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status":"ok"})

    def test_example_pairs(self):
        for p in generate()["pairs"]:
            with self.subTest(case=p["case_id"]):
                r = self.client.post("/v1/duplicates/compare",json={"left_text":p["left_text"],"right_text":p["right_text"]})
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["label"],p["expected"])
                self.assertNotIn("left_text",r.json())

    def test_invalid_payload(self):
        self.assertEqual(self.client.post("/v1/duplicates/compare",json={"left_text":"","right_text":"x"}).status_code,422)
        self.assertEqual(self.client.post("/v1/duplicates/compare",json={"left_text":"x"*100001,"right_text":"x"}).status_code,422)

if __name__ == "__main__":
    unittest.main()
