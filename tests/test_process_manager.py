import sys
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import process_manager


class ProcessManagerTests(unittest.TestCase):
    def test_process_inventory_parses_csv(self):
        result = Mock(returncode=0, stdout='"notepad.exe","1234","Console","1","12,000 K"\n', stderr="")
        with patch.object(process_manager.sys, "platform", "win32"):
            with patch.object(process_manager.shutil, "which", return_value="C:/Windows/System32/tasklist.exe"):
                with patch.object(process_manager.subprocess, "run", return_value=result) as run:
                    data = process_manager.list_processes()
        self.assertEqual(data["processes"][0]["name"], "notepad.exe")
        self.assertEqual(data["processes"][0]["pid"], 1234)
        self.assertFalse(run.call_args.kwargs["shell"])


if __name__ == "__main__":
    unittest.main()
