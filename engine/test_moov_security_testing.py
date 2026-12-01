import unittest

from moov_security_testing import run_security_test_suite, format_security_test_report, SandboxLedger


class MoovSecurityTestingTests(unittest.TestCase):
    def test_complete_synthetic_suite_passes(self):
        result = run_security_test_suite()
        self.assertTrue(result["all_passed"], result["checks"])
        self.assertEqual(result["checks_passed"], result["checks_total"])
        self.assertFalse(result["network_access"])
        self.assertFalse(result["real_money"])

    def test_ledger_rejects_blocked_account(self):
        ledger = SandboxLedger({"A": 100, "B": 0})
        ledger.accounts["A"].blocked = True
        result = ledger.transfer("T-BLOCK", "A", "B", 10)
        self.assertEqual(result["reason"], "account_blocked")

    def test_ledger_rejects_insufficient_funds(self):
        ledger = SandboxLedger({"A": 10, "B": 0})
        result = ledger.transfer("T-OVER", "A", "B", 11)
        self.assertEqual(result["reason"], "insufficient_funds")
        self.assertEqual(ledger.accounts["A"].balance, 10)

    def test_report_declares_offline_scope(self):
        report = format_security_test_report()
        self.assertIn("HORS LIGNE", report)
        self.assertIn("aucun", report.lower())
        self.assertIn("value_conservation", report)


if __name__ == "__main__":
    unittest.main()
