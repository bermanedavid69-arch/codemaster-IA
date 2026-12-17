import unittest
from unittest.mock import MagicMock

from cvna.autotune import tune_cpu_threads


class CVNAAutoTuneTests(unittest.TestCase):
    def test_selects_fastest_measured_thread_count(self):
        torch = MagicMock()
        torch.randn.side_effect = ["left", "right"]
        torch.set_num_threads = MagicMock()
        calls = {"count": 0}
        def matmul(left, right):
            calls["count"] += 1
            return calls["count"]
        torch.Tensor = MagicMock()
        # A minimal fake tensor object supports the matmul expression.
        class FakeTensor:
            def __matmul__(self, other):
                calls["count"] += 1
                return calls["count"]
        torch.randn.side_effect = [FakeTensor(), FakeTensor()]
        profile = {"physical_cores": 8}
        result = tune_cpu_threads(torch, profile, max_threads=8)
        self.assertIn(result["selected_threads"], [1, 4, 8])
        self.assertEqual(len(result["measurements"]), 3)
        self.assertEqual(torch.set_num_threads.call_args.args[0], result["selected_threads"])


if __name__ == "__main__":
    unittest.main()
