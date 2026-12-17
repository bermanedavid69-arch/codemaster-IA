from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass


@dataclass
class CPUDeviceInfo:
    name: str
    backend: str
    physical_cores: int
    logical_cores: int
    threads: int
    vector_extensions: list[str]
    bf16: bool
    mkldnn: bool
    sdpa: bool


class CVNAAccelerator:
    """GPU-like execution facade backed by optimized CPU tensor kernels.

    This is a logical accelerator API, not a GPU emulator. PyTorch/oneDNN
    execute the actual operations on CPU cores.
    """

    def __init__(self, torch_module, profile: dict, threads: int | None = None):
        self.torch = torch_module
        self.profile = profile
        self.threads = max(1, min(
            int(threads or max(1, profile["physical_cores"] - 1)),
            int(profile["logical_cores"]),
        ))
        self.device = torch_module.device("cpu")
        self._commands = 0
        self._started = time.perf_counter()
        self._configure()

    def _configure(self) -> None:
        torch = self.torch
        torch.set_num_threads(self.threads)
        try:
            torch.set_num_interop_threads(1)
        except RuntimeError:
            pass
        if hasattr(torch.backends, "mkldnn"):
            torch.backends.mkldnn.enabled = True
        if hasattr(torch.backends, "cuda"):
            torch.backends.cuda.matmul.allow_tf32 = False

    @property
    def info(self) -> CPUDeviceInfo:
        torch = self.torch
        flags = []
        if self.profile.get("avx2"):
            flags.append("AVX2")
        if self.profile.get("bf16_cpu"):
            flags.append("BF16")
        return CPUDeviceInfo(
            name=self.profile.get("processor") or "CPU",
            backend="cpu-onednn" if getattr(torch.backends, "mkldnn", None) and torch.backends.mkldnn.enabled else "cpu",
            physical_cores=int(self.profile["physical_cores"]),
            logical_cores=int(self.profile["logical_cores"]),
            threads=self.threads,
            vector_extensions=flags,
            bf16=bool(self.profile.get("bf16_cpu")),
            mkldnn=bool(getattr(torch.backends, "mkldnn", None) and torch.backends.mkldnn.enabled),
            sdpa=hasattr(torch.nn.functional, "scaled_dot_product_attention"),
        )

    def submit(self, operation, *args, **kwargs):
        """Execute one tensor kernel and count it as a CVNA command."""
        result = operation(*args, **kwargs)
        self._commands += 1
        return result

    def matmul(self, left, right):
        return self.submit(self.torch.matmul, left, right)

    def attention(self, query, key, value, **kwargs):
        kernel = self.torch.nn.functional.scaled_dot_product_attention
        return self.submit(kernel, query, key, value, **kwargs)

    def synchronize(self) -> None:
        # CPU tensor operations are synchronous; this mirrors a device API.
        return None

    def report(self) -> dict:
        info = self.info
        return {
            "device_name": info.name,
            "logical_accelerator": "CVNA-CPU",
            "backend": info.backend,
            "physical_cores": info.physical_cores,
            "logical_cores": info.logical_cores,
            "threads": info.threads,
            "vector_extensions": info.vector_extensions,
            "bf16": info.bf16,
            "mkldnn": info.mkldnn,
            "sdpa_available": info.sdpa,
            "commands_executed": self._commands,
            "uptime_seconds": round(time.perf_counter() - self._started, 3),
            "gpu_equivalence_claim": False,
        }


def configure_native_runtime(profile: dict) -> dict:
    """Set native math-library environment before importing torch."""
    threads = max(1, int(profile["physical_cores"]) - 1)
    settings = {
        "OMP_NUM_THREADS": str(threads),
        "MKL_NUM_THREADS": str(threads),
        "OMP_DYNAMIC": "FALSE",
        "MKL_DYNAMIC": "FALSE",
        "KMP_BLOCKTIME": "0",
        "OMP_PROC_BIND": "close",
        "OMP_PLACES": "cores",
        "TOKENIZERS_PARALLELISM": "false",
    }
    for key, value in settings.items():
        os.environ.setdefault(key, value)
    return settings


def build_accelerator(torch_module, profile: dict, threads: int | None = None) -> CVNAAccelerator:
    return CVNAAccelerator(torch_module, profile, threads=threads)
