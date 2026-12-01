import unittest

from moov_lab import format_report, run_synthetic_scenario
from main import should_run_moov_demo, should_run_moov_test_suite


class MoovLabTests(unittest.TestCase):
    def test_vulnerable_toy_model_exposes_value_creation(self):
        result = run_synthetic_scenario()
        self.assertTrue(result["vulnerable_demo_created_value"])
        self.assertGreater(result["vulnerable_total_after"], result["vulnerable_total_before"])

    def test_secure_model_rejects_excessive_transfer(self):
        self.assertTrue(run_synthetic_scenario()["secure_transfer_rejected"])

    def test_duplicate_transaction_identifier_is_rejected(self):
        self.assertTrue(run_synthetic_scenario()["replay_rejected"])

    def test_report_states_offline_limit_and_recommendations(self):
        report = format_report()
        self.assertIn("HORS LIGNE", report)
        self.assertIn("aucun argent réel", report)
        self.assertIn("double-entry ledger", report)
        self.assertIn("does not test", report)

    def test_chat_trigger_requires_explicit_moov_demo_request(self):
        self.assertTrue(should_run_moov_demo("Lance la démonstration MoovSecurityLab"))
        self.assertTrue(should_run_moov_demo("Moov Money : simule la fraude dans le laboratoire"))
        self.assertFalse(should_run_moov_demo("Explique-moi les frais Moov Money"))
        self.assertFalse(should_run_moov_demo("Lance une démonstration de cybersécurité générale"))
        self.assertTrue(should_run_moov_test_suite("Lance la suite de tests MoovSecurityLab"))
        self.assertFalse(should_run_moov_test_suite("Explique les frais Moov Money"))


if __name__ == "__main__":
    unittest.main()
