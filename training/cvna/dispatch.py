from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from .profile import inspect_resources


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Route CodeMaster training to CUDA or the guarded CPU engine.")
    parser.add_argument("--data-dir", type=Path, default=root / "training" / "data" / "pilot")
    parser.add_argument("--output-dir", type=Path, default=root / "training" / "outputs" / "cvna")
    parser.add_argument("--cpu-max-seconds", type=int, default=3600)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--epochs", type=float, default=1.0)
    args = parser.parse_args()

    try:
        import torch
        cuda_available = bool(torch.cuda.is_available())
    except Exception:
        cuda_available = False

    env = os.environ.copy()
    env["CODEMASTER_DATA_DIR"] = str(args.data_dir.resolve())
    if cuda_available:
        print(json.dumps({
            "selected_backend": "cuda",
            "reason": "CUDA device detected; preserve existing QLoRA path",
            "device": torch.cuda.get_device_name(0),
        }, ensure_ascii=False))
        command = [sys.executable, str(root / "training" / "train_qlora.py")]
    else:
        resources = inspect_resources()
        print(json.dumps({
            "selected_backend": "cpu" if resources["cpu_training_eligible"] else "queued",
            "reason": resources["reason"],
            "resources": resources,
        }, ensure_ascii=False))
        if not resources["cpu_training_eligible"]:
            raise SystemExit(3)
        command = [
            sys.executable, "-m", "training.cvna.cpu_train",
            "--data-dir", str(args.data_dir.resolve()),
            "--output-dir", str(args.output_dir.resolve()),
            "--max-length", str(args.max_length),
            "--epochs", str(args.epochs),
            "--max-seconds", str(args.cpu_max_seconds),
        ]
    subprocess.run(command, cwd=root, env=env, check=True)


if __name__ == "__main__":
    main()
