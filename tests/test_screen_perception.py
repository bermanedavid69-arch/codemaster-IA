import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import screen_perception


class ScreenPerceptionTests(unittest.TestCase):
    def test_capture_is_windows_only(self):
        with patch.object(screen_perception.sys, "platform", "linux"):
            with self.assertRaisesRegex(RuntimeError, "uniquement sous Windows"):
                screen_perception.inspect_screen(include_image=False)


if __name__ == "__main__":
    unittest.main()
