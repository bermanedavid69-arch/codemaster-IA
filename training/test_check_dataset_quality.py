import json
import tempfile
import unittest
from pathlib import Path
from check_dataset_quality import validate_quality, TRAIN_FILES
class DatasetQualityTests(unittest.TestCase):
    def _write(self, root, unique):
        data = root / "data"; data.mkdir()
        rows = [{"messages":[{"role":"user","content":f"Question {i}"},{"role":"assistant","content":f"Réponse {i % unique}"}]} for i in range(200)]
        (data / TRAIN_FILES[0]).write_text("".join(json.dumps(x,ensure_ascii=False)+"\n" for x in rows),encoding="utf-8")
        for name in TRAIN_FILES[1:]: (data/name).write_text("",encoding="utf-8")
    def test_accepts_more_than_fifty_percent(self):
        with tempfile.TemporaryDirectory() as d:
            self._write(Path(d),120); self.assertTrue(validate_quality(Path(d)/"data")["passed"])
    def test_rejects_exactly_fifty_percent(self):
        with tempfile.TemporaryDirectory() as d:
            self._write(Path(d),100)
            with self.assertRaisesRegex(ValueError,"Diversité insuffisante"): validate_quality(Path(d)/"data")
    def test_rejects_repetitive_answers(self):
        with tempfile.TemporaryDirectory() as d:
            self._write(Path(d),10)
            with self.assertRaisesRegex(ValueError,"Diversité insuffisante"): validate_quality(Path(d)/"data")
if __name__ == "__main__": unittest.main()
