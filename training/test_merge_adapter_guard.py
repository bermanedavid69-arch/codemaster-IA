from pathlib import Path
import unittest


class MergeAdapterGuardTests(unittest.TestCase):
    def test_torchao_guard_runs_before_torch_and_peft_imports(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        guard = source.index("TORCHAO_AUDIT = _remove_unsupported_torchao()")
        torch_import = source.index("import torch" + chr(10))
        peft_import = source.index("from peft import PeftModel")
        self.assertLess(guard, torch_import)
        self.assertLess(guard, peft_import)
        self.assertIn("importlib.util.find_spec(\"torchao\")", source)
        self.assertIn("verified_absent", source)
        self.assertIn("packaging", source)

    def test_merge_still_validates_saved_model_with_forward_pass(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        self.assertIn("merge_and_unload(safe_merge=True)", source)
        self.assertIn("check_model(**prompt)", source)
        self.assertIn("torch.isfinite(output.logits).all().item()", source)

    def test_kaggle_runs_merge_in_a_fresh_process(self):
        kernel = (Path(__file__).resolve().parent / "kaggle_kernel" / "train.py").read_text(encoding="utf-8")
        self.assertIn('subprocess.run([sys.executable, str(dataset_dir / "merge_adapter.py")], check=True)', kernel)
        self.assertIn('subprocess.run([sys.executable, str(dataset_dir / "merge_adapter.py")], check=True)', kernel)
        self.assertNotIn('shutil.rmtree(MERGED_DIR)', kernel)

    def test_merge_rejects_missing_adapter_weights_before_loading(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        self.assertIn('adapter_config.json', source)
        self.assertIn('adapter_model*.safetensors', source)

    def test_kaggle_payload_is_hashed_and_checked_before_training(self):
        root = Path(__file__).resolve().parent
        payload_builder = (root / "prepare_kaggle_payload.py").read_text(encoding="utf-8")
        kernel = (root / "kaggle_kernel" / "train.py").read_text(encoding="utf-8")
        self.assertIn("codemaster-payload-manifest.json", payload_builder)
        self.assertIn("hashlib.sha256(source.read_bytes()).hexdigest()", payload_builder)
        self.assertIn("def verify_training_payload(path: Path)", kernel)
        self.assertIn("verify_training_payload(dataset_dir)", kernel)
        self.assertLess(kernel.index("verify_training_payload(dataset_dir)"),
                        kernel.index('runpy.run_path(str(dataset_dir / "train_qlora.py")'))

    def test_kaggle_rejects_a_merge_script_without_torchao_guard(self):
        kernel = (Path(__file__).resolve().parent / "kaggle_kernel" / "train.py").read_text(encoding="utf-8")
        self.assertIn("_remove_unsupported_torchao()", kernel)
        self.assertIn("Script de fusion Kaggle ancien ou non sécurisé", kernel)


if __name__ == "__main__":
    unittest.main()
