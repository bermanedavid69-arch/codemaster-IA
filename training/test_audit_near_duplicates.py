import json
import tempfile
import unittest
from pathlib import Path

from audit_near_duplicates import analyze, jaccard, normalize, token_set


def write_jsonl(path: Path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def row(prompt, answer, **metadata):
    return {
        **metadata,
        "messages": [
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": answer},
        ],
    }


class NearDuplicateAuditTests(unittest.TestCase):
    def test_normalization_removes_accents_and_case(self):
        self.assertEqual(normalize("Sécurité MOBILE"), normalize("securite mobile"))

    def test_jaccard_detects_template_reuse(self):
        left = token_set("Analyse le journal USSD, vérifie les états et documente les écarts.")
        right = token_set("Analyse le journal USSD, vérifie les états puis documente les écarts.")
        self.assertGreaterEqual(jaccard(left, right), 0.80)

    def test_audit_counts_exact_duplicates_across_files(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.jsonl"
            second = Path(directory) / "second.jsonl"
            sample = row("Question unique sur un webhook", "Réponse précise sur la signature HMAC.")
            write_jsonl(first, [sample])
            write_jsonl(second, [sample])
            report = analyze([first, second])
            self.assertEqual(report["valid_conversations"], 2)
            self.assertEqual(report["normalized_duplicate_summary_across_all_input_files"]["conversation_excess_occurrences"], 1)

    def test_missing_metadata_is_reported_without_rejecting_legacy_row(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.jsonl"
            write_jsonl(path, [row("Question historique", "Réponse historique")])
            report = analyze([path])
            self.assertEqual(report["valid_conversations"], 1)
            self.assertEqual(report["missing_metadata_fields"]["id"], 1)

    def test_pairwise_limit_is_incomplete_not_a_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "oversized.jsonl"
            write_jsonl(path, [row(f"Question {i}", f"Réponse technique {i}") for i in range(4)])
            report = analyze([path], max_rows_per_file=3)
            result = report["per_file"][0]["near_answer_pairs"]
            self.assertFalse(result["complete"])
            self.assertIsNone(result["pairs_at_or_above_threshold"])

    def test_invalid_json_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.jsonl"
            path.write_text("{not-json}\n", encoding="utf-8")
            report = analyze([path])
            self.assertEqual(report["invalid_rows"], 1)


if __name__ == "__main__":
    unittest.main()
