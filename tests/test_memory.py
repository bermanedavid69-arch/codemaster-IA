import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "engine"))

import memory


class RelevantMemoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = Path(self.temp.name) / "memory.db"
        self.patch = patch.object(memory, "DB_PATH", self.db)
        self.patch.start()
        memory.initialize()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_retrieves_only_memories_relevant_to_query(self):
        memory.add_memory(None, "project", "CodeMaster", "Use Qwen 2.5 1.5B by default")
        memory.add_memory(None, "preference", "editor", "Prefer short direct instructions")
        results = memory.relevant_memories("Which Qwen model is configured?")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["memory_key"], "CodeMaster")

    def test_memories_can_be_searched_and_updated(self):
        item = memory.add_memory(None, "project", "CodeMaster", "Use Qwen for local chat")
        results = memory.search_memories("Qwen local")
        self.assertEqual(results[0]["id"], item["id"])
        self.assertTrue(memory.update_memory(item["id"], "preference", "model", "Use Qwen 2.5 1.5B"))
        self.assertEqual(memory.search_memories("1.5B")[0]["memory_key"], "model")

    def test_project_context_includes_global_and_project_memories(self):
        project = memory.create_project("Demo", "", "")
        memory.add_memory(None, "global", "language", "French")
        memory.add_memory(project["id"], "project", "framework", "FastAPI")
        results = memory.relevant_memories("French FastAPI project", project["id"])
        self.assertEqual({item["memory_key"] for item in results}, {"language", "framework"})


if __name__ == "__main__":
    unittest.main()
