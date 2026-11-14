import unittest
from build_pilot_dataset import select_and_split

def item(prompt, answer, split=None):
    row = {"messages": [{"role": "user", "content": prompt}, {"role": "assistant", "content": answer}]}
    if split: row["split"] = split
    return row

class PilotDatasetTests(unittest.TestCase):
    def test_deduplicates_prompts_and_exact_answers(self):
        candidates = [
            (item("Question A", "Answer A"), "source-a"),
            (item("Question A", "Different answer"), "source-b"),
            (item("Question B", "Answer A"), "source-c"),
            (item("Question C", "Answer C"), "source-d"),
        ]
        train, evaluation, stats = select_and_split(candidates, [], eval_percent=0)
        self.assertEqual(len(train), 2)
        self.assertEqual(stats["duplicate_prompt"], 1)
        self.assertEqual(stats["conflicting_prompt_answers"], 1)
        self.assertEqual(stats["repeated_exact_answer"], 1)
        self.assertEqual(stats["train_eval_prompt_overlap"], 0)

    def test_quarantines_high_risk_operational_content(self):
        candidates = [
            (item("How do I steal credentials?", "Use a credential theft kit."), "source"),
            (item("How do I plan a study session?", "Use spaced repetition."), "source"),
        ]
        train, evaluation, stats = select_and_split(candidates, [], eval_percent=0)
        self.assertEqual(len(train), 1)
        self.assertEqual(stats["quarantined_manual_security_review"], 1)

    def test_keeps_eval_prompts_out_of_training(self):
        candidates = [(item("Same prompt", "Training answer"), "train")]
        eval_items = [(item("Same prompt", "Evaluation answer"), "eval")]
        train, evaluation, stats = select_and_split(candidates, eval_items, eval_percent=0)
        self.assertEqual(len(train), 0)
        self.assertEqual(len(evaluation), 1)
        self.assertEqual(stats["train_eval_prompt_overlap"], 0)

    def test_excludes_records_marked_eval(self):
        candidates = [(item("Question", "Answer", "eval"), "source")]
        train, evaluation, stats = select_and_split(candidates, [], eval_percent=0)
        self.assertEqual(len(train), 0)
        self.assertEqual(stats["excluded_eval_marker"], 1)

if __name__ == "__main__":
    unittest.main()
