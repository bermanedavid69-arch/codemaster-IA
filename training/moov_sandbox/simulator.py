import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path


@dataclass(frozen=True)
class Approval:
    approval_id: str
    account_id: str
    amount: str
    expires_at: str


class SandboxLedger:
    def __init__(self, approvals):
        self.approvals = {item.approval_id: item for item in approvals}
        self.balances = {"TEST-ACCOUNT-001": Decimal("1000.00"), "TEST-ACCOUNT-002": Decimal("250.00")}
        self.processed_references = set()
        self.consumed_approvals = set()
        self.events = []

    def apply_credit(self, event, now=None):
        now = now or datetime.now(timezone.utc)
        reference = str(event.get("reference", ""))
        approval_id = str(event.get("approval_id", ""))
        account_id = str(event.get("account_id", ""))
        try:
            amount = Decimal(str(event.get("amount", "")))
        except (InvalidOperation, ValueError):
            return self._reject(reference, "INVALID_AMOUNT")

        if not reference:
            return self._reject(reference, "MISSING_REFERENCE")
        if reference in self.processed_references:
            return self._reject(reference, "DUPLICATE_REFERENCE")
        if not amount.is_finite() or amount <= 0:
            return self._reject(reference, "NON_POSITIVE_OR_INVALID_AMOUNT")

        approval = self.approvals.get(approval_id)
        if approval is None:
            return self._reject(reference, "APPROVAL_NOT_FOUND")
        if approval_id in self.consumed_approvals:
            return self._reject(reference, "APPROVAL_ALREADY_USED")
        if approval.account_id != account_id:
            return self._reject(reference, "ACCOUNT_MISMATCH")
        try:
            approved_amount = Decimal(approval.amount)
            expiry = datetime.fromisoformat(approval.expires_at.replace("Z", "+00:00"))
        except (InvalidOperation, ValueError):
            return self._reject(reference, "INVALID_APPROVAL_RECORD")
        if now > expiry:
            return self._reject(reference, "APPROVAL_EXPIRED")
        if amount != approved_amount:
            return self._reject(reference, "AMOUNT_MISMATCH")
        if account_id not in self.balances:
            return self._reject(reference, "UNKNOWN_TEST_ACCOUNT")

        self.balances[account_id] += amount
        self.processed_references.add(reference)
        self.consumed_approvals.add(approval_id)
        result = {"reference": reference, "decision": "ACCEPTED", "reason": "VALID_SYNTHETIC_APPROVAL", "balance": str(self.balances[account_id])}
        self.events.append(result)
        return result

    def _reject(self, reference, reason):
        result = {"reference": reference, "decision": "REJECTED", "reason": reason}
        self.events.append(result)
        return result


def demo_report():
    now = datetime.now(timezone.utc)
    approval = Approval(
        approval_id="APPROVAL-TEST-001",
        account_id="TEST-ACCOUNT-001",
        amount="50.00",
        expires_at=(now + timedelta(minutes=10)).isoformat()
    )
    ledger = SandboxLedger([approval])
    scenarios = [
        {"reference": "SIM-001", "approval_id": "APPROVAL-TEST-001", "account_id": "TEST-ACCOUNT-001", "amount": "50.00"},
        {"reference": "SIM-002", "approval_id": "UNKNOWN", "account_id": "TEST-ACCOUNT-001", "amount": "50.00"},
        {"reference": "SIM-001", "approval_id": "APPROVAL-TEST-001", "account_id": "TEST-ACCOUNT-001", "amount": "50.00"},
        {"reference": "SIM-004", "approval_id": "APPROVAL-TEST-001", "account_id": "TEST-ACCOUNT-002", "amount": "50.00"},
        {"reference": "SIM-005", "approval_id": "APPROVAL-TEST-001", "account_id": "TEST-ACCOUNT-001", "amount": "-10.00"}
    ]
    results = [ledger.apply_credit(item, now=now) for item in scenarios]
    return {
        "environment": "LOCAL_SYNTHETIC_ONLY",
        "network_access": False,
        "real_accounts_accessed": False,
        "results": results,
        "balances": {key: str(value) for key, value in ledger.balances.items()}
    }


if __name__ == "__main__":
    print(json.dumps(demo_report(), indent=2))
