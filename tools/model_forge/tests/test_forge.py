import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from forge import adapter_preflight, validate_gguf, verify_artifacts


class ForgeTests(unittest.TestCase):
    def test_adapter_preflight_accepts_matching_adapter(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "adapter_config.json").write_text(json.dumps({
                "base_model_name_or_path": "Qwen/Qwen2.5-1.5B-Instruct",
                "peft_type": "LORA",
            }), encoding="utf-8")
            (root / "adapter_model.safetensors").write_bytes(b"weights")
            result = adapter_preflight(root, "Qwen/Qwen2.5-1.5B-Instruct")
            self.assertEqual(result["peft_type"], "LORA")
            self.assertEqual(result["weight_files"], ["adapter_model.safetensors"])

    def test_adapter_preflight_rejects_wrong_base(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "adapter_config.json").write_text(json.dumps({
                "base_model_name_or_path": "another/model", "peft_type": "LORA"
            }), encoding="utf-8")
            (root / "adapter_model.bin").write_bytes(b"weights")
            with self.assertRaisesRegex(ValueError, "incompatible"):
                adapter_preflight(root, "Qwen/Qwen2.5-1.5B-Instruct")

    def test_adapter_preflight_rejects_missing_weights(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "adapter_config.json").write_text(json.dumps({
                "base_model_name_or_path": "Qwen/Qwen2.5-1.5B-Instruct", "peft_type": "LORA"
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Aucun poids"):
                adapter_preflight(root, "Qwen/Qwen2.5-1.5B-Instruct")

    def test_gguf_signature_and_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.gguf"
            path.write_bytes(b"GGUF" + b"x" * 128)
            result = validate_gguf(path, minimum_bytes=100)
            self.assertEqual(result["file"], "test.gguf")
            self.assertEqual(len(result["sha256"]), 64)

    def test_gguf_rejects_wrong_signature(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.gguf"
            path.write_bytes(b"NOPE" + b"x" * 128)
            with self.assertRaisesRegex(ValueError, "Signature"):
                validate_gguf(path, minimum_bytes=100)

    def test_verify_requires_model_weights(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            merged = root / "merged"
            merged.mkdir()
            (merged / "config.json").write_text("{}", encoding="utf-8")
            gguf = root / "model.gguf"
            gguf.write_bytes(b"GGUF" + b"x" * 128)
            with self.assertRaisesRegex(ValueError, "Poids"):
                verify_artifacts(merged, gguf)


if __name__ == "__main__":
    unittest.main()
