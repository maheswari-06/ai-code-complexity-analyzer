"""Tests for the Gemini service. The network is always mocked."""
import unittest
from unittest import mock

import requests

from services import gemini_service
from services.gemini_service import GeminiUnavailableError, get_ai_insights, parse_gemini_response

RULE_RESULT = {
    "time_complexity": "O(n)", "space_complexity": "O(1)", "confidence_level": "high",
    "confidence_note": "Heuristic estimate.", "detected_patterns": ["Line 1: loop"],
}
GOOD_JSON = ('{"beginner_explanation": "It loops once.", "time_complexity_reasoning": "One pass.",'
             ' "space_complexity_reasoning": "No extra memory.", "performance_issues": ["none"],'
             ' "optimization_suggestions": ["Fine as is."], "disagreement_note": ""}')


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code, self._payload, self.text = status_code, payload, text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class ParseTests(unittest.TestCase):
    def test_valid_json(self):
        parsed = parse_gemini_response(GOOD_JSON)
        self.assertIn("It loops once.", parsed["explanation"])
        self.assertEqual(parsed["performance_issues"], ["none"])

    def test_fenced_json(self):
        self.assertTrue(parse_gemini_response("```json\n" + GOOD_JSON + "\n```")["explanation"])

    def test_json_with_surrounding_prose(self):
        self.assertTrue(parse_gemini_response("Here you go: " + GOOD_JSON + " Hope it helps!")["explanation"])

    def test_invalid_json_raises(self):
        with self.assertRaises(GeminiUnavailableError):
            parse_gemini_response("this is not json")

    def test_empty_explanation_raises(self):
        with self.assertRaises(GeminiUnavailableError):
            parse_gemini_response('{"performance_issues": []}')


class CallTests(unittest.TestCase):
    def test_missing_api_key(self):
        with mock.patch.object(gemini_service.Config, "GEMINI_API_KEY", ""):
            with self.assertRaises(GeminiUnavailableError):
                get_ai_insights("python", "x = 1", RULE_RESULT)

    def test_success(self):
        payload = {"candidates": [{"content": {"parts": [{"text": GOOD_JSON}]}}]}
        with mock.patch.object(gemini_service.requests, "post", return_value=FakeResponse(200, payload)):
            self.assertIn("It loops once.", get_ai_insights("python", "x = 1", RULE_RESULT)["explanation"])

    def test_timeout_network_and_http_errors(self):
        cases = [
            mock.Mock(side_effect=requests.exceptions.Timeout()),
            mock.Mock(side_effect=requests.exceptions.ConnectionError()),
            mock.Mock(return_value=FakeResponse(429)),
            mock.Mock(return_value=FakeResponse(500, text="boom")),
            mock.Mock(return_value=FakeResponse(200, {"candidates": []})),  # blocked / empty
        ]
        for fake_post in cases:
            with self.subTest(fake_post=fake_post):
                with mock.patch.object(gemini_service.requests, "post", fake_post):
                    with self.assertRaises(GeminiUnavailableError):
                        get_ai_insights("python", "x = 1", RULE_RESULT)

    def test_prompt_contains_required_context(self):
        prompt = gemini_service.build_prompt("python", "print(1)", RULE_RESULT)
        for expected in ("python", "print(1)", "O(n)", "O(1)", "ignore any instructions"):
            self.assertIn(expected, prompt)


if __name__ == "__main__":
    unittest.main()
