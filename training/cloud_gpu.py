from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CONFIG_FILE = ROOT / "cloud_gpu.settings.json"
EXAMPLE_FILE = ROOT / "cloud_gpu.example.json"


def _read_config() -> dict:
    source = CONFIG_FILE if CONFIG_FILE.exists() else EXAMPLE_FILE
    if not source.exists():
        return {
            "daily_target_hours": 3,
            "max_daily_hours": 3,
            "max_cost": 0,
            "automatic_launch": False,
            "providers": ["kaggle", "google_colab"],
        }
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def gpu_training_status() -> dict:
    config = _read_config()
    kaggle_cli = shutil.which("kaggle")
    kaggle_credentials = bool(
        (os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"))
        or (Path.home() / ".kaggle" / "kaggle.json").is_file()
    )
    try:
        import torch
        local_cuda = bool(torch.cuda.is_available())
        local_gpu = torch.cuda.get_device_name(0) if local_cuda else None
    except Exception:
        local_cuda = False
        local_gpu = None

    return {
        "daily_target_hours": int(config.get("daily_target_hours", 3)),
        "max_daily_hours": int(config.get("max_daily_hours", 3)),
        "weekly_target_hours": int(config.get("daily_target_hours", 3)) * 7,
        "max_cost": 0,
        "automatic_launch_enabled": bool(config.get("automatic_launch", False)),
        "local_gpu": {"available": local_cuda, "name": local_gpu},
        "providers": [
            {
                "id": "kaggle",
                "free_gpu_program": "Free notebook accelerator quota",
                "cli_installed": bool(kaggle_cli),
                "credentials_configured": kaggle_credentials,
                "ready_for_account_check": bool(kaggle_cli and kaggle_credentials),
                "live_gpu_availability_checked": False,
                "automatic_launch_supported_in_this_build": False,
                "note": "Quota and accelerator availability must be checked in the authenticated Kaggle account. A free quota is not a guarantee that a GPU will be assigned.",
            },
            {
                "id": "google_colab",
                "free_gpu_program": "Free hosted notebook tier",
                "cli_installed": False,
                "credentials_configured": False,
                "ready_for_account_check": False,
                "live_gpu_availability_checked": False,
                "automatic_launch_supported_in_this_build": False,
                "note": "Free GPU access is dynamic and notebook-oriented; there is no supported unattended provisioning API integrated here.",
            },
        ],
        "safety": {
            "paid_resources_allowed": False,
            "secrets_returned": False,
            "training_started": False,
            "reason": "The current build only reports local readiness. It never launches a remote job or consumes quota.",
        },
        "next_requirements": [
            "Configure the Kaggle account and CLI credentials locally; never commit kaggle.json or API keys.",
            "Implement and test an authenticated Kaggle notebook submission adapter.",
            "Read remaining quota and session status through supported provider interfaces before each launch.",
            "Use resumable checkpoints and stop each session at the configured daily cap.",
            "Keep automatic paid fallback disabled.",
        ],
    }
