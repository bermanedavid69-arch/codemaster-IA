import unittest
from pathlib import Path

from training.build_pilot_dataset import (
    MOOV_EVAL_FILE,
    MOOV_LAB_REF,
    MOOV_TRAIN_FILE,
    load_jsonl_text,
    messages_of,
    select_and_split,
)

ROOT = Path(__file__).resolve().parents[1]


class MoovCorpusIntegrationTests(unittest.TestCase):
    def test_builder_reads_moov_sources_from_dedicated_branch(self):
        self.assertEqual(MOOV_LAB_REF, "refs/remotes/origin/feature/moovsecuritylab-android")
        self.assertEqual(MOOV_TRAIN_FILE, "training/data/moov_security_lab/train.jsonl")
        self.assertEqual(MOOV_EVAL_FILE, "training/data/moov_security_lab/eval.jsonl")

    def test_mini_corpus_is_valid_and_train_eval_stay_separate(self):
        train_path = ROOT / MOOV_TRAIN_FILE
        eval_path = ROOT / MOOV_EVAL_FILE
        train_items = load_jsonl_text(train_path.read_text(encoding="utf-8"), str(train_path))
        eval_items = load_jsonl_text(eval_path.read_text(encoding="utf-8"), str(eval_path))
        self.assertEqual(len(train_items), 25)
        self.assertEqual(len(eval_items), 8)
        self.assertTrue(all(messages_of(item) for item in train_items + eval_items))

        train_rows, eval_rows, stats = select_and_split(
            [(item, MOOV_TRAIN_FILE) for item in train_items],
            [(item, MOOV_EVAL_FILE) for item in eval_items],
            excluded_hashes=set(),
            eval_percent=0,
        )
        self.assertEqual(len(train_rows), 25)
        self.assertEqual(len(eval_rows), 8)
        self.assertEqual(stats["train_eval_prompt_overlap"], 0)
        self.assertEqual(stats["candidate_records_seen"], 25)
        self.assertEqual(
            {row["metadata"]["source"] for row in train_rows},
            {MOOV_TRAIN_FILE},
        )
        self.assertEqual(
            {row["metadata"]["source"] for row in eval_rows},
            {MOOV_EVAL_FILE},
        )


if __name__ == "__main__":
    unittest.main()
