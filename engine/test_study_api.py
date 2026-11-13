import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
import main


class StudyApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    @patch("main.create_study")
    def test_create_study_endpoint(self, create):
        create.return_value = {"id": "study-1", "topic": "TLS", "status": "queued"}
        response = self.client.post("/learning/study", json={"topic": "TLS", "depth": "expert"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], "study-1")

    def test_invalid_study_depth_is_rejected(self):
        response = self.client.post("/learning/study", json={"topic": "TLS", "depth": "impossible"})
        self.assertEqual(response.status_code, 422)

    @patch("main.get_study")
    def test_unknown_study_returns_404(self, get_study):
        get_study.return_value = None
        response = self.client.get("/learning/studies/unknown")
        self.assertEqual(response.status_code, 404)

    @patch("main.submit_study_attempt")
    def test_attempt_endpoint_returns_score(self, submit):
        submit.return_value = {"score": 90, "mastered": True, "status": "mastered"}
        response = self.client.post("/learning/studies/study-1/attempt",
                                    json={"answers": [0, 1, 2, 3, 0]})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["mastered"])

    def test_attempt_requires_between_five_and_ten_answers(self):
        response = self.client.post("/learning/studies/study-1/attempt", json={"answers": [0, 1]})
        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
