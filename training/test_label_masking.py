"""Test du masquage de la perte : seules les réponses de l'assistant doivent être apprises.

Utilise un faux tokenizer ChatML (un « jeton » par mot) et des modules lourds simulés : aucun GPU requis.
"""
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
for name in ("torch", "datasets", "peft", "transformers"):
    sys.modules.setdefault(name, mock.MagicMock())
import train_qlora  # noqa: E402


class FakeChatMLTokenizer:
    """Découpe sur les espaces ; applique le gabarit ChatML de Qwen."""
    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False):
        text = "".join("<|im_start|>%s\n%s<|im_end|>\n" % (m["role"], m["content"]) for m in messages)
        if add_generation_prompt:
            text += "<|im_start|>assistant\n"
        return text

    def __call__(self, text, truncation=False, max_length=None, padding=False, add_special_tokens=True):
        ids = text.replace("\n", " \n ").split()
        if truncation and max_length:
            ids = ids[:max_length]
        return {"input_ids": ids, "attention_mask": [1] * len(ids)}


class MaskingTest(unittest.TestCase):
    def test_only_assistant_tokens_are_learned(self):
        tok = FakeChatMLTokenizer()
        messages = [{"role": "user", "content": "bonjour toi"}, {"role": "assistant", "content": "salut ami"}]
        out = train_qlora.build_example(tok, messages, max_length=500, system_prompt="sys prompt")
        learned = [t for t, l in zip(out["input_ids"], out["labels"]) if l != -100]
        self.assertIn("salut", learned)
        self.assertIn("ami<|im_end|>", learned)
        self.assertNotIn("bonjour", learned)
        self.assertNotIn("sys", learned)
        self.assertNotIn("prompt<|im_end|>", learned)
        self.assertEqual(len(out["input_ids"]), len(out["labels"]))

    def test_two_turns_learn_both_answers(self):
        tok = FakeChatMLTokenizer()
        messages = [
            {"role": "user", "content": "q1"}, {"role": "assistant", "content": "r1"},
            {"role": "user", "content": "q2"}, {"role": "assistant", "content": "r2"},
        ]
        out = train_qlora.build_example(tok, messages, max_length=500, system_prompt="s")
        learned = [t for t, l in zip(out["input_ids"], out["labels"]) if l != -100]
        self.assertTrue(any(t.startswith("r1") for t in learned))
        self.assertTrue(any(t.startswith("r2") for t in learned))
        self.assertFalse(any(t.startswith("q1") or t.startswith("q2") for t in learned))

    def test_truncated_answer_is_detected(self):
        tok = FakeChatMLTokenizer()
        messages = [{"role": "user", "content": " ".join(["mot"] * 50)}, {"role": "assistant", "content": "reponse"}]
        out = train_qlora.build_example(tok, messages, max_length=20, system_prompt="s")
        self.assertTrue(all(label == -100 for label in out["labels"]))


if __name__ == "__main__":
    unittest.main()
