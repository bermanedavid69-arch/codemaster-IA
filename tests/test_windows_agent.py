import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys_path = Path(__file__).resolve().parents[1] / "engine"
import sys
sys.path.insert(0, str(sys_path))
import windows_agent
import security


class WindowsApprovalTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "workspace"
        self.root.mkdir()
        self.db = Path(self.temp.name) / "agent.db"
        self.db_patch = patch.object(windows_agent, "DB_PATH", self.db)
        self.root_patch = patch.object(windows_agent, "WORKSPACE_DIR", self.root)
        self.security_patch = patch.object(security, "WORKSPACE_DIR", self.root)
        self.db_patch.start()
        self.root_patch.start()
        self.security_patch.start()
        windows_agent.initialize_windows_agent()

    def tearDown(self):
        self.security_patch.stop()
        self.root_patch.stop()
        self.db_patch.stop()
        self.temp.cleanup()

    def test_prepare_does_not_execute_action(self):
        with patch.object(windows_agent, "_execute") as execute:
            plan = windows_agent.prepare_action("create_folder", {"path": "new-folder"})
            execute.assert_not_called()
            self.assertFalse((self.root / "new-folder").exists())
            self.assertTrue(plan["requires_confirmation"])

    def test_action_runs_only_after_approval(self):
        plan = windows_agent.prepare_action("create_folder", {"path": "approved-folder"})
        result = windows_agent.approve_action(plan["confirmation_token"])
        self.assertEqual(result["status"], "completed")
        self.assertTrue((self.root / "approved-folder").is_dir())
        with self.assertRaises(ValueError):
            windows_agent.approve_action(plan["confirmation_token"])

    def test_refused_action_cannot_be_approved(self):
        plan = windows_agent.prepare_action("create_folder", {"path": "no-folder"})
        windows_agent.reject_action(plan["plan_id"])
        with self.assertRaises(ValueError):
            windows_agent.approve_action(plan["confirmation_token"])
        self.assertFalse((self.root / "no-folder").exists())

    def test_arbitrary_program_and_path_traversal_are_rejected(self):
        with self.assertRaises(ValueError):
            windows_agent.prepare_action("launch_app", {"app": "cmd"})
        with self.assertRaises(ValueError):
            windows_agent.prepare_action("create_folder", {"path": "../outside"})

    def test_gui_action_is_only_prepared_and_tied_to_active_window(self):
        context = {"hwnd": 123, "title": "Bloc-notes", "width": 1366, "height": 768}
        with patch.object(windows_agent, "_window_context", return_value=context):
            with patch.object(windows_agent, "_execute") as execute:
                plan = windows_agent.prepare_action("gui_click", {"x": 300, "y": 200})
                execute.assert_not_called()
                self.assertIn("Bloc-notes", plan["description"])
                self.assertEqual(plan["risk"], "sensitive")

    def test_uia_control_action_is_prepared_for_exact_named_control(self):
        context = {"hwnd": 123, "title": "Paramètres", "width": 1366, "height": 768}
        with patch.object(windows_agent, "_window_context", return_value=context):
            with patch.object(windows_agent, "_find_unique_control") as find_control:
                plan = windows_agent.prepare_action(
                    "gui_click_control",
                    {"control_name": "Enregistrer", "control_type": "Button"}
                )
                find_control.assert_called_once_with(context, "Enregistrer", "Button")
                self.assertTrue(plan["requires_confirmation"])
                self.assertEqual(plan["risk"], "sensitive")

    def test_gui_action_rejects_out_of_screen_coordinates(self):
        context = {"hwnd": 123, "title": "Bloc-notes", "width": 1366, "height": 768}
        with patch.object(windows_agent, "_window_context", return_value=context):
            with self.assertRaises(ValueError):
                windows_agent.prepare_action("gui_click", {"x": 2000, "y": 100})

    def test_only_http_urls_are_allowed(self):
        with self.assertRaises(ValueError):
            windows_agent.prepare_action("open_url", {"url": "file:///C:/Windows/win.ini"})

    def test_move_file_requires_approval_and_never_overwrites(self):
        source = self.root / "source.txt"
        destination = self.root / "folder"
        destination.mkdir()
        source.write_text("content", encoding="utf-8")
        plan = windows_agent.prepare_action(
            "move_file", {"source": "source.txt", "destination": "folder/source.txt"}
        )
        self.assertTrue(source.exists())
        result = windows_agent.approve_action(plan["confirmation_token"])
        self.assertEqual(result["status"], "completed")
        self.assertFalse(source.exists())
        self.assertEqual((destination / "source.txt").read_text(encoding="utf-8"), "content")

    def test_rename_file_stays_in_same_directory(self):
        source = self.root / "before.txt"
        source.write_text("content", encoding="utf-8")
        (self.root / "nested").mkdir()
        with self.assertRaisesRegex(ValueError, "même dossier"):
            windows_agent.prepare_action(
                "rename_file", {"source": "before.txt", "destination": "nested/after.txt"}
            )

    def test_open_file_rejects_executable_extensions(self):
        executable = self.root / "danger.exe"
        executable.write_bytes(b"not really an executable")
        with self.assertRaisesRegex(ValueError, "documents et images"):
            windows_agent.prepare_action("open_file", {"path": "danger.exe"})

    def test_delete_item_requires_approval_and_uses_recycle_bin(self):
        target = self.root / "old.txt"
        target.write_text("recoverable", encoding="utf-8")
        with patch.object(windows_agent, "_send_to_recycle_bin", return_value={"status": "success", "recycle_bin": True}) as recycle:
            plan = windows_agent.prepare_action("delete_item", {"path": "old.txt"})
            recycle.assert_not_called()
            result = windows_agent.approve_action(plan["confirmation_token"])
        recycle.assert_called_once_with(target.resolve())
        self.assertEqual(result["status"], "completed")
        self.assertTrue(target.exists())

    def test_delete_item_cannot_target_workspace_root(self):
        with self.assertRaises(ValueError):
            windows_agent.prepare_action("delete_item", {"path": "."})

    def test_close_window_requires_exact_inspected_window_and_approval(self):
        window = {"hwnd": 1234, "title": "Document sans titre - Bloc-notes", "process_id": 4321}
        with patch.object(windows_agent, "inspect_open_windows", return_value={"windows": [window]}):
            with patch.object(windows_agent, "list_processes", return_value={"processes": [{"pid": 4321, "name": "notepad.exe"}]}):
                with patch.object(windows_agent, "_execute") as execute:
                    plan = windows_agent.prepare_action("close_window", window)
                    execute.assert_not_called()
                    self.assertTrue(plan["requires_confirmation"])
                    self.assertEqual(plan["risk"], "sensitive")

    def test_close_window_refuses_critical_process(self):
        window = {"hwnd": 1234, "title": "Windows", "process_id": 4}
        with patch.object(windows_agent, "inspect_open_windows", return_value={"windows": [window]}):
            with patch.object(windows_agent, "list_processes", return_value={"processes": [{"pid": 4, "name": "System"}]}):
                with self.assertRaisesRegex(ValueError, "essentiel"):
                    windows_agent.prepare_action("close_window", window)


if __name__ == "__main__":
    unittest.main()
