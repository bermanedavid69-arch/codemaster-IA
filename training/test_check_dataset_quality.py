import json
import tempfile
import unittest
from pathlib import Path
from check_dataset_quality import validate_quality

def write_rows(path, rows):
    path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")

def row(i, answer=None):
    return {"messages": [
        {"role": "user", "content": f"Question unique {i}"},
        {"role": "assistant", "content": answer or f"Réponse détaillée {i}"},
    ]}

class DatasetQualityTests(unittest.TestCase):
    def _write(self, root, unique_answers=500, leak=False):
        data = root / "data"; data.mkdir()
        train = [row(i, f"Réponse {i % unique_answers}") for i in range(500)]
        evaluation = [row(1000 + i) for i in range(50)]
        if leak:
            evaluation[0] = row(0)
        write_rows(data / "train.jsonl", train)
        write_rows(data / "eval.jsonl", evaluation)
        return data

    def test_accepts_valid_pilot(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(validate_quality(self._write(Path(d)))["passed"])

    def test_rejects_low_answer_diversity(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "Diversité exacte"):
                validate_quality(self._write(Path(d), 100))

    def test_rejects_train_eval_prompt_leakage(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError, "Fuite train/eval"):
                validate_quality(self._write(Path(d), leak=True))

    def test_rejects_missing_eval(self):
        with tempfile.TemporaryDirectory() as d:
            data = self._write(Path(d))
            (data / "eval.jsonl").unlink()
            with self.assertRaises(FileNotFoundError):
                validate_quality(data)

if __name__ == "__main__":
    unittest.main()
