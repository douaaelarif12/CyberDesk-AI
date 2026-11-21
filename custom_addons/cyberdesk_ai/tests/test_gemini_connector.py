"""Offline connector tests: run this file directly with Python, without Odoo.

No database, real API key, HTTP request or additional package is required.
"""

import importlib.util
import io
import json
import socket
import ssl
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError


_service_path = Path(__file__).resolve().parents[1] / "services" / "gemini_service.py"
_spec = importlib.util.spec_from_file_location("cyberdesk_gemini_connector_offline", _service_path)
service = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(service)


class _Response:
    def __init__(self, body=None, read_error=None):
        self.body = body
        self.read_error = read_error

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, maximum):
        if self.read_error:
            raise self.read_error
        return self.body[:maximum]


class TestGeminiConnectorOffline(unittest.TestCase):
    KEY = "test-key-never-send"
    PRIVATE_TEXT = "private-request-never-display"

    def _call(self):
        return service.analyze_request(
            self.KEY, service.DEFAULT_MODEL,
            {"description": self.PRIVATE_TEXT}, timeout=7,
        )

    def _assert_safe_error(self, exception, expected):
        with patch.object(service.request, "urlopen", side_effect=exception) as opened:
            with self.assertRaises(service.GeminiError) as caught:
                self._call()
        self.assertIn(expected, str(caught.exception))
        self.assertNotIn(self.KEY, str(caught.exception))
        self.assertNotIn(self.PRIVATE_TEXT, str(caught.exception))
        opened.assert_called_once()
        self.assertEqual(opened.call_args.kwargs["timeout"], 7)

    def test_http_errors_are_explicit_and_never_retried(self):
        for status in (408, 500, 502, 503, 504):
            with self.subTest(status=status):
                self._assert_safe_error(
                    HTTPError(
                        f"https://example.invalid/?key={self.KEY}", status,
                        self.PRIVATE_TEXT, {}, io.BytesIO(self.KEY.encode()),
                    ),
                    f"HTTP {status}",
                )
        for status, expected in ((403, "refusé"), (429, "Quota")):
            with self.subTest(status=status):
                self._assert_safe_error(
                    HTTPError("https://example.invalid", status, self.KEY, {}, None), expected,
                )

    def test_network_categories_are_distinct_and_safe(self):
        private_reason = f"{self.KEY} {self.PRIVATE_TEXT}"
        cases = [
            (TimeoutError(private_reason), "Délai"),
            (URLError(TimeoutError(private_reason)), "Délai"),
            (URLError(socket.gaierror(-2, private_reason)), "DNS"),
            (URLError(ssl.SSLCertVerificationError(private_reason)), "sécurisée"),
            (ssl.SSLError(private_reason), "sécurisée"),
            (URLError(ConnectionRefusedError(private_reason)), "Connexion réseau"),
            (ConnectionResetError(private_reason), "coupure réseau"),
            (OSError(private_reason), "Connexion réseau"),
        ]
        for exception, expected in cases:
            with self.subTest(exception=type(exception).__name__, expected=expected):
                self._assert_safe_error(exception, expected)

    def test_interrupted_read_is_safe_and_not_retried(self):
        response = _Response(read_error=IncompleteRead(self.PRIVATE_TEXT.encode(), 50))
        with patch.object(service.request, "urlopen", return_value=response) as opened:
            with self.assertRaises(service.GeminiError) as caught:
                self._call()
        self.assertIn("coupure réseau", str(caught.exception))
        self.assertNotIn(self.PRIVATE_TEXT, str(caught.exception))
        opened.assert_called_once()

    def test_valid_response_still_uses_header_key_and_json_schema(self):
        analysis = {
            "service_type": "web", "summary": "Demande d'audit Web.",
            "risk_level": "unknown", "risks": [], "declared_urgency": "unknown",
            "deadline": None, "scope": "", "constraints": "",
            "recommendations": ["Préciser le périmètre."], "missing_info": [],
        }
        body = json.dumps({
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(analysis)}]}}],
        }).encode()
        with patch.object(service.request, "urlopen", return_value=_Response(body=body)) as opened:
            result = self._call()
        self.assertEqual(result["summary"], analysis["summary"])
        self.assertEqual(result["risk_level"], "unknown")
        self.assertTrue(result["missing_info"])
        opened.assert_called_once()
        http_request = opened.call_args.args[0]
        self.assertNotIn(self.KEY, http_request.full_url)
        self.assertEqual(http_request.get_header("X-goog-api-key"), self.KEY)
        request_body = json.loads(http_request.data)
        self.assertEqual(request_body["generationConfig"]["responseJsonSchema"], service.ANALYSIS_SCHEMA)


if __name__ == "__main__":
    unittest.main()
