import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import memory
import device_actions


class DeviceActionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_patch = mock.patch.object(memory, "DB_PATH", Path(self.temp_dir.name) / "test.db")
        self.db_patch.start()
        memory.initialize()

    def tearDown(self):
        self.db_patch.stop()
        self.temp_dir.cleanup()

    def test_unlock_request_asks_before_acting(self):
        with mock.patch.object(device_actions, "wake_android_screen") as wake:
            reply = device_actions.handle_device_action("conversation-1", "Peux-tu déverrouiller mon téléphone ?")
        self.assertIn("Veux-tu", reply)
        wake.assert_not_called()
        self.assertEqual(memory.get_pending_action("conversation-1"), "wake_android_screen")

    def test_yes_executes_only_the_pending_action(self):
        memory.set_pending_action("conversation-1", "wake_android_screen")
        with mock.patch.object(device_actions, "wake_android_screen", return_value="Écran réveillé.") as wake:
            reply = device_actions.handle_device_action("conversation-1", "Oui, vas-y.")
        self.assertEqual(reply, "Écran réveillé.")
        wake.assert_called_once_with()
        self.assertIsNone(memory.get_pending_action("conversation-1"))

    def test_no_cancels_without_action(self):
        memory.set_pending_action("conversation-1", "wake_android_screen")
        with mock.patch.object(device_actions, "wake_android_screen") as wake:
            reply = device_actions.handle_device_action("conversation-1", "Non.")
        self.assertIn("rien fait", reply)
        wake.assert_not_called()
        self.assertIsNone(memory.get_pending_action("conversation-1"))

    def test_yes_without_pending_action_does_nothing(self):
        with mock.patch.object(device_actions, "wake_android_screen") as wake:
            reply = device_actions.handle_device_action("conversation-1", "Oui.")
        self.assertIsNone(reply)
        wake.assert_not_called()

    def test_adb_launches_native_android_authentication(self):
        results = [
            SimpleNamespace(stdout="List of devices attached\nABC123\tdevice\n", stderr=""),
            SimpleNamespace(stdout="", stderr=""),
            SimpleNamespace(stdout="package:/data/app/com.codemaster.bridge/base.apk\n", stderr=""),
            SimpleNamespace(stdout="Starting: Intent\n", stderr=""),
        ]
        with mock.patch.object(device_actions, "_find_adb", return_value="adb"), \
             mock.patch.object(device_actions.subprocess, "run", side_effect=results) as run:
            reply = device_actions.wake_android_screen()
        self.assertIn("authentification sécurisée", reply)
        self.assertEqual(run.call_count, 4)
        self.assertIn(device_actions.BRIDGE_COMPONENT, run.call_args.args[0])

    def test_missing_bridge_only_wakes_screen(self):
        results = [
            SimpleNamespace(stdout="List of devices attached\nABC123\tdevice\n", stderr=""),
            SimpleNamespace(stdout="", stderr=""),
            SimpleNamespace(stdout="", stderr=""),
        ]
        with mock.patch.object(device_actions, "_find_adb", return_value="adb"), \
             mock.patch.object(device_actions.subprocess, "run", side_effect=results) as run:
            reply = device_actions.wake_android_screen()
        self.assertIn("installe d'abord", reply)
        self.assertEqual(run.call_count, 3)

    def test_multiple_devices_are_not_touched(self):
        result = SimpleNamespace(
            stdout="List of devices attached\nABC123\tdevice\nDEF456\tdevice\n", stderr=""
        )
        with mock.patch.object(device_actions, "_find_adb", return_value="adb"), \
             mock.patch.object(device_actions.subprocess, "run", return_value=result) as run:
            reply = device_actions.wake_android_screen()
        self.assertIn("Plusieurs appareils", reply)
        run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
