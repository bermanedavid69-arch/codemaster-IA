import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import tasks


class TaskTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(tasks, "DB_PATH", Path(self.temp.name) / "tasks.db")
        self.patch.start()
        tasks.initialize_tasks()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_task_survives_read_and_steps_complete(self):
        task = tasks.create_task("Build", "Build a feature", ["Inspect", "Implement"])
        self.assertEqual(task["status"], "pending")
        task = tasks.update_step(task["id"], 1, "completed", "Inspected")
        self.assertEqual(task["status"], "in_progress")
        task = tasks.update_step(task["id"], 2, "completed", "Done")
        self.assertEqual(task["status"], "completed")
        self.assertEqual(len(task["steps"]), 2)

    def test_rejects_empty_plan(self):
        with self.assertRaises(ValueError):
            tasks.create_task("Build", "Goal", [])


if __name__ == "__main__":
    unittest.main()
