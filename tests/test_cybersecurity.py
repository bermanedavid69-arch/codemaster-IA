import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import cybersecurity
import security


class CybersecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.root.mkdir()
        self.patch = patch.object(security, "WORKSPACE_DIR", self.root)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_hash_workspace_file_is_read_only(self):
        target = self.root / "sample.txt"
        target.write_text("CodeMaster", encoding="utf-8")
        result = cybersecurity.hash_workspace_file("sample.txt")
        self.assertEqual(result["algorithm"], "SHA-256")
        self.assertEqual(result["size_bytes"], len("CodeMaster"))
        self.assertTrue(target.exists())
        self.assertTrue(result["read_only"])

    def test_hash_rejects_path_outside_workspace(self):
        with self.assertRaises(security.WorkspaceAccessError):
            cybersecurity.hash_workspace_file("../outside.txt")

    def test_hash_rejects_missing_file(self):
        with self.assertRaises(ValueError):
            cybersecurity.hash_workspace_file("missing.txt")

    @patch.object(cybersecurity.platform, "system", return_value="Linux")
    def test_local_audit_reports_unsupported_platform(self, _mock_system):
        result = cybersecurity.audit_local_security()
        self.assertEqual(result["status"], "unsupported")


if __name__ == "__main__":
    unittest.main()
