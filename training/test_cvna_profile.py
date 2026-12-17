import unittest
from unittest.mock import patch

from cvna.profile import inspect_resources


class CVNAProfileTests(unittest.TestCase):
    @patch("cvna.profile._memory_bytes", return_value=32 * 1024**3)
    @patch("cvna.profile._physical_cores", return_value=8)
    @patch("cvna.profile.os.cpu_count", return_value=16)
    @patch("cvna.profile._cpu_flags", return_value={"avx2", "avx512_bf16"})
    def test_high_memory_cpu_is_eligible(self, flags, logical, physical, memory):
        report = inspect_resources()
        self.assertTrue(report["cpu_training_eligible"])
        self.assertTrue(report["bf16_cpu"])
        self.assertEqual(report["physical_cores"], 8)

    @patch("cvna.profile._memory_bytes", return_value=4 * 1024**3)
    @patch("cvna.profile._physical_cores", return_value=4)
    @patch("cvna.profile.os.cpu_count", return_value=4)
    @patch("cvna.profile._cpu_flags", return_value={"avx2"})
    def test_low_memory_machine_is_rejected(self, flags, logical, physical, memory):
        report = inspect_resources()
        self.assertFalse(report["cpu_training_eligible"])
        self.assertFalse(report["bf16_cpu"])


if __name__ == "__main__":
    unittest.main()
