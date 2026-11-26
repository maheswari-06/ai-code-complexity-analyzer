"""
API tests using Flask's test client and a temporary SQLite database
(see tests/__init__.py). Gemini is replaced by a fake so no network is needed.
"""
import unittest
from unittest import mock

from sqlalchemy.exc import OperationalError

from app import create_app
from services import analysis_service
from services.gemini_service import GeminiUnavailableError

LOOP_CODE = "for i in range(n):\n    for j in range(n):\n        print(i, j)\n"
FAKE_AI = {"explanation": "AI explanation.", "performance_issues": ["AI issue"],
           "optimization_suggestions": ["AI tip"], "disagreement_note": ""}


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = create_app().test_client()

    def post(self, body):
        return self.client.post("/api/analyze", json=body)

    # --- POST /api/analyze ---------------------------------------------------
    def test_valid_code_with_ai(self):
        with mock.patch.object(analysis_service, "get_ai_insights", return_value=FAKE_AI):
            response = self.post({"language": "python", "source_code": LOOP_CODE})
        self.assertEqual(response.status_code, 201)
        analysis = response.get_json()["analysis"]
        self.assertEqual(analysis["time_complexity"], "O(n²)")
        self.assertEqual(analysis["ai_status"], "ok")
        self.assertIn("AI issue", analysis["performance_issues"])

    def test_gemini_unavailable_falls_back(self):
        with mock.patch.object(analysis_service, "get_ai_insights", side_effect=GeminiUnavailableError("down")):
            response = self.post({"language": "python", "source_code": LOOP_CODE})
        self.assertEqual(response.status_code, 201)
        analysis = response.get_json()["analysis"]
        self.assertEqual(analysis["ai_status"], "unavailable")
        self.assertIn("temporarily unavailable", analysis["ai_note"])
        self.assertTrue(analysis["explanation"])

    def test_gemini_required_returns_503(self):
        with mock.patch.object(analysis_service.Config, "AI_REQUIRED", True), \
                mock.patch.object(analysis_service, "get_ai_insights", side_effect=GeminiUnavailableError("down")):
            response = self.post({"language": "python", "source_code": LOOP_CODE})
        self.assertEqual(response.status_code, 503)
        self.assertFalse(response.get_json()["success"])

    def test_validation_errors(self):
        cases = [
            ({"language": "python", "source_code": "   "}, "Source code cannot be empty"),
            ({"language": "python"}, "Source code cannot be empty"),
            ({"language": "ruby", "source_code": "puts 1"}, "Unsupported language"),
            ({"source_code": "x = 1"}, "language is required"),
        ]
        for body, expected in cases:
            with self.subTest(body=body):
                response = self.post(body)
                self.assertEqual(response.status_code, 400)
                self.assertIn(expected, response.get_json()["error"])

    def test_invalid_json(self):
        response = self.client.post("/api/analyze", data="not json", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.get_json()["success"])

    def test_database_unavailable(self):
        with mock.patch.object(analysis_service, "get_ai_insights", return_value=FAKE_AI), \
                mock.patch.object(analysis_service, "session_scope",
                                  side_effect=OperationalError("INSERT", {}, Exception("db down"))):
            response = self.post({"language": "python", "source_code": LOOP_CODE})
        self.assertEqual(response.status_code, 503)

    # --- history ---------------------------------------------------------------
    def test_history_lifecycle(self):
        with mock.patch.object(analysis_service, "get_ai_insights", side_effect=GeminiUnavailableError("x")):
            created = self.post({"language": "python", "source_code": LOOP_CODE}).get_json()["analysis"]

        listing = self.client.get("/api/history")
        self.assertEqual(listing.status_code, 200)
        self.assertTrue(any(item["id"] == created["id"] for item in listing.get_json()["analyses"]))

        detail = self.client.get(f"/api/history/{created['id']}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()["analysis"]["source_code"], LOOP_CODE)

        self.assertEqual(self.client.delete(f"/api/history/{created['id']}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/history/{created['id']}").status_code, 404)
        self.assertEqual(self.client.delete(f"/api/history/{created['id']}").status_code, 404)

    def test_unknown_route_is_json(self):
        response = self.client.get("/api/nope")
        self.assertEqual(response.status_code, 404)
        self.assertFalse(response.get_json()["success"])


if __name__ == "__main__":
    unittest.main()
