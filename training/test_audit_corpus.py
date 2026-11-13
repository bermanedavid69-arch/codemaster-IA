import json
import tempfile
import unittest
from pathlib import Path

from audit_corpus import audit


class CorpusAuditTests(unittest.TestCase):
    def write_jsonl(self, path: Path, rows: list[dict]) -> None:
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )

    def example(self, prompt: str, answer: str) -> dict:
        return {
            "messages": [
                {"role": "user", "content": prompt},
                {"role": "assistant", "content": answer},
            ]
        }

    def test_detects_identical_files_and_duplicate_examples(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rows = [
                self.example("Explique le DNS.", "Le DNS traduit les noms en adresses IP."),
                self.example("Explique le TLS.", "TLS protège les communications."),
            ]
            self.write_jsonl(root / "train.jsonl", rows)
            self.write_jsonl(root / "train_copy.jsonl", rows)

            result = audit(root)

            self.assertEqual(result["files_scanned"], 2)
            self.assertEqual(result["valid_examples"], 4)
            self.assertEqual(len(result["exact_duplicate_files"]), 1)
            self.assertEqual(len(result["exact_duplicate_conversations"]), 2)
            self.assertFalse(result["mutated_source_files"])

    def test_detects_invalid_jsonl_records(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "bad.jsonl").write_text(
                '{"messages":[{"role":"user","content":"Salut"},'
                '{"role":"assistant","content":"Bonjour"}]}\n'
                '{"messages":[{"role":"assistant","content":"Réponse"}]}\n'
                '{invalid json}\n',
                encoding="utf-8",
            )

            result = audit(root)

            self.assertEqual(result["valid_examples"], 1)
            self.assertEqual(result["invalid_examples"], 2)

    def test_detects_duplicate_prompts_and_near_candidates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rows = [
                self.example("Explique comment fonctionne le protocole DNS dans un réseau local.", "Réponse A."),
                self.example("Explique comment fonctionne le protocole DNS dans un réseau local ?", "Réponse B."),
            ]
            self.write_jsonl(root / "train.jsonl", rows)

            result = audit(root)

            self.assertEqual(len(result["duplicate_prompts"]), 0)
            self.assertGreaterEqual(len(result["near_duplicate_prompt_candidates"]), 1)


if __name__ == "__main__":
    unittest.main()
