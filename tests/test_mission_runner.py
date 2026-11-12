import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import orchestration
import mission_runner


class MissionRunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(orchestration, "DB_PATH", Path(self.temp.name) / "mission.db")
        self.db_patch.start()
        orchestration.initialize_orchestration()

    def tearDown(self):
        self.db_patch.stop()
        self.temp.cleanup()

    def test_step_prepares_one_action_and_waits_for_approval(self):
        plan = orchestration.create_plan("Mission", "Ouvrir un outil", ["Ouvrir le Bloc-notes"])
        orchestration.resume_plan(plan["id"])
        action = {
            "plan_id": "windows-action-1",
            "action_type": "launch_app",
            "description": "Ouvrir le Bloc-notes",
            "confirmation_token": "token"
        }
        with patch.object(mission_runner, "run_agent", return_value=("Action préparée.", [action])):
            result = mission_runner.prepare_next_step(plan["id"])
        self.assertEqual(result["status"], "awaiting_approval")
        self.assertEqual(result["pending_actions"][0]["orchestration_step_order"], 1)
        self.assertEqual(
            orchestration.get_action_link("windows-action-1"),
            {"plan_id": plan["id"], "step_order": 1}
        )

    def test_read_only_step_is_recorded_as_completed(self):
        plan = orchestration.create_plan("Mission", "Lire un état", ["Consulter les informations"])
        orchestration.resume_plan(plan["id"])
        with patch.object(mission_runner, "run_agent", return_value=("Diagnostic terminé.", [])):
            result = mission_runner.prepare_next_step(plan["id"])
        self.assertEqual(result["status"], "step_completed")
        self.assertEqual(result["plan"]["steps"][0]["status"], "completed")


if __name__ == "__main__":
    unittest.main()
