import unittest

from cybersecurity import analyze_security_log, cybersecurity_profile, ROADMAP


class CybersecurityTests(unittest.TestCase):
    def test_profile_marks_cybersecurity_as_core(self):
        profile = cybersecurity_profile()
        self.assertEqual(profile["priority"], "core")
        self.assertIn("réseaux et protocoles", profile["domains"])

    def test_roadmap_has_progressive_phases(self):
        self.assertGreaterEqual(len(ROADMAP), 4)
        self.assertTrue(all(item["topics"] for item in ROADMAP))

    def test_log_analyzer_detects_authentication_failure(self):
        result = analyze_security_log("sshd: Failed password for invalid user test from 192.0.2.10")
        self.assertEqual(result["counts"]["échecs_authentification"], 1)
        self.assertEqual(result["events"][0]["line"], 1)

    def test_log_analyzer_reports_limits(self):
        result = analyze_security_log("ordinary system message")
        self.assertEqual(result["events"], [])
        self.assertTrue(result["limitations"])


if __name__ == "__main__":
    unittest.main()
