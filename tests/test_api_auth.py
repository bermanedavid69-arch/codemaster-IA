import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import main
from fastapi import HTTPException


class AgentAuthenticationTests(unittest.TestCase):
    def test_agent_routes_stay_disabled_without_api_key(self):
        with patch.object(main, "API_KEY", ""):
            with self.assertRaises(HTTPException) as caught:
                main.require_agent_auth(None)
        self.assertEqual(caught.exception.status_code, 503)

    def test_agent_rejects_invalid_bearer_token(self):
        with patch.object(main, "API_KEY", "expected-secret"):
            with self.assertRaises(HTTPException) as caught:
                main.require_agent_auth("Bearer wrong-secret")
        self.assertEqual(caught.exception.status_code, 401)

    def test_agent_accepts_configured_bearer_token(self):
        with patch.object(main, "API_KEY", "expected-secret"):
            self.assertIsNone(main.require_agent_auth("Bearer expected-secret"))


if __name__ == "__main__":
    unittest.main()
