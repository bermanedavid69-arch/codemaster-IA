import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import actions
import security


class SupervisedActionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.root.mkdir()
        self.data = Path(self.temp.name) / "data"
        self.db = self.data / "test.db"
        self.patches = [
            patch.object(security, "WORKSPACE_DIR", self.root),
            patch.object(actions, "DB_PATH", self.db),
            patch.object(actions, "DATA_DIR", self.data),
        ]
        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in reversed(self.patches):
            item.stop()
        self.temp.cleanup()

    def test_preview_does_not_modify_file_then_apply_and_rollback(self):
        target = self.root / "hello.txt"
        target.write_text("old\n", encoding="utf-8")
        preview = actions.preview_write("hello.txt", "new\n")
        self.assertEqual(target.read_text(encoding="utf-8"), "old\n")
        self.assertIn("-old", preview["diff"])
        applied = actions.apply_write(preview["confirmation_token"])
        self.assertEqual(applied["status"], "applied")
        self.assertEqual(target.read_text(encoding="utf-8"), "new\n")
        rolled = actions.rollback_write(preview["action_id"])
        self.assertEqual(rolled["status"], "rolled_back")
        self.assertEqual(target.read_text(encoding="utf-8"), "old\n")

    def test_confirmation_is_one_time(self):
        preview = actions.preview_write("new.txt", "hello")
        actions.apply_write(preview["confirmation_token"])
        with self.assertRaises(actions.ActionError):
            actions.apply_write(preview["confirmation_token"])

    def test_detects_change_after_preview(self):
        target = self.root / "file.txt"
        target.write_text("first", encoding="utf-8")
        preview = actions.preview_write("file.txt", "second")
        target.write_text("changed externally", encoding="utf-8")
        with self.assertRaises(actions.ActionError):
            actions.apply_write(preview["confirmation_token"])

    def test_rejects_path_outside_workspace(self):
        with self.assertRaises((actions.ActionError, security.WorkspaceAccessError)):
            actions.preview_write("../outside.txt", "bad")

    def test_new_file_can_be_created_and_rolled_back(self):
        preview = actions.preview_write("new.md", "# Hello")
        actions.apply_write(preview["confirmation_token"])
        self.assertTrue((self.root / "new.md").exists())
        actions.rollback_write(preview["action_id"])
        self.assertFalse((self.root / "new.md").exists())


if __name__ == "__main__":
    unittest.main()
