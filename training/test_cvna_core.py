import unittest
from types import SimpleNamespace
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
        self.matmul_calls = 0
        self.attention_calls = 0
        self.nn = SimpleNamespace(functional=SimpleNamespace(
            linear=lambda inputs, weights, bias=None: ("linear", inputs, weights, bias),
            scaled_dot_product_attention=self.attention,
        ))
    def set_num_threads(self, value):
        self.threads = value
    def matmul(self, left, right):
        self.matmul_calls += 1
        return ("matmul", left, right)
    def attention(self, query, key, value, **kwargs):
        self.attention_calls += 1
        return ("attention", query, key, value)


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

    @patch("cvna.core._matrix_trial", return_value=(0.1, 10.0))
    def test_virtual_core_dispatches_tensor_commands(self, trial):
        fake = FakeTorch()
        with patch("cvna.profile._cpu_flags", return_value={"avx2"}):
            from cvna.core import configure_virtual_core
            core, report = configure_virtual_core(fake, {"physical_cores": 2, "logical_cores": 4})
        self.assertEqual(core.matmul("a", "b"), ("matmul", "a", "b"))
        self.assertEqual(core.attention("q", "k", "v"), ("attention", "q", "k", "v"))
        self.assertEqual(core.report()["commands_executed"], 2)
        self.assertEqual(report["logical_device"], "CVNA-VirtualTensorCore")


if __name__ == "__main__":
    unittest.main()
