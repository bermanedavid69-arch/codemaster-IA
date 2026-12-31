import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).with_name("resource_hunter.py")
spec = importlib.util.spec_from_file_location("resource_hunter", MODULE)
hunter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hunter)


class ResourceHunterTests(unittest.TestCase):
    def test_driver_priority(self):
        config = {
            "priority": ["lightning", "kaggle"],
            "providers": [
                {"name": "kaggle", "command": ["echo"]},
                {"name": "other", "command": ["echo"]},
                {"name": "lightning", "command": ["echo"]},
            ],
        }
        self.assertEqual(
            [d.name for d in hunter.ordered_drivers(config)],
            ["lightning", "kaggle", "other"],
        )

    def test_atomic_state_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "state.json"
            hunter.write_json_atomic(path, {"active": None, "history": []})
            self.assertEqual(hunter.read_json(path, {}), {"active": None, "history": []})

    def test_missing_state_uses_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "missing.json"
            self.assertEqual(hunter.read_json(path, {"history": []}), {"history": []})

    def test_lock_blocks_duplicate_process(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "hunter.lock"
            with hunter.ProcessLock(path):
                with self.assertRaises(hunter.HunterError):
                    hunter.ProcessLock(path).__enter__()


if __name__ == "__main__":
    unittest.main()
