from __future__ import annotations

import argparse
import json
import os
import time


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure real CPU tensor throughput; not a GPU-equivalence claim.")
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--iterations", type=int, default=10)
    args = parser.parse_args()

    from .profile import inspect_resources

    profile = inspect_resources()
    cores = max(1, int(profile["physical_cores"]) - 1)
    os.environ.setdefault("OMP_NUM_THREADS", str(cores))
    os.environ.setdefault("MKL_NUM_THREADS", str(cores))
    os.environ.setdefault("OMP_DYNAMIC", "FALSE")
    os.environ.setdefault("MKL_DYNAMIC", "FALSE")
    os.environ.setdefault("KMP_BLOCKTIME", "0")
    os.environ.setdefault("OMP_PROC_BIND", "close")
    os.environ.setdefault("OMP_PLACES", "cores")

    import torch
    from .core import configure_virtual_core
    virtual_core, core_report = configure_virtual_core(torch, profile)
    cores = int(core_report["selected_threads"])
    a = torch.randn(args.size, args.size, dtype=torch.float32)
    b = torch.randn(args.size, args.size, dtype=torch.float32)

    for _ in range(2):
        _ = a @ b
    started = time.perf_counter()
    for _ in range(args.iterations):
        c = a @ b
    elapsed = time.perf_counter() - started
    gflops = (2 * args.size ** 3 * args.iterations) / elapsed / 1e9
    report = {
        "backend": "cpu",
        "matrix_size": args.size,
        "iterations": args.iterations,
        "elapsed_seconds": round(elapsed, 4),
        "estimated_gflops": round(gflops, 3),
        "threads": cores,
        "virtual_tensor_core": core_report,
        "resources": profile,
        "note": "Synthetic FP32 matrix-multiply benchmark only; not representative of end-to-end transformer training.",
    }
    print(json.dumps(report, indent=2))
    del c


if __name__ == "__main__":
    main()
