import json
import tempfile
import unittest
from pathlib import Path

from check_dataset_quality import validate_quality, TRAIN_FILES


class DatasetQualityTests(unittest.TestCase):
    def _write_corpus(self, root: Path, unique_answers: int) -> None:
        data_dir = root / "data"
        data_dir.mkdir()
        rows = []
        for index in range(1000):
            answer_id = index % unique_answers
            rows.append({
                "messages": [
                    {"role": "user", "content": f"Question distincte numéro {index} ?"},
                    {"role": "assistant", "content": f"Réponse détaillée numéro {answer_id}."},
                ]
            })
        (data_dir / TRAIN_FILES[0]).write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\\n" for row in rows),
            encoding="utf-8",
        )
        for filename in TRAIN_FILES[1:]:
            (data_dir / filename).write_text("", encoding="utf-8")

    def test_accepts_varied_assistant_answers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_corpus(root, unique_answers=250)
            result = validate_quality(root / "data")
            self.assertTrue(result["passed"])
            self.assertEqual(result["unique_assistant_ratio"], 0.25)

    def test_rejects_repetitive_assistant_answers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._write_corpus(root, unique_answers=10)
            with self.assertRaisesRegex(ValueError, "Qualité insuffisante"):
                validate_quality(root / "data")


if __name__ == "__main__":
    unittest.main()
