#!/usr/bin/env python3
"""Safe multi-provider orchestration for CodeMaster cloud training.

Provider drivers are separate executables configured in resource-hunter.json.
Each driver implements:
  probe  -> JSON {"available": bool, "reason": "..."}
  launch -> JSON {"job_id": "..."}
  status -> JSON {"state": "running|succeeded|failed", "validated": bool,
                  "message": "..."}
  cancel -> JSON {"cancelled": bool}
The driver receives CODEMASTER_ACTION, CODEMASTER_JOB_ID and CODEMASTER_TASK.
Secrets must be supplied through environment variables, never this config file.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG = ROOT / "resource-hunter.json"
DEFAULT_STATE = ROOT / ".resource-hunter-state.json"
DEFAULT_LOCK = ROOT / ".resource-hunter.lock"


class HunterError(RuntimeError):
    pass


def read_json(path: Path, fallback: Any) -> Any:
    if not path.exists():
        return fallback
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_atomic(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temp.replace(path)


class ProcessLock:
    def __init__(self, path: Path):
        self.path = path
        self.fd: int | None = None

    def __enter__(self):
        try:
            self.fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.write(self.fd, str(os.getpid()).encode())
        except FileExistsError as exc:
            raise HunterError(f"Another Resource Hunter is active: {self.path}") from exc
        return self

    def __exit__(self, *_):
        if self.fd is not None:
            os.close(self.fd)
        self.path.unlink(missing_ok=True)


class Driver:
    def __init__(self, spec: dict[str, Any], timeout: int):
        self.name = spec["name"]
        self.command = spec["command"]
        self.timeout = timeout

    def call(self, action: str, task: str, job_id: str = "") -> dict[str, Any]:
        env = os.environ.copy()
        env.update({
            "CODEMASTER_ACTION": action,
            "CODEMASTER_TASK": task,
            "CODEMASTER_JOB_ID": job_id,
        })
        proc = subprocess.run(
            self.command,
            text=True,
            capture_output=True,
            timeout=self.timeout,
            env=env,
            check=False,
        )
        if proc.returncode != 0:
            raise HunterError(
                f"{self.name}/{action} failed ({proc.returncode}): "
                f"{proc.stderr[-1500:]}"
            )
        try:
            result = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise HunterError(f"{self.name}/{action} did not return JSON") from exc
        if not isinstance(result, dict):
            raise HunterError(f"{self.name}/{action} must return a JSON object")
        return result


def ordered_drivers(config: dict[str, Any]) -> list[Driver]:
    providers = config.get("providers", [])
    priority = config.get("priority", ["lightning", "kaggle"])
    by_name = {p["name"]: p for p in providers}
    ordered = [by_name[n] for n in priority if n in by_name]
    ordered.extend(p for p in providers if p not in ordered)
    return [Driver(p, int(config.get("driver_timeout_seconds", 90))) for p in ordered]


def run_task(task: str, config: dict[str, Any], state_path: Path) -> int:
    retries = int(config.get("max_attempts_per_provider", 2))
    poll = max(15, int(config.get("poll_seconds", 60)))
    max_runtime = int(config.get("max_job_runtime_seconds", 21600))
    max_total_attempts = int(config.get("max_total_attempts", 6))
    drivers = ordered_drivers(config)
    if not drivers:
        raise HunterError("No provider drivers configured.")

    state = read_json(state_path, {"history": []})
    attempts = 0

    while attempts < max_total_attempts:
        selected: Driver | None = None
        for driver in drivers:
            try:
                probe = driver.call("probe", task)
                if probe.get("available") is True:
                    selected = driver
                    print(f"[READY] {driver.name}: {probe.get('reason', 'available')}")
                    break
                print(f"[WAIT] {driver.name}: {probe.get('reason', 'unavailable')}")
            except (HunterError, subprocess.TimeoutExpired) as exc:
                print(f"[PROBE ERROR] {driver.name}: {exc}")

        if selected is None:
            time.sleep(poll)
            continue

        attempts += 1
        job_id = ""
        started = time.monotonic()
        try:
            launch = selected.call("launch", task)
            job_id = str(launch.get("job_id", "")).strip()
            if not job_id:
                raise HunterError(f"{selected.name} launch returned no job_id")
            print(f"[LAUNCHED] {selected.name} job={job_id}")
            write_json_atomic(state_path, {
                "active": {"provider": selected.name, "job_id": job_id, "task": task},
                "history": state.get("history", []),
            })

            while time.monotonic() - started < max_runtime:
                status = selected.call("status", task, job_id)
                phase = status.get("state")
                print(f"[STATUS] {selected.name}/{job_id}: {phase} — {status.get('message', '')}")
                if phase == "succeeded":
                    if status.get("validated") is not True:
                        raise HunterError("Job finished but validation was not explicitly successful.")
                    state.setdefault("history", []).append({
                        "provider": selected.name, "job_id": job_id,
                        "task": task, "result": "validated_success",
                    })
                    write_json_atomic(state_path, {"active": None, "history": state["history"]})
                    print("[SUCCESS] Task completed and validated.")
                    return 0
                if phase == "failed":
                    raise HunterError(status.get("message", "Provider reported failure"))
                if phase != "running":
                    raise HunterError(f"Unknown provider job state: {phase!r}")
                time.sleep(poll)

            raise HunterError(f"Job exceeded max runtime ({max_runtime}s)")
        except (HunterError, subprocess.TimeoutExpired) as exc:
            print(f"[RETRY] {selected.name}: {exc}", file=sys.stderr)
            if job_id:
                try:
                    selected.call("cancel", task, job_id)
                except Exception as cancel_exc:
                    print(f"[WARN] Cancellation not confirmed: {cancel_exc}", file=sys.stderr)
            state.setdefault("history", []).append({
                "provider": selected.name, "job_id": job_id,
                "task": task, "result": "failed_or_unverified", "reason": str(exc),
            })
            write_json_atomic(state_path, {"active": None, "history": state["history"]})
            if attempts >= max_total_attempts:
                break
            time.sleep(min(poll * (2 ** min(attempts - 1, 4)), 900))

    print(f"[STOP] Maximum attempts reached ({max_total_attempts}); no infinite retry.", file=sys.stderr)
    return 2


def main() -> int:
    parser = argparse.ArgumentParser(description="CodeMaster multi-provider resource hunter")
    parser.add_argument("task", choices=("merge", "train"))
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    args = parser.parse_args()

    config = read_json(args.config, {})
    if not config.get("providers"):
        raise HunterError(f"No provider drivers configured in {args.config}")
    lock_path = args.state.with_suffix(".lock")
    with ProcessLock(lock_path):
        return run_task(args.task, config, args.state)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (HunterError, OSError, json.JSONDecodeError) as error:
        print(f"[FATAL] {error}", file=sys.stderr)
        raise SystemExit(2)
