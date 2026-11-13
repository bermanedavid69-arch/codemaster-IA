import unittest

from gpu_training import gpu_training_status, read_gpu_config


class GPUTrainingTests(unittest.TestCase):
    def test_default_plan_is_free_and_capped(self):
        config = read_gpu_config()
        self.assertEqual(config["daily_target_hours"], 3)
        self.assertEqual(config["max_cost"], 0)
        self.assertFalse(config["automatic_launch"])
        self.assertFalse(config["automatic_paid_fallback"])

    def test_status_never_claims_training_started(self):
        status = gpu_training_status()
        self.assertFalse(status["safety"]["training_started"])
        self.assertFalse(status["safety"]["paid_resources_allowed"])
        self.assertEqual(status["weekly_target_hours"], 21)
        self.assertFalse(any(p.get("automatic_launch_supported_in_this_build") for p in status["providers"]))


if __name__ == "__main__":
    unittest.main()
