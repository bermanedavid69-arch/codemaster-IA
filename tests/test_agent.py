import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import actions
import agent
import security


class AgentToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.root.mkdir()
        self.data = Path(self.temp.name) / "data"
        self.patches = [
            patch.object(security, "WORKSPACE_DIR", self.root),
            patch.object(actions, "DB_PATH", self.data / "test.db"),
            patch.object(actions, "DATA_DIR", self.data),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_read_tool_only_reads_workspace_file(self):
        (self.root / "info.txt").write_text("local info", encoding="utf-8")
        result = agent._dispatch("read_workspace_file", {"path": "info.txt"})
        self.assertEqual(result["content"], "local info")

    def test_write_tool_only_prepares_preview(self):
        result = agent._dispatch(
            "preview_file_write",
            {"path": "draft.md", "content": "# Draft"}
        )
        self.assertTrue(result["requires_confirmation"])
        self.assertFalse((self.root / "draft.md").exists())
        self.assertIn("confirmation_token", result)

    @patch("agent.audit_local_security", return_value={"status": "completed", "read_only": True})
    def test_cybersecurity_audit_tool_is_read_only(self, mock_audit):
        result = agent._dispatch("audit_local_cybersecurity", {})
        self.assertTrue(result["read_only"])
        mock_audit.assert_called_once_with()

    @patch("agent.hash_workspace_file", return_value={"algorithm": "SHA-256"})
    def test_hash_tool_dispatches_workspace_path(self, mock_hash):
        result = agent._dispatch("hash_workspace_file", {"path": "report.txt"})
        self.assertEqual(result["algorithm"], "SHA-256")
        mock_hash.assert_called_once_with("report.txt")

    def test_unknown_tool_is_rejected(self):
        with self.assertRaises(ValueError):
            agent._dispatch("run_shell", {"command": "whoami"})


if __name__ == "__main__":
    unittest.main()
