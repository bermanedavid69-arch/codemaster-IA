import unittest
from promote_best_model import compare, decide


class BestModelComparisonTests(unittest.TestCase):
    def setUp(self):
        self.champion = {
            "base_model": "Qwen/Qwen2.5-1.5B-Instruct",
            "eval_dataset_sha256": "same-fixed-eval-split",
            "eval_loss": 2.10,
        }

    def test_incomplete_training_is_never_promoted(self):
        candidate = dict(self.champion, training_complete=False)
        accepted, reason = decide(candidate, None)
        self.assertFalse(accepted)
        self.assertEqual(reason, "training_incomplete_checkpoint_saved_for_resume")

    def test_completed_training_can_be_compared(self):
        candidate = dict(self.champion, training_complete=True)
        accepted, reason = decide(candidate, None)
        self.assertTrue(accepted)
        self.assertEqual(reason, "initial_champion")

    def test_first_valid_candidate_becomes_initial_champion(self):
        candidate = dict(self.champion)
        accepted, reason = compare(candidate, None)
        self.assertTrue(accepted)
        self.assertEqual(reason, "initial_champion")

    def test_lower_loss_candidate_is_promoted(self):
        candidate = dict(self.champion, eval_loss=2.00)
        accepted, reason = compare(candidate, self.champion)
        self.assertTrue(accepted)
        self.assertEqual(reason, "candidate_has_lower_eval_loss")

    def test_worse_candidate_is_rejected(self):
        candidate = dict(self.champion, eval_loss=2.20)
        accepted, _ = compare(candidate, self.champion)
        self.assertFalse(accepted)

    def test_different_eval_split_is_not_comparable(self):
        candidate = dict(self.champion, eval_dataset_sha256="different")
        accepted, reason = compare(candidate, self.champion)
        self.assertFalse(accepted)
        self.assertEqual(reason, "evaluation_set_changed_requires_controlled_benchmark")

    def test_different_base_model_is_not_comparable(self):
        candidate = dict(self.champion, base_model="different-base")
        accepted, reason = compare(candidate, self.champion)
        self.assertFalse(accepted)
        self.assertEqual(reason, "base_model_mismatch_requires_controlled_benchmark")

    def test_missing_metric_is_rejected(self):
        candidate = dict(self.champion)
        candidate.pop("eval_loss")
        accepted, _ = compare(candidate, self.champion)
        self.assertFalse(accepted)


if __name__ == "__main__":
    unittest.main()
