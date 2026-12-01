"""Offline-only payment security test harness using synthetic accounts.

No HTTP client, SIM, USSD, operator endpoint, or production integration exists here.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import hmac
import threading
from typing import Any


@dataclass
class Account:
    balance: int
    role: str = "customer"
    blocked: bool = False


class SandboxLedger:
    def __init__(self, balances: dict[str, int], max_transfer: int = 500):
        self.accounts = {name: Account(value) for name, value in balances.items()}
        self.max_transfer = max_transfer
        self.transactions: dict[str, dict[str, Any]] = {}
        self.events: list[dict[str, Any]] = []
        self._lock = threading.RLock()
        self._states: dict[str, str] = {}

    def transfer(
        self, tx_id: str, sender: str, recipient: str, amount: int,
        actor_role: str = "customer", fail_credit: bool = False,
    ) -> dict[str, Any]:
        with self._lock:
            if tx_id in self.transactions:
                self.events.append({"event": "duplicate_rejected", "tx": sha256(tx_id.encode()).hexdigest()[:12]})
                return {"ok": False, "reason": "duplicate", "replayed": True}
            if actor_role != "customer":
                return {"ok": False, "reason": "role_not_authorized"}
            if sender not in self.accounts or recipient not in self.accounts or sender == recipient:
                return {"ok": False, "reason": "invalid_account"}
            source, target = self.accounts[sender], self.accounts[recipient]
            if source.blocked or target.blocked:
                return {"ok": False, "reason": "account_blocked"}
            if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
                return {"ok": False, "reason": "invalid_amount"}
            if amount > self.max_transfer:
                return {"ok": False, "reason": "limit_exceeded"}
            if amount > source.balance:
                return {"ok": False, "reason": "insufficient_funds"}

            before_total = sum(account.balance for account in self.accounts.values())
            old_source, old_target = source.balance, target.balance
            try:
                source.balance -= amount
                if fail_credit:
                    raise RuntimeError("synthetic_credit_failure")
                target.balance += amount
            except Exception:
                source.balance, target.balance = old_source, old_target
                self.events.append({"event": "atomic_rollback", "tx": sha256(tx_id.encode()).hexdigest()[:12]})
                return {"ok": False, "reason": "rolled_back"}
            after_total = sum(account.balance for account in self.accounts.values())
            if after_total != before_total:
                source.balance, target.balance = old_source, old_target
                return {"ok": False, "reason": "ledger_invariant_violation"}

            self.transactions[tx_id] = {"sender": sender, "recipient": recipient, "amount": amount}
            self._states[tx_id] = "confirmed"
            self.events.append({"event": "transfer_confirmed", "tx": sha256(tx_id.encode()).hexdigest()[:12]})
            return {"ok": True, "reason": "confirmed"}

    def process_notification(self, tx_id: str, payload: str, signature: str, test_key: bytes) -> bool:
        expected = hmac.new(test_key, payload.encode(), "sha256").hexdigest()
        if not hmac.compare_digest(expected, signature):
            self.events.append({"event": "invalid_notification_signature"})
            return False
        if tx_id not in self.transactions:
            return False
        return True

    def transition(self, tx_id: str, next_state: str) -> bool:
        allowed = {
            "created": {"pending", "failed"},
            "pending": {"confirmed", "failed"},
            "confirmed": set(),
            "failed": set(),
        }
        current = self._states.get(tx_id)
        if current is None or next_state not in allowed.get(current, set()):
            return False
        self._states[tx_id] = next_state
        return True

    def reconcile(self, reference: dict[str, int]) -> list[str]:
        mismatches = []
        for name, expected in reference.items():
            if name not in self.accounts or self.accounts[name].balance != expected:
                mismatches.append(name)
        return mismatches

    def safe_audit_view(self) -> list[dict[str, Any]]:
        return [dict(event) for event in self.events]


def run_security_test_suite() -> dict[str, Any]:
    """Run deterministic defensive checks against fictional accounts only."""
    checks: list[dict[str, str]] = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"name": name, "status": "PASS" if passed else "FAIL", "detail": detail})

    ledger = SandboxLedger({"A": 1000, "B": 100, "C": 0}, max_transfer=500)
    before = sum(a.balance for a in ledger.accounts.values())
    ok = ledger.transfer("T-001", "A", "B", 200)["ok"]
    record("authoritative_balance_and_transfer", ok and ledger.accounts["A"].balance == 800, "Le registre serveur pilote le débit et le crédit.")

    replay = ledger.transfer("T-001", "A", "B", 200)
    record("idempotency_replay", not replay["ok"] and replay["reason"] == "duplicate" and ledger.accounts["B"].balance == 300, "La seconde présentation ne répète aucun effet.")

    negative = ledger.transfer("T-NEG", "A", "B", -1)
    zero = ledger.transfer("T-ZERO", "A", "B", 0)
    record("amount_validation", not negative["ok"] and not zero["ok"], "Les montants nuls et négatifs sont refusés.")

    over_limit = ledger.transfer("T-LIMIT", "A", "B", 501)
    record("transfer_limit", not over_limit["ok"] and over_limit["reason"] == "limit_exceeded", "La limite configurée est appliquée côté registre.")

    unauthorized = ledger.transfer("T-ROLE", "A", "B", 10, actor_role="agent")
    record("role_authorization", not unauthorized["ok"] and unauthorized["reason"] == "role_not_authorized", "Un rôle non autorisé ne peut pas initier le transfert.")

    rollback_before = (ledger.accounts["A"].balance, ledger.accounts["C"].balance)
    rollback = ledger.transfer("T-ROLLBACK", "A", "C", 50, fail_credit=True)
    rollback_after = (ledger.accounts["A"].balance, ledger.accounts["C"].balance)
    record("atomic_rollback", not rollback["ok"] and rollback_before == rollback_after, "Un échec de crédit restaure les deux soldes.")

    concurrency = SandboxLedger({"A": 100, "B": 0, "C": 0}, max_transfer=100)
    barrier = threading.Barrier(3)
    results: list[dict[str, Any]] = []
    def concurrent_transfer(tx: str, recipient: str) -> None:
        barrier.wait()
        results.append(concurrency.transfer(tx, "A", recipient, 80))
    t1 = threading.Thread(target=concurrent_transfer, args=("T-C1", "B"))
    t2 = threading.Thread(target=concurrent_transfer, args=("T-C2", "C"))
    t1.start(); t2.start(); barrier.wait(); t1.join(); t2.join()
    record("concurrent_overspend", sum(1 for result in results if result["ok"]) == 1 and concurrency.accounts["A"].balance == 20, "Une seule opération concurrente peut consommer le solde disponible.")

    key = b"synthetic-test-key"
    payload = "synthetic-notification"
    valid_sig = hmac.new(key, payload.encode(), "sha256").hexdigest()
    invalid_ok = ledger.process_notification("T-001", payload, "invalid", key)
    valid_ok = ledger.process_notification("T-001", payload, valid_sig, key)
    record("notification_signature", not invalid_ok and valid_ok, "Les notifications non authentifiées sont rejetées.")

    invalid_state = ledger.transition("T-001", "pending")
    record("state_transition", not invalid_state, "Une transaction confirmée ne revient pas à un état antérieur.")

    snapshot = {name: account.balance for name, account in ledger.accounts.items()}
    mismatches = ledger.reconcile(snapshot)
    record("ledger_reconciliation", not mismatches, "Les soldes du registre correspondent à l'instantané de référence.")

    audit = ledger.safe_audit_view()
    audit_safe = all(not any(secret in str(event).lower() for secret in ("pin", "otp", "password", "token")) for event in audit)
    record("audit_minimization", audit_safe, "Les événements ne contiennent que des métadonnées techniques expurgées.")

    total_after = sum(account.balance for account in ledger.accounts.values())
    record("value_conservation", total_after == before, "Le total des unités reste conservé après les transferts internes.")

    passed = sum(check["status"] == "PASS" for check in checks)
    return {
        "environment": "offline_synthetic_only",
        "network_access": False,
        "real_money": False,
        "checks_passed": passed,
        "checks_total": len(checks),
        "all_passed": passed == len(checks),
        "checks": checks,
        "limitations": [
            "Ces résultats valident uniquement le simulateur local et ses règles de démonstration.",
            "Ils ne prouvent aucune vulnérabilité ni conformité de Moov Money Tchad.",
            "Un test opérateur exige un sandbox neutralisé, des identifiants synthétiques et un périmètre écrit.",
        ],
    }


def format_security_test_report(result: dict[str, Any] | None = None) -> str:
    data = result or run_security_test_suite()
    lines = [
        "MOOVSECURITYLAB — SUITE DE TESTS SYNTHÉTIQUES HORS LIGNE",
        f"Résultat : {data['checks_passed']}/{data['checks_total']} contrôles réussis",
        "Réseau opérateur : aucun · Argent réel : aucun",
        "",
    ]
    for check in data["checks"]:
        lines.append(f"[{check['status']}] {check['name']} — {check['detail']}")
    lines.append("")
    lines.extend(f"Limite : {item}" for item in data["limitations"])
    return "\n".join(lines)
