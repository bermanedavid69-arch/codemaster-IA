import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import app_manager


class AppManagerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "Programs"
        (self.root / "Utilities").mkdir(parents=True)
        (self.root / "Utilities" / "Calculator.lnk").write_bytes(b"shortcut")
        self.env = {
            "APPDATA": str(Path(self.temp.name) / "Roaming"),
            "PROGRAMDATA": str(Path(self.temp.name) / "ProgramData")
        }
        Path(self.env["APPDATA"], "Microsoft", "Windows", "Start Menu", "Programs").mkdir(parents=True)
        self.user_root = Path(self.env["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs"
        (self.user_root / "Utilities").mkdir()
        (self.user_root / "Utilities" / "Calculator.lnk").write_bytes(b"shortcut")

    def tearDown(self):
        self.temp.cleanup()

    def test_lists_and_resolves_start_menu_shortcuts(self):
        with patch.object(app_manager.sys, "platform", "win32"):
            with patch.dict(os.environ, self.env, clear=False):
                data = app_manager.list_installed_apps()
                self.assertEqual(data["applications"][0]["name"], "Calculator")
                shortcut, name = app_manager.resolve_installed_app(data["applications"][0]["app_id"])
        self.assertEqual(name, "Calculator")
        self.assertTrue(shortcut.is_file())

    def test_rejects_invalid_app_id(self):
        with patch.object(app_manager.sys, "platform", "win32"):
            with self.assertRaises(ValueError):
                app_manager.resolve_installed_app("../not-an-id")


if __name__ == "__main__":
    unittest.main()
