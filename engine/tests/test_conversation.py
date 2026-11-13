import unittest
from conversation import SYSTEM_PROMPT, build_messages


class ConversationContextTests(unittest.TestCase):
    def test_system_prompt_is_first(self):
        messages = build_messages([{"role": "user", "content": "Bonjour"}])
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn("CodeMaster AI", messages[0]["content"])

    def test_keeps_recent_messages_in_order(self):
        history = [
            {"role": "user", "content": "Premier"},
            {"role": "assistant", "content": "Réponse"},
            {"role": "user", "content": "Dernier"},
        ]
        messages = build_messages(history)
        self.assertEqual([item["content"] for item in messages[1:]], [
            "Premier", "Réponse", "Dernier"
        ])

    def test_ignores_invalid_roles_and_empty_content(self):
        messages = build_messages([
            {"role": "tool", "content": "outil"},
            {"role": "user", "content": "   "},
            {"role": "assistant", "content": "Réponse valide"},
        ])
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[-1]["content"], "Réponse valide")

    def test_preserves_latest_message_when_it_exceeds_budget(self):
        messages = build_messages([{"role": "user", "content": "x" * 12000}])
        self.assertEqual(len(messages[-1]["content"]), 10000)


if __name__ == "__main__":
    unittest.main()
