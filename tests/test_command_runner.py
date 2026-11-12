import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))
import command_runner


class CommandPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch.object(command_runner, "DB_PATH", Path(self.temp.name) / "commands.db")
        self.patch.start()
        command_runner.initialize_commands()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_only_allowlisted_commands_can_be_previewed(self):
        with self.assertRaises(ValueError):
            command_runner.preview_command("run_shell", "whoami")

    def test_package_name_is_validated(self):
        with self.assertRaises(ValueError):
            command_runner.preview_command("install_python_package", "x; whoami")

    def test_confirmation_token_executes_only_the_approved_command_once(self):
        plan = command_runner.preview_command("python_version")
        self.assertTrue(plan["requires_confirmation"])
        result = command_runner.execute_approved(plan["confirmation_token"])
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["command"], "python_version")
        with self.assertRaises(ValueError):
            command_runner.execute_approved(plan["confirmation_token"])

    def test_confirmation_token_is_required(self):
        with self.assertRaises(ValueError):
            command_runner.execute_approved("not-a-valid-token")


if __name__ == "__main__":
    unittest.main()
