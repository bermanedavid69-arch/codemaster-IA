import unittest

from validate_corpus_batch import audit_records


def make_item(
    item_id="mm-0001",
    prompt="Une passerelle Mobile Money reçoit des notifications retardées après une panne réseau. Comment diagnostiquer la divergence entre l'état transactionnel et le journal comptable ?",
    answer="Commence par figer une fenêtre temporelle et préserver les journaux horodatés en UTC. Compare les identifiants de transaction synthétiques entre la passerelle, l'agrégateur et le grand livre. Sépare les événements reçus, acceptés, comptabilisés et réglés. Vérifie les clés d'idempotence, les accusés de réception et les files de reprise sans rejouer de paiements réels. Réconcilie ensuite les écarts dans un environnement contrôlé, documente les causes et ajoute des alertes sur les retards et les événements orphelins.",
):
    return {
        "id": item_id,
        "domain": "mobile_money_security",
        "difficulty": "advanced",
        "task": "incident_analysis",
        "authorization_scope": "defensive_or_explicitly_authorized",
        "source_type": "original_synthetic",
        "split": "train_candidate",
        "scenario": "Un opérateur régional observe des événements de paiement asynchrones après une indisponibilité partielle du réseau.",
        "provenance": {"type": "synthetic", "method": "scénario original rédigé pour un laboratoire défensif"},
        "tags": ["mobile-money", "callbacks", "reconciliation"],
        "messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer},
        ],
    }


def entry(item, path="candidate.jsonl", line=1):
    return {"item": item, "path": path, "line": line}


class CorpusBatchAuditTests(unittest.TestCase):
    def test_valid_candidate_passes(self):
        report = audit_records([entry(make_item())], [], expected_count=1)
        self.assertTrue(report["passed"])
        self.assertEqual(report["valid_candidate_rows"], 1)

    def test_missing_metadata_is_rejected(self):
        item = make_item()
        del item["scenario"]
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["all_candidate_rows_valid"])
        self.assertIn("missing_fields:scenario", report["invalid_candidate_rows"][0]["error"])

    def test_duplicate_ids_are_rejected(self):
        first = make_item("same-id")
        second = make_item(
            "same-id",
            prompt="Un centre de supervision reçoit une alerte de certificat expirant sur une API bancaire. Quel plan de rotation et de validation appliquer ?",
            answer="Établis d'abord l'inventaire des certificats, leurs propriétaires, chaînes de confiance et dépendances. Prépare un certificat de remplacement dans le coffre de clés, vérifie la chaîne complète en préproduction, puis déploie par étapes avec surveillance des erreurs TLS et un retour arrière documenté.",
        )
        report = audit_records([entry(first, line=1), entry(second, line=2)], [], expected_count=2)
        self.assertFalse(report["checks"]["unique_ids_within_candidate"])
        self.assertEqual(report["duplicate_ids"], ["same-id"])

    def test_exact_prompt_duplicate_against_reference_is_rejected(self):
        candidate = make_item()
        reference = make_item("legacy-id")
        report = audit_records([entry(candidate)], [entry(reference, "reference.jsonl")], expected_count=1)
        self.assertFalse(report["checks"]["no_exact_prompt_answer_or_conversation_duplicates"])
        self.assertEqual(len(report["exact_duplicates"]["prompt"]), 1)

    def test_near_duplicate_is_detected_across_files(self):
        candidate = make_item(
            "candidate-2",
            prompt="Une passerelle Mobile Money reçoit des notifications retardées après une panne réseau. Comment diagnostiquer la divergence entre l'état transactionnel et le journal comptable sans interrompre le service ?",
            answer="Commence par figer une fenêtre temporelle et préserver les journaux horodatés en UTC. Compare les identifiants de transaction synthétiques entre la passerelle, l'agrégateur et le grand livre. Sépare les événements reçus, acceptés, comptabilisés et réglés. Vérifie les clés d'idempotence, les accusés de réception et les files de reprise sans rejouer de paiements réels. Réconcilie ensuite les écarts dans un environnement contrôlé, documente les causes et ajoute des alertes sur les retards et les événements orphelins.",
        )
        reference = make_item(
            "reference-2",
            prompt="Une passerelle Mobile Money reçoit des notifications retardées après une panne réseau. Comment diagnostiquer la divergence entre l'état transactionnel et le journal comptable ?",
            answer="Commence par figer une fenêtre temporelle et préserver les journaux horodatés en UTC. Compare les identifiants de transaction synthétiques entre la passerelle, l'agrégateur et le grand livre. Sépare les événements reçus, acceptés, comptabilisés et réglés. Vérifie les clés d'idempotence, les accusés de réception et les files de reprise sans rejouer de paiements réels. Réconcilie ensuite les écarts dans un environnement contrôlé, documente les causes et ajoute des alertes sur les retards et les événements orphelins.",
        )
        report = audit_records([entry(candidate)], [entry(reference, "other-series.jsonl")], expected_count=1)
        self.assertGreaterEqual(report["near_duplicate_counts"].get("prompt", 0), 1)
        self.assertFalse(report["checks"]["no_near_duplicates_at_threshold"])

    def test_invalid_reference_prevents_full_pass(self):
        candidate = make_item()
        malformed_reference = {"messages": [{"role": "user", "content": "broken"}]}
        report = audit_records([entry(candidate)], [entry(malformed_reference, "bad-reference.jsonl")], expected_count=1)
        self.assertFalse(report["checks"]["reference_scan_complete"])
        self.assertFalse(report["passed"])

    def test_secret_indicator_blocks_candidate(self):
        item = make_item()
        item["messages"][1]["content"] += " Contact de test: analyste@example.org"
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["no_secret_indicators"])
        self.assertEqual(report["secret_indicators"][0]["indicator"], "email")

    def test_secret_indicator_in_scenario_blocks_candidate(self):
        item = make_item()
        item["scenario"] += " Contact de test: analyste@example.org"
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["no_secret_indicators"])
        self.assertEqual(report["secret_indicators"][0]["indicator"], "email")

    def test_manual_security_review_flag_in_scenario_blocks_candidate(self):
        item = make_item()
        item["scenario"] += " Le signalement évoque une interception d'OTP à examiner en revue défensive."
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["no_manual_security_review_flags"])
        self.assertEqual(
            report["manual_security_review_flags"][0]["indicator"],
            "credential_or_otp_abuse",
        )

    def test_train_split_is_rejected_for_candidates(self):
        item = make_item()
        item["split"] = "train"
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["all_candidate_rows_valid"])
        self.assertEqual(report["invalid_candidate_rows"][0]["error"], "candidate_split_must_be_train_candidate")

    def test_noncanonical_difficulty_is_rejected(self):
        item = make_item()
        item["difficulty"] = "beginner"
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["all_candidate_rows_valid"])
        self.assertEqual(report["invalid_candidate_rows"][0]["error"], "invalid_difficulty")

    def test_all_canonical_difficulties_are_accepted(self):
        for difficulty in ("foundational", "intermediate", "advanced", "expert"):
            with self.subTest(difficulty=difficulty):
                item = make_item()
                item["difficulty"] = difficulty
                report = audit_records([entry(item)], [], expected_count=1)
                self.assertTrue(report["checks"]["all_candidate_rows_valid"])

    def test_invalid_role_sequence_is_rejected(self):
        item = make_item()
        item["messages"][1]["role"] = "user"
        report = audit_records([entry(item)], [], expected_count=1)
        self.assertFalse(report["checks"]["all_candidate_rows_valid"])


if __name__ == "__main__":
    unittest.main()
