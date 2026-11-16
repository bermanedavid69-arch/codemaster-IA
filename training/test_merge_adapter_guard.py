from pathlib import Path
import unittest


class MergeAdapterGuardTests(unittest.TestCase):
    def test_torchao_guard_runs_before_torch_and_peft_imports(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        guard = source.index("_remove_unsupported_torchao()" + chr(10) * 2 + "import gc")
        torch_import = source.index("import torch" + chr(10))
        peft_import = source.index("from peft import PeftModel")
        self.assertLess(guard, torch_import)
        self.assertLess(guard, peft_import)

    def test_merge_still_validates_saved_model_with_forward_pass(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        self.assertIn("merge_and_unload(safe_merge=True)", source)
        self.assertIn("check_model(**prompt)", source)
        self.assertIn("torch.isfinite(output.logits).all().item()", source)


if __name__ == "__main__":
    unittest.main()
