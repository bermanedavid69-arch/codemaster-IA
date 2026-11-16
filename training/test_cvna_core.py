import unittest
from unittest.mock import patch

from cvna.core import tune_cpu_core


class FakeBackend:
    class mkldnn:
        enabled = False
        @staticmethod
        def is_available():
            return True


class FakeTorch:
    backends = FakeBackend()
    def __init__(self):
        self.threads = 1
    def set_num_threads(self, value):
        self.threads = value


class CVNAVirtualCoreTests(unittest.TestCase):
    @patch("cvna.core._matrix_trial", side_effect=[(0.4, 10.0), (0.3, 15.0), (0.2, 20.0), (0.1, 30.0)])
    def test_selects_fastest_measured_thread_count(self, trial):
        fake = FakeTorch()
        with patch("cvna.profile._cpu_flags", return_value={"avx2", "avx512_bf16"}):
            profile = tune_cpu_core(fake, {"physical_cores": 4, "logical_cores": 8})
        self.assertEqual(profile.selected_threads, 4)
        self.assertEqual(fake.threads, 4)
        self.assertTrue(profile.onednn_available)
        self.assertTrue(profile.bf16_acceleration)
        self.assertEqual(profile.measured_gflops, 30.0)


if __name__ == "__main__":
    unittest.main()
