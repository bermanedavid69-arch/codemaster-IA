import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import security
from security import WorkspaceAccessError, resolve_workspace_path


class WorkspaceSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.patch = patch.object(security, "WORKSPACE_DIR", self.root)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_accepts_file_inside_workspace(self):
        target = self.root / "notes.txt"
        target.write_text("hello", encoding="utf-8")
        self.assertEqual(resolve_workspace_path("notes.txt"), target.resolve())

    def test_rejects_parent_traversal(self):
        with self.assertRaises(WorkspaceAccessError):
            resolve_workspace_path("../outside.txt")

    def test_rejects_environment_file(self):
        with self.assertRaises(WorkspaceAccessError):
            resolve_workspace_path(".env")

    def test_rejects_private_key_extension(self):
        with self.assertRaises(WorkspaceAccessError):
            resolve_workspace_path("private.pem")

    def test_rejects_symlink_outside_workspace(self):
        outside = self.root.parent / (self.root.name + "-outside.txt")
        outside.write_text("secret", encoding="utf-8")
        link = self.root / "external.txt"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Création de lien symbolique non autorisée sur cet environnement")
        try:
            with self.assertRaises(WorkspaceAccessError):
                resolve_workspace_path("external.txt")
        finally:
            outside.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
