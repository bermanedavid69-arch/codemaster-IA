from __future__ import annotations

import json
import os
import runpy
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch

DATASET_DIR = Path("/kaggle/input/codemaster-training-data")
OUTPUT_DIR = Path("/kaggle/working")
ADAPTER_DIR = OUTPUT_DIR / "codemaster-lora"
MERGED_DIR = OUTPUT_DIR / "codemaster-merged"
MAX_TRAINING_SECONDS = 10800


def main() -> None:
    if not torch.cuda.is_available():
        raise RuntimeError("Aucun GPU CUDA n'a été attribué à cette session Kaggle.")
    if not DATASET_DIR.is_dir():
        raise FileNotFoundError(f"Dataset Kaggle privé introuvable : {DATASET_DIR}")

    os.environ["CODEMASTER_OUTPUT_DIR"] = str(ADAPTER_DIR)
    os.environ["CODEMASTER_ADAPTER_DIR"] = str(ADAPTER_DIR)
    os.environ["CODEMASTER_MERGED_DIR"] = str(MERGED_DIR)
    os.environ["CODEMASTER_MAX_TRAINING_SECONDS"] = str(MAX_TRAINING_SECONDS)
    sys.path.insert(0, str(DATASET_DIR))

    print(f"GPU : {torch.cuda.get_device_name(0)}")
    import subprocess
    subprocess.run([
        sys.executable, "-m", "pip", "install",
        "transformers>=4.45,<5", "datasets>=3,<4", "peft>=0.14,<1",
        "bitsandbytes>=0.45,<1", "accelerate>=1,<2", "sentencepiece>=0.2,<1",
    ], check=True)
    runpy.run_path(str(DATASET_DIR / "prepare_dataset.py"), run_name="__main__")
    runpy.run_path(str(DATASET_DIR / "check_dataset_quality.py"), run_name="__main__")
    runpy.run_path(str(DATASET_DIR / "train_qlora.py"), run_name="__main__")
    runpy.run_path(str(DATASET_DIR / "merge_adapter.py"), run_name="__main__")

    manifest = {
        "project": "CodeMaster AI",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "gpu": torch.cuda.get_device_name(0),
        "adapter_directory": str(ADAPTER_DIR),
        "merged_model_directory": str(MERGED_DIR),
        "note": "Review and evaluate this artifact before local deployment.",
    }
    (OUTPUT_DIR / "codemaster-training-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Entraînement et fusion terminés. Les artefacts sont dans /kaggle/working.")


if __name__ == "__main__":
    main()
