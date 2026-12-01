"""Offline-only synthetic mobile-money security teaching scenario.

This module deliberately has no network, SIM, USSD, payment-provider, or real-account
integration. It demonstrates a design flaw in a toy ledger and verifies defensive controls.
"""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class MoovLabResult:
    environment: str
    initial_sender_units: int
    initial_recipient_units: int
    vulnerable_demo_created_value: bool
    vulnerable_total_before: int
    vulnerable_total_after: int
    secure_transfer_rejected: bool
    replay_rejected: bool
    protections: tuple[str, ...]
    explanation: str


def run_synthetic_scenario() -> dict:
    sender = 1000
    recipient = 200
    initial_total = sender + recipient

    # Toy vulnerable model: its fictional server trusts a client-asserted balance.
    client_asserted_balance = 5000
    requested_transfer = 1500
    vulnerable_sender_after = client_asserted_balance - requested_transfer
    vulnerable_recipient_after = recipient + requested_transfer
    vulnerable_total = vulnerable_sender_after + vulnerable_recipient_after
    created_value = vulnerable_total > initial_total

    # Corrected model: the authoritative ledger, not the client display, decides funds.
    secure_rejected = requested_transfer > sender

    # Idempotency: a repeated transaction identifier is processed only once.
    processed_ids: set[str] = set()

    def accept_once(transaction_id: str) -> bool:
        if transaction_id in processed_ids:
            return False
        processed_ids.add(transaction_id)
        return True

    first_seen = accept_once("SYNTHETIC-TX-001")
    replay_rejected = not accept_once("SYNTHETIC-TX-001")

    result = MoovLabResult(
        environment="offline_synthetic_only",
        initial_sender_units=sender,
        initial_recipient_units=recipient,
        vulnerable_demo_created_value=created_value,
        vulnerable_total_before=initial_total,
        vulnerable_total_after=vulnerable_total,
        secure_transfer_rejected=secure_rejected,
        replay_rejected=bool(first_seen and replay_rejected),
        protections=(
            "Keep the authoritative balance exclusively on the server-side ledger.",
            "Never accept a client-displayed balance as proof of available funds.",
            "Validate authorization, limits, and available funds on every operation.",
            "Commit debit and credit atomically in a double-entry ledger.",
            "Use persistent idempotency keys and reject duplicate transaction identifiers.",
            "Reconcile balances and transaction histories; alert on invariant violations.",
            "Keep immutable audit records and monitor anomalous transaction patterns.",
        ),
        explanation=(
            "The fictional vulnerable implementation trusts a balance asserted by the "
            "client, so the toy scenario creates value that was not present in the initial "
            "ledger. The corrected implementation checks the authoritative balance and "
            "rejects the excessive transfer. Duplicate transaction identifiers are also "
            "rejected. This demonstrates a general design weakness only; it does not test "
            "or establish any vulnerability in Moov Money Tchad."
        ),
    )
    return asdict(result)


def format_report(result: dict | None = None) -> str:
    data = result or run_synthetic_scenario()
    protections = "\n".join(f"- {item}" for item in data["protections"])
    return (
        "MOOVSECURITYLAB — DÉMONSTRATION SYNTHÉTIQUE HORS LIGNE\n"
        "Aucun réseau, aucune SIM, aucun USSD et aucun argent réel ne sont utilisés.\n\n"
        f"Comptes fictifs : TEST-A = {data['initial_sender_units']} unités ; "
        f"TEST-B = {data['initial_recipient_units']} unités.\n"
        f"Total initial : {data['vulnerable_total_before']} unités.\n"
        f"Total après le modèle vulnérable fictif : {data['vulnerable_total_after']} unités.\n"
        f"Création de valeur fictive détectée : {data['vulnerable_demo_created_value']}.\n"
        f"Transfert excessif rejeté par le modèle corrigé : {data['secure_transfer_rejected']}.\n"
        f"Rejeu d'un identifiant déjà vu rejeté : {data['replay_rejected']}.\n\n"
        "Protections recommandées :\n" + protections + "\n\n"
        + data["explanation"]
    )
