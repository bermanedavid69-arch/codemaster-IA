import unittest
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from simulator import Approval, SandboxLedger


class SandboxLedgerTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 16, 12, 0, tzinfo=timezone.utc)
        approval = Approval(
            approval_id="APP-001",
            account_id="TEST-ACCOUNT-001",
            amount="25.00",
            expires_at=(self.now + timedelta(minutes=5)).isoformat()
        )
        self.ledger = SandboxLedger([approval])

    def event(self, **overrides):
        value = {
            "reference": "REF-001",
            "approval_id": "APP-001",
            "account_id": "TEST-ACCOUNT-001",
            "amount": "25.00"
        }
        value.update(overrides)
        return value

    def test_valid_approved_credit_changes_synthetic_balance(self):
        result = self.ledger.apply_credit(self.event(), now=self.now)
        self.assertEqual(result["decision"], "ACCEPTED")
        self.assertEqual(self.ledger.balances["TEST-ACCOUNT-001"], Decimal("1025.00"))

    def test_unknown_approval_is_rejected(self):
        result = self.ledger.apply_credit(self.event(approval_id="UNKNOWN"), now=self.now)
        self.assertEqual(result["reason"], "APPROVAL_NOT_FOUND")

    def test_account_mismatch_is_rejected(self):
        result = self.ledger.apply_credit(self.event(account_id="TEST-ACCOUNT-002"), now=self.now)
        self.assertEqual(result["reason"], "ACCOUNT_MISMATCH")

    def test_duplicate_reference_is_rejected(self):
        self.ledger.apply_credit(self.event(), now=self.now)
        result = self.ledger.apply_credit(self.event(), now=self.now)
        self.assertEqual(result["reason"], "DUPLICATE_REFERENCE")

    def test_invalid_amount_is_rejected(self):
        result = self.ledger.apply_credit(self.event(amount="-1"), now=self.now)
        self.assertEqual(result["reason"], "NON_POSITIVE_OR_INVALID_AMOUNT")

    def test_amount_mismatch_is_rejected(self):
        result = self.ledger.apply_credit(self.event(amount="30.00"), now=self.now)
        self.assertEqual(result["reason"], "AMOUNT_MISMATCH")

    def test_expired_approval_is_rejected(self):
        later = self.now + timedelta(minutes=6)
        result = self.ledger.apply_credit(self.event(), now=later)
        self.assertEqual(result["reason"], "APPROVAL_EXPIRED")

    def test_approval_cannot_be_reused_with_new_reference(self):
        self.ledger.apply_credit(self.event(), now=self.now)
        result = self.ledger.apply_credit(self.event(reference="REF-002"), now=self.now)
        self.assertEqual(result["reason"], "APPROVAL_ALREADY_USED")

    def test_invalid_amount_text_is_rejected(self):
        result = self.ledger.apply_credit(self.event(amount="not-a-number"), now=self.now)
        self.assertEqual(result["reason"], "INVALID_AMOUNT")


if __name__ == "__main__":
    unittest.main()
