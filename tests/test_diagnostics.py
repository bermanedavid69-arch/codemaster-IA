import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

from diagnostics import run_diagnostic


class DiagnosticTests(unittest.TestCase):
    def test_python_version_is_available(self):
        result = run_diagnostic("python_version")
        self.assertEqual(result["status"], "ok")
        self.assertIn("Python", result["output"])

    def test_arbitrary_command_is_rejected(self):
        with self.assertRaises(ValueError):
            run_diagnostic("powershell -Command whoami")


if __name__ == "__main__":
    unittest.main()
