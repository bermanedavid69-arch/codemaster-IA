import unittest

from moov_lab import format_report, run_synthetic_scenario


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


if __name__ == "__main__":
    unittest.main()
