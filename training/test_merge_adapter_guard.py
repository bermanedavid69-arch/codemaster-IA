from pathlib import Path
import unittest


class MergeAdapterGuardTests(unittest.TestCase):
    def test_torchao_guard_runs_before_torch_and_peft_imports(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        lines = source.splitlines()
        guard = lines.index("_remove_unsupported_torchao()")
        definition = lines.index("def _remove_unsupported_torchao() -> None:")
        torch_import = lines.index("import torch")
        peft_import = lines.index("from peft import PeftModel")
        self.assertLess(definition, guard)
        self.assertLess(guard, torch_import)
        self.assertLess(guard, peft_import)

    def test_merge_still_validates_saved_model_with_forward_pass(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        self.assertIn("merge_and_unload(safe_merge=True)", source)
        self.assertIn("check_model(**prompt)", source)
        self.assertIn("torch.isfinite(output.logits).all().item()", source)
        self.assertIn("check_model.generate(**prompt, max_new_tokens=12, do_sample=False)", source)
        self.assertIn("base_model_name_or_path", source)

    def test_kaggle_runs_merge_in_a_fresh_process(self):
        kernel = (Path(__file__).resolve().parent / "kaggle_kernel" / "train.py").read_text(encoding="utf-8")
        self.assertIn('subprocess.run([sys.executable, str(dataset_dir / "merge_adapter.py")], check=True)', kernel)
        self.assertIn('shutil.rmtree(MERGED_DIR)', kernel)

    def test_merge_rejects_missing_adapter_weights_before_loading(self):
        source = (Path(__file__).resolve().parent / "merge_adapter.py").read_text(encoding="utf-8")
        self.assertIn('adapter_config.json', source)
        self.assertIn('adapter_model.*', source)

    def test_kaggle_payload_is_hashed_and_checked_before_training(self):
        root = Path(__file__).resolve().parent
        payload_builder = (root / "prepare_kaggle_payload.py").read_text(encoding="utf-8")
        kernel = (root / "kaggle_kernel" / "train.py").read_text(encoding="utf-8")
        self.assertIn("codemaster-payload-manifest.json", payload_builder)
        self.assertIn("constraints-kaggle.txt", payload_builder)
        self.assertIn("hashlib.sha256(source.read_bytes()).hexdigest()", payload_builder)
        self.assertIn("def verify_training_payload(path: Path)", kernel)
        self.assertIn("verify_training_payload(dataset_dir)", kernel)
        self.assertLess(kernel.index("verify_training_payload(dataset_dir)"),
                        kernel.index('runpy.run_path(str(dataset_dir / "train_qlora.py")'))

    def test_kaggle_rejects_a_merge_script_without_torchao_guard(self):
        kernel = (Path(__file__).resolve().parent / "kaggle_kernel" / "train.py").read_text(encoding="utf-8")
        self.assertIn('line == "_remove_unsupported_torchao()"', kernel)
        self.assertIn("Script de fusion Kaggle ancien ou non sécurisé", kernel)
        self.assertIn("constraints-kaggle.txt", kernel)

    def test_shared_constraints_pin_all_requested_packages(self):
        constraints = (Path(__file__).resolve().parent / "constraints-kaggle.txt").read_text(encoding="utf-8")
        for pin in ("transformers==4.57.6", "peft==0.19.0", "accelerate==1.12.0", "bitsandbytes==0.50.2", "datasets==3.6.0"):
            with self.subTest(pin=pin):
                self.assertIn(pin, constraints)


if __name__ == "__main__":
    unittest.main()
