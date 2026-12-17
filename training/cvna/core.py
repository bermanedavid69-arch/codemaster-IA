from __future__ import annotations

import json
import os
import statistics
import time
from dataclasses import asdict, dataclass


@dataclass
class VirtualCoreProfile:
    backend: str
    physical_cores: int
    logical_cores: int
    selected_threads: int
    vector_isa: list[str]
    bf16_acceleration: bool
    onednn_available: bool
    tuning_ms: float
    measured_gflops: float
    note: str = "CPU tensor core emulation layer; uses native CPU vector/matrix instructions, not a GPU."


def _set_native_thread_env(threads: int) -> None:
    value = str(max(1, threads))
    os.environ.setdefault("OMP_NUM_THREADS", value)
    os.environ.setdefault("MKL_NUM_THREADS", value)
    os.environ.setdefault("OMP_DYNAMIC", "FALSE")
    os.environ.setdefault("MKL_DYNAMIC", "FALSE")
    os.environ.setdefault("KMP_BLOCKTIME", "0")
    os.environ.setdefault("OMP_PROC_BIND", "close")
    os.environ.setdefault("OMP_PLACES", "cores")


def _matrix_trial(torch, threads: int, size: int, repeats: int) -> tuple[float, float]:
    torch.set_num_threads(threads)
    # Allocate once; time only the matrix kernel, not allocation.
    a = torch.randn((size, size), dtype=torch.float32)
    b = torch.randn((size, size), dtype=torch.float32)
    for _ in range(2):
        torch.mm(a, b)
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        c = torch.mm(a, b)
        if hasattr(torch, "are_deterministic_algorithms_enabled"):
            _ = float(c[0, 0])
        samples.append(time.perf_counter() - start)
    median = statistics.median(samples)
    gflops = (2.0 * size**3) / median / 1e9
    del a, b, c
    return median, gflops


def tune_cpu_core(torch, resources: dict, max_threads: int | None = None) -> VirtualCoreProfile:
    physical = max(1, int(resources.get("physical_cores") or 1))
    logical = max(physical, int(resources.get("logical_cores") or physical))
    upper = min(physical, max_threads or physical)
    # Avoid oversubscription; test a small set, not every possible count.
    candidates = sorted({1, max(1, upper // 2), max(1, upper - 1), upper})
    _set_native_thread_env(upper)
    started = time.perf_counter()
    best_threads = 1
    best_gflops = -1.0
    for threads in candidates:
        try:
            _, gflops = _matrix_trial(torch, threads, size=384, repeats=3)
            if gflops > best_gflops:
                best_threads, best_gflops = threads, gflops
        except (RuntimeError, OSError):
            continue
    tuning_ms = (time.perf_counter() - started) * 1000
    if best_gflops < 0:
        best_threads = max(1, upper - 1)
        best_gflops = 0.0
    torch.set_num_threads(best_threads)
    onednn = bool(getattr(getattr(torch.backends, "mkldnn", None), "is_available", lambda: False)())
    if hasattr(torch.backends, "mkldnn"):
        torch.backends.mkldnn.enabled = onednn

    flags = set()
    try:
        from .profile import _cpu_flags
        flags = _cpu_flags()
    except Exception:
        pass
    vector_isa = [
        name for name, present in (
            ("AVX2", "avx2" in flags),
            ("AVX512", any(flag.startswith("avx512") for flag in flags)),
            ("AMX", any(flag.startswith("amx_") for flag in flags)),
            ("NEON", "asimd" in flags or "neon" in flags),
        ) if present
    ]
    bf16 = bool({"avx512_bf16", "amx_bf16"} & flags)
    return VirtualCoreProfile(
        backend="cpu-onednn" if onednn else "cpu-pytorch",
        physical_cores=physical,
        logical_cores=logical,
        selected_threads=best_threads,
        vector_isa=vector_isa,
        bf16_acceleration=bf16,
        onednn_available=onednn,
        tuning_ms=round(tuning_ms, 2),
        measured_gflops=round(best_gflops, 3),
    )


class VirtualTensorCore:
    """GPU-core-like API backed by optimized CPU tensor kernels."""

    def __init__(self, torch, profile: VirtualCoreProfile):
        self.torch = torch
        self.profile = profile
        self.commands_executed = 0

    def submit(self, kernel, *args, **kwargs):
        result = kernel(*args, **kwargs)
        self.commands_executed += 1
        return result

    def matmul(self, left, right):
        return self.submit(self.torch.matmul, left, right)

    def linear(self, inputs, weights, bias=None):
        return self.submit(self.torch.nn.functional.linear, inputs, weights, bias)

    def attention(self, query, key, value, **kwargs):
        kernel = self.torch.nn.functional.scaled_dot_product_attention
        return self.submit(kernel, query, key, value, **kwargs)

    def synchronize(self):
        # CPU kernels are synchronous; preserve a familiar accelerator API.
        return None

    def autocast(self):
        if self.profile.bf16_acceleration:
            return self.torch.autocast(device_type="cpu", dtype=self.torch.bfloat16)
        from contextlib import nullcontext
        return nullcontext()

    def report(self) -> dict:
        report = asdict(self.profile)
        report["logical_device"] = "CVNA-VirtualTensorCore"
        report["commands_executed"] = self.commands_executed
        report["execution_backend"] = "real CPU / PyTorch / oneDNN where available"
        return report


def configure_virtual_core(torch, resources: dict) -> tuple[VirtualTensorCore, dict]:
    profile = tune_cpu_core(torch, resources)
    core = VirtualTensorCore(torch, profile)
    return core, core.report()


def main() -> None:
    from .profile import inspect_resources
    resources = inspect_resources()
    _set_native_thread_env(max(1, int(resources["physical_cores"]) - 1))
    import torch
    core, report = configure_virtual_core(torch, resources)
    report["resources"] = resources
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["measured_gflops"] <= 0:
        raise SystemExit("CPU tensor benchmark failed; refusing to start training.")


if __name__ == "__main__":
    main()
