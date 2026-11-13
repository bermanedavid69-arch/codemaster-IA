import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import study


class StudyEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "study-test.sqlite3"
        self.db_patch = patch.object(study, "DB_PATH", self.db_path)
        self.db_patch.start()
        study.initialize_study()

    def tearDown(self):
        self.db_patch.stop()
        self.temp.cleanup()

    def test_extracts_explicit_french_study_commands(self):
        self.assertEqual(
            study.extract_study_topic("Apprends-moi tout ce qu'il faut savoir sur la cryptographie moderne"),
            "la cryptographie moderne",
        )
        self.assertEqual(study.extract_study_topic("Étudie les protocoles TLS"), "les protocoles TLS")
        self.assertIsNone(study.extract_study_topic("Explique-moi la cryptographie"))

    def test_rejects_empty_or_oversized_topic(self):
        with self.assertRaises(ValueError):
            study.create_study("   ")
        with self.assertRaises(ValueError):
            study.create_study("x" * 181)

    def test_rejects_unknown_depth(self):
        with self.assertRaises(ValueError):
            study.create_study("Cryptographie", "guru")

    def test_persists_study_and_lists_it(self):
        with patch.object(study.threading, "Thread") as thread:
            thread.return_value.start.return_value = None
            item = study.create_study("Cryptographie moderne", "advanced")
        self.assertEqual(item["topic"], "Cryptographie moderne")
        self.assertIn(item["status"], {"queued", "researching"})
        listed = study.list_studies()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["id"], item["id"])

    def test_completed_study_is_available_as_context(self):
        item_id = "test-study"
        with study._connect() as db:
            db.execute(
                "INSERT INTO study_projects(id,topic,depth,status,plan,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (item_id, "Cryptographie moderne", "expert", "mastered",
                 "Un cours de cryptographie avec concepts, preuves et exemples.",
                 "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
            )
        context = study.build_study_context("Explique la cryptographie moderne")
        self.assertIn("Cryptographie moderne", context)
        self.assertIn("cours de cryptographie", context)

    def test_assessment_hides_answer_key_and_scores_attempt(self):
        item_id = "quiz-study"
        questions = [
            {"question": f"Question {i}", "options": ["A", "B", "C", "D"],
             "correct_index": 1, "explanation": "La réponse B est correcte."}
            for i in range(5)
        ]
        with study._connect() as db:
            db.execute(
                "INSERT INTO study_projects(id,topic,depth,status,assessment_json,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (item_id, "Réseaux", "advanced", "ready_for_assessment",
                 __import__("json").dumps(questions), "2026-01-01T00:00:00+00:00",
                 "2026-01-01T00:00:00+00:00"),
            )
        public = study.get_study(item_id)
        self.assertNotIn("correct_index", str(public["assessment"]))
        result = study.submit_study_attempt(item_id, [1, 1, 1, 1, 0])
        self.assertEqual(result["score"], 80)
        self.assertTrue(result["mastered"])
        self.assertEqual(study.get_study(item_id)["status"], "mastered")
        history = study.list_study_attempts(item_id)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["score"], 80)

    def test_low_score_keeps_project_in_learning(self):
        item_id = "retry-study"
        questions = [
            {"question": f"Question {i}", "options": ["A", "B", "C", "D"],
             "correct_index": 2, "explanation": "Réponse C."}
            for i in range(5)
        ]
        with study._connect() as db:
            db.execute(
                "INSERT INTO study_projects(id,topic,depth,status,assessment_json,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (item_id, "Linux", "expert", "ready_for_assessment",
                 __import__("json").dumps(questions), "2026-01-01T00:00:00+00:00",
                 "2026-01-01T00:00:00+00:00"),
            )
        result = study.submit_study_attempt(item_id, [0, 0, 0, 0, 0])
        self.assertFalse(result["mastered"])
        self.assertEqual(result["status"], "learning")
        self.assertEqual(result["score"], 0)

    def test_invalid_attempt_is_rejected(self):
        item_id = "invalid-attempt"
        with study._connect() as db:
            db.execute(
                "INSERT INTO study_projects(id,topic,depth,status,assessment_json,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?)",
                (item_id, "Linux", "expert", "ready_for_assessment",
                 __import__("json").dumps([{"question":"Q","options":["A","B","C"],"correct_index":0,"explanation":"X"} for _ in range(5)]),
                 "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
            )
        with self.assertRaises(ValueError):
            study.submit_study_attempt(item_id, [0, 0])

    def test_full_learning_cycle_research_course_quiz_memory_mastery(self):
        item_id = "full-cycle"
        with study._connect() as db:
            db.execute(
                "INSERT INTO study_projects(id,topic,depth,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                (item_id, "Cryptographie moderne", "expert", "queued",
                 "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
            )
        quiz = {"questions": [
            {"question": f"Question de transfert {i}", "options": ["A", "B", "C", "D"],
             "correct_index": 2, "explanation": "La réponse C découle du principe étudié."}
            for i in range(10)
        ]}
        with patch.object(study, "research_topic", return_value=3), \
             patch.object(study, "retrieve_knowledge", return_value=[
                 {"title": "Documentation officielle", "url": "https://example.org/docs",
                  "topic": "Cryptographie moderne", "content": "Principes de cryptographie et preuves."}
             ]), \
             patch.object(study, "generate_reply", side_effect=[
                 "Cours complet : " + ("principes cryptographiques, preuves, exemples et limites. " * 30),
                 __import__("json").dumps(quiz),
             ]):
            study._run_study(item_id)
        result = study.get_study(item_id)
        self.assertEqual(result["status"], "ready_for_assessment")
        self.assertEqual(result["progress"], 85)
        self.assertEqual(len(result["assessment"]), 10)
        self.assertNotIn("correct_index", str(result["assessment"]))
        self.assertIn("Cryptographie moderne", study.build_study_context("Explique la cryptographie moderne"))
        attempt = study.submit_study_attempt(item_id, [2] * 10)
        self.assertEqual(attempt["score"], 100)
        self.assertTrue(attempt["mastered"])
        self.assertEqual(study.get_study(item_id)["status"], "mastered")

    def test_invalid_assessment_is_not_marked_ready(self):
        item_id = "bad-quiz"
        with study._connect() as db:
            db.execute(
                "INSERT INTO study_projects(id,topic,depth,status,created_at,updated_at) VALUES(?,?,?,?,?,?)",
                (item_id, "Linux", "advanced", "queued",
                 "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
            )
        with patch.object(study, "research_topic", return_value=1), \
             patch.object(study, "retrieve_knowledge", return_value=[
                 {"title": "Linux docs", "url": "https://example.org/linux",
                  "topic": "Linux", "content": "Linux kernel administration and security."}
             ]), \
             patch.object(study, "generate_reply", side_effect=[
                 "Cours complet : " + ("Administration Linux, processus, permissions et sécurité. " * 20),
                 "ceci n'est pas du JSON",
             ]):
            study._run_study(item_id)
        result = study.get_study(item_id)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["progress"], 70)

    def test_missing_study_returns_none(self):
        self.assertIsNone(study.get_study("does-not-exist"))


if __name__ == "__main__":
    unittest.main()
