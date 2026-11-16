from __future__ import annotations

import json
import os
import platform
from pathlib import Path


def _cgroup_available_bytes() -> int | None:
    candidates = [
        (Path("/sys/fs/cgroup/memory.max"), Path("/sys/fs/cgroup/memory.current")),
        (Path("/sys/fs/cgroup/memory/memory.limit_in_bytes"), Path("/sys/fs/cgroup/memory/memory.usage_in_bytes")),
    ]
    for limit_path, current_path in candidates:
        try:
            raw_limit = limit_path.read_text().strip()
            if raw_limit == "max":
                continue
            limit = int(raw_limit)
            current = int(current_path.read_text().strip())
            if 0 < limit < 2**60:
                return max(0, limit - current)
        except (OSError, ValueError):
            continue
    return None


def _memory_bytes() -> int | None:
    available = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                available = int(line.split()[1]) * 1024
                break
    except OSError:
        pass
    if available is None:
        try:
            import psutil
            available = int(psutil.virtual_memory().available)
        except Exception:
            return _cgroup_available_bytes()
    cgroup_available = _cgroup_available_bytes()
    if cgroup_available is not None:
        return min(available, cgroup_available)
    return available


def _cpu_flags() -> set[str]:
    try:
        for line in Path("/proc/cpuinfo").read_text(errors="ignore").splitlines():
            if line.lower().startswith(("flags", "features")):
                return set(line.split(":", 1)[1].strip().lower().split())
    except OSError:
        pass
    return set()


def _physical_cores() -> int:
    logical = os.cpu_count() or 1
    try:
        import psutil
        return psutil.cpu_count(logical=False) or logical
    except Exception:
        return logical


def inspect_resources() -> dict:
    logical = os.cpu_count() or 1
    physical = _physical_cores()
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
