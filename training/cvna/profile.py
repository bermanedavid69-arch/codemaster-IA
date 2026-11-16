from __future__ import annotations

import json
import os
import platform
from pathlib import Path


def _memory_bytes() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        pass
    try:
        import psutil
        return int(psutil.virtual_memory().available)
    except Exception:
        return None


def _cpu_flags() -> set[str]:
    try:
        for line in Path("/proc/cpuinfo").read_text(errors="ignore").splitlines():
            if line.lower().startswith(("flags", "features")):
                return set(line.split(":", 1)[1].strip().lower().split())
    except OSError:
        pass
    return set()


def inspect_resources() -> dict:
    logical = os.cpu_count() or 1
    physical = logical
    try:
        import psutil
        physical = psutil.cpu_count(logical=False) or logical
    except Exception:
        pass
    memory = _memory_bytes()
    flags = _cpu_flags()
    bf16 = bool({"avx512_bf16", "amx_bf16"} & flags)
    ram_gib = round(memory / (1024 ** 3), 2) if memory is not None else None
    minimum_gib = float(os.getenv("CODEMASTER_CPU_MIN_RAM_GIB", "24"))
    eligible = memory is not None and ram_gib >= minimum_gib and physical >= 4
    return {
        "platform": platform.platform(),
        "processor": platform.processor() or platform.machine(),
        "logical_cores": logical,
        "physical_cores": physical,
        "available_ram_gib": ram_gib,
        "minimum_ram_gib": minimum_gib,
        "avx2": "avx2" in flags,
        "bf16_cpu": bf16,
        "cpu_training_eligible": eligible,
        "reason": "eligible" if eligible else "insufficient_ram_or_cpu_cores",
    }


def main() -> None:
    report = inspect_resources()
    print(json.dumps(report, indent=2))
    if not report["cpu_training_eligible"]:
        raise SystemExit(3)


if __name__ == "__main__":
    main()
