import unittest
from unittest.mock import MagicMock

from cvna.accelerator import CVNAAccelerator


class CVNAAcceleratorTests(unittest.TestCase):
    def make_torch(self):
        torch = MagicMock()
        torch.device.return_value = "cpu"
        torch.backends.mkldnn.enabled = False
        torch.nn.functional.scaled_dot_product_attention = MagicMock(return_value="attention")
        return torch

    def test_device_uses_cpu_and_reports_logical_accelerator(self):
        torch = self.make_torch()
        profile = {
            "processor": "Test CPU",
            "physical_cores": 8,
            "logical_cores": 16,
            "avx2": True,
            "bf16_cpu": False,
        }
        device = CVNAAccelerator(torch, profile, threads=4)
        self.assertEqual(device.device, "cpu")
        self.assertEqual(device.info.backend, "cpu")
        self.assertEqual(device.info.threads, 4)
        self.assertFalse(device.info.bf16)

    def test_matmul_and_attention_dispatch_through_command_interface(self):
        torch = self.make_torch()
        profile = {
            "processor": "Test CPU",
            "physical_cores": 4,
            "logical_cores": 8,
            "avx2": True,
            "bf16_cpu": True,
        }
        device = CVNAAccelerator(torch, profile, threads=2)
        torch.matmul.return_value = "matrix"
        self.assertEqual(device.matmul("a", "b"), "matrix")
        self.assertEqual(device.attention("q", "k", "v"), "attention")
        self.assertEqual(device.report()["commands_executed"], 2)


if __name__ == "__main__":
    unittest.main()
