from __future__ import annotations

import json
import time


def tune_cpu_threads(torch, profile: dict, max_threads: int | None = None) -> dict:
    """Choose a thread count using a bounded local GEMM microbenchmark."""
    physical = max(1, int(profile["physical_cores"]))
    limit = max(1, min(max_threads or physical, physical))
    size = 768
    left = torch.randn(size, size, dtype=torch.float32)
    right = torch.randn(size, size, dtype=torch.float32)
    candidates = sorted(set([1, max(1, limit // 2), limit]))
    measurements = []
    for count in candidates:
        torch.set_num_threads(count)
        for _ in range(1):
            _ = left @ right
        started = time.perf_counter()
        _ = left @ right
        elapsed = time.perf_counter() - started
        gflops = (2 * size ** 3) / max(elapsed, 1e-9) / 1e9
        measurements.append({
            "threads": count,
            "elapsed_seconds": round(elapsed, 5),
            "gflops": round(gflops, 3),
        })
    selected = max(measurements, key=lambda item: item["gflops"])
    torch.set_num_threads(selected["threads"])
    return {
        "selected_threads": selected["threads"],
        "measurements": measurements,
        "method": "768x768 FP32 matrix multiplication; proxy only, not full transformer benchmark",
    }


def main() -> None:
    import argparse
    from .profile import inspect_resources
    from .accelerator import configure_native_runtime

    parser = argparse.ArgumentParser(description="Tune CVNA CPU thread count.")
    parser.add_argument("--output", default="cvna-thread-tuning.json")
    parser.add_argument("--max-threads", type=int, default=None)
    args = parser.parse_args()
    profile = inspect_resources()
    configure_native_runtime(profile)
    import torch
    if hasattr(torch.backends, "mkldnn"):
        torch.backends.mkldnn.enabled = True
    result = tune_cpu_threads(torch, profile, args.max_threads)
    with open(args.output, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
