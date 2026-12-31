import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import orchestration


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_patch = patch.object(orchestration, "DB_PATH", Path(self.temp.name) / "plans.db")
        self.db_patch.start()
        orchestration.initialize_orchestration()

    def tearDown(self):
        self.db_patch.stop()
        self.temp.cleanup()

    def test_plan_survives_read_and_resumes_one_step_at_a_time(self):
        plan = orchestration.create_plan("Test", "Vérifier la reprise", ["Étape 1", "Étape 2"])
        resumed = orchestration.resume_plan(plan["id"])
        self.assertEqual(resumed["status"], "running")
        first = orchestration.claim_next_step(plan["id"])
        self.assertEqual(first["step_order"], 1)
        self.assertFalse(first["execution_authorized"])
        updated = orchestration.update_step(plan["id"], 1, "completed", "OK")
        self.assertEqual(updated["current_step"], 2)
        self.assertEqual(updated["status"], "paused")
        orchestration.resume_plan(plan["id"])
        second = orchestration.claim_next_step(plan["id"])
        self.assertEqual(second["step_order"], 2)

    def test_interrupted_running_plan_is_paused_not_executed(self):
        plan = orchestration.create_plan("Test reprise", "Simuler un arrêt", ["Étape"])
        orchestration.resume_plan(plan["id"])
        orchestration.claim_next_step(plan["id"])
        recovered = orchestration.recover_interrupted_plans()
        self.assertEqual(recovered, 1)
        current = orchestration.get_plan(plan["id"])
        self.assertEqual(current["status"], "paused")
        self.assertEqual(current["steps"][0]["status"], "pending")
        self.assertIn("redémarrage", current["recovery_note"])

    def test_recovery_expires_pending_linked_action_before_restarting_step(self):
        plan = orchestration.create_plan("Mission", "Action en attente", ["Ouvrir une application"])
        orchestration.resume_plan(plan["id"])
        orchestration.claim_next_step(plan["id"])
        with orchestration._connect() as db:
            db.execute("""CREATE TABLE windows_action_plans (
                id TEXT PRIMARY KEY, status TEXT NOT NULL
            )""")
            db.execute("INSERT INTO windows_action_plans(id,status) VALUES('action-pending','pending')")
        orchestration.link_action_to_step("action-pending", plan["id"], 1)
        orchestration.recover_interrupted_plans()
        current = orchestration.get_plan(plan["id"])
        self.assertEqual(current["status"], "paused")
        self.assertEqual(current["steps"][0]["status"], "pending")
        with orchestration._connect() as db:
            status = db.execute("SELECT status FROM windows_action_plans WHERE id='action-pending'").fetchone()["status"]
        self.assertEqual(status, "expired")

    def test_recovery_blocks_step_if_action_was_running_during_shutdown(self):
        plan = orchestration.create_plan("Mission", "Action interrompue", ["Installer un paquet"])
        orchestration.resume_plan(plan["id"])
        orchestration.claim_next_step(plan["id"])
        with orchestration._connect() as db:
            db.execute("""CREATE TABLE windows_action_plans (
                id TEXT PRIMARY KEY, status TEXT NOT NULL
            )""")
            db.execute("INSERT INTO windows_action_plans(id,status) VALUES('action-running','running')")
        orchestration.link_action_to_step("action-running", plan["id"], 1)
        orchestration.recover_interrupted_plans()
        current = orchestration.get_plan(plan["id"])
        self.assertEqual(current["status"], "blocked")
        self.assertEqual(current["steps"][0]["status"], "blocked")
        self.assertIn("vérifie manuellement", current["steps"][0]["result"])

    def test_completed_step_cannot_be_rewritten(self):
        plan = orchestration.create_plan("Test", "Empêcher une réécriture", ["Étape"])
        orchestration.resume_plan(plan["id"])
        orchestration.update_step(plan["id"], 1, "completed", "OK")
        with self.assertRaises(ValueError):
            orchestration.update_step(plan["id"], 1, "failed", "Non")


if __name__ == "__main__":
    unittest.main()
