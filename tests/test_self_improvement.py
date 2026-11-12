import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import self_improvement


class SelfImprovementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "repo"
        (self.root / "engine").mkdir(parents=True)
        (self.root / "tests").mkdir()
        self.source = self.root / "engine" / "agent.py"
        self.source.write_text("VALUE = 1\n", encoding="utf-8")
        self.db = Path(self.temp.name) / "data" / "test.db"
        self.patches = [
            patch.object(self_improvement, "ROOT_DIR", self.root),
            patch.object(self_improvement, "DB_PATH", self.db),
            patch.object(self_improvement, "_generate", return_value=("Amélioration de test", "VALUE = 2\n")),
            patch.object(self_improvement, "_git", return_value="")
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_prepare_does_not_modify_source_and_approval_applies_after_tests(self):
        proposal = self_improvement.prepare_improvement("Améliorer le test", "engine/agent.py")
        self.assertEqual(self.source.read_text(encoding="utf-8"), "VALUE = 1\n")
        self.assertTrue(proposal["requires_confirmation"])
        compile_result = Mock(returncode=0, stdout="", stderr="")
        test_result = Mock(returncode=0, stdout="Ran 1 test", stderr="OK")
        with patch.object(self_improvement.subprocess, "run", side_effect=[compile_result, test_result]):
            result = self_improvement.approve_improvement(proposal["confirmation_token"])
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["tests"], "passed")
        self.assertTrue(result["branch"].startswith("codemaster/auto-improve-"))
        self.assertEqual(self.source.read_text(encoding="utf-8"), "VALUE = 2\n")

    def test_failed_compilation_restores_original_source(self):
        proposal = self_improvement.prepare_improvement("Améliorer le test", "engine/agent.py")
        compile_result = Mock(returncode=1, stdout="", stderr="SyntaxError")
        with patch.object(self_improvement.subprocess, "run", return_value=compile_result):
            with self.assertRaisesRegex(self_improvement.ImprovementError, "Échec de compilation"):
                self_improvement.approve_improvement(proposal["confirmation_token"])
        self.assertEqual(self.source.read_text(encoding="utf-8"), "VALUE = 1\n")

    def test_protected_security_files_cannot_be_changed(self):
        with self.assertRaisesRegex(self_improvement.ImprovementError, "permissions"):
            self_improvement._safe_target("engine/permissions.py")

    def test_paths_outside_project_are_rejected(self):
        with self.assertRaises(self_improvement.ImprovementError):
            self_improvement._safe_target("../outside.py")


if __name__ == "__main__":
    unittest.main()
