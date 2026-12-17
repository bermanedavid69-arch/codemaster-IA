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
    parser = argparse.ArgumentParser(description="Route CodeMaster training to a sufficiently free GPU or the guarded CVNA CPU core.")
    parser.add_argument("--data-dir", type=Path, default=root / "training" / "data")
    parser.add_argument("--output-dir", type=Path, default=root / "training" / "outputs" / "cvna")
    parser.add_argument("--cpu-max-seconds", type=int, default=3600)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--min-free-gpu-gib", type=float, default=float(os.getenv("CODEMASTER_MIN_FREE_GPU_GIB", "12")))
    args = parser.parse_args()

    try:
        import torch
        cuda_available = bool(torch.cuda.is_available())
        gpu_free_gib = None
        if cuda_available:
            free_bytes, _ = torch.cuda.mem_get_info()
            gpu_free_gib = round(free_bytes / (1024 ** 3), 2)
    except Exception:
        cuda_available = False
        gpu_free_gib = None

    gpu_ready = cuda_available and gpu_free_gib is not None and gpu_free_gib >= args.min_free_gpu_gib
    env = os.environ.copy()
    env["CODEMASTER_DATA_DIR"] = str(args.data_dir.resolve())

    if gpu_ready:
        print(json.dumps({
            "selected_backend": "cuda",
            "reason": "CUDA device has sufficient currently free memory",
            "free_gpu_gib": gpu_free_gib,
            "minimum_free_gpu_gib": args.min_free_gpu_gib,
            "device": torch.cuda.get_device_name(0),
        }, ensure_ascii=False))
        command = [sys.executable, str(root / "training" / "train_qlora.py")]
    else:
        resources = inspect_resources()
        reason = (
            "no_cuda_device"
            if not cuda_available
            else f"insufficient_gpu_memory:{gpu_free_gib}GiB<{args.min_free_gpu_gib}GiB"
        )
        print(json.dumps({
            "selected_backend": "cpu" if resources["cpu_training_eligible"] else "queued",
            "reason": reason,
            "gpu_free_gib": gpu_free_gib,
            "minimum_free_gpu_gib": args.min_free_gpu_gib,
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
