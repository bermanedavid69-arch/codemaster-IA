import json
import unittest
from unittest.mock import patch

from app import EngineClient


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class EngineClientTests(unittest.TestCase):
    @patch("app.urlopen")
    def test_health_uses_get(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({"status": "ok"})
        result = EngineClient().request("/health")
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "GET")
        self.assertEqual(result["status"], "ok")

    @patch("app.urlopen")
    def test_settings_use_put(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({"saved": True})
        EngineClient().request("/training/gpu/settings", {"daily_target_hours": 3})
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "PUT")
        self.assertEqual(json.loads(request.data), {"daily_target_hours": 3})

    @patch("app.urlopen")
    def test_chat_uses_post(self, mocked_urlopen):
        mocked_urlopen.return_value = FakeResponse({"reply": "Bonjour"})
        EngineClient().request("/chat", {"message": "Bonjour", "conversation_id": None})
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.get_method(), "POST")


if __name__ == "__main__":
    unittest.main()
