from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TRAINING_DIR = ROOT_DIR / "training"
CONFIG_FILE = TRAINING_DIR / "cloud_gpu.settings.json"
EXAMPLE_FILE = TRAINING_DIR / "cloud_gpu.example.json"


def read_gpu_config() -> dict:
    source = CONFIG_FILE if CONFIG_FILE.exists() else EXAMPLE_FILE
    defaults = {
        "daily_target_hours": 3,
        "max_daily_hours": 3,
        "max_cost": 0,
        "provider_readiness_checks": True,
        "automatic_launch": False,
        "automatic_paid_fallback": False,
        "providers": ["kaggle", "google_colab"],
        "checkpoint_before_session_end": True,
        "require_account_authorization": True,
    }
    if not source.exists():
        return defaults
    try:
        saved = json.loads(source.read_text(encoding="utf-8"))
        return {**defaults, **saved}
    except (OSError, json.JSONDecodeError):
        return defaults


def save_gpu_config(value: dict) -> dict:
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return value


def gpu_training_status() -> dict:
    config = read_gpu_config()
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
        "settings": config,
        "weekly_target_hours": int(config["daily_target_hours"]) * 7,
        "local_gpu": {"available": local_cuda, "name": local_gpu},
        "providers": [
            {
                "id": "kaggle",
                "cli_installed": bool(kaggle_cli),
                "credentials_configured": kaggle_credentials,
                "ready_for_account_check": bool(kaggle_cli and kaggle_credentials),
                "live_gpu_availability_checked": False,
                "automatic_launch_supported_in_this_build": False,
                "manual_github_actions_workflow_available": True,
                "workflow_path": ".github/workflows/train-kaggle.yml",
                "requires_github_repository_secrets": ["KAGGLE_USERNAME", "KAGGLE_KEY"],
            },
            {
                "id": "google_colab",
                "credentials_configured": False,
                "live_gpu_availability_checked": False,
                "automatic_launch_supported_in_this_build": False,
                "note": "Le tier gratuit reste interactif et ses quotas sont dynamiques.",
            },
        ],
        "training_pipeline": {
            "manual_dispatch_available": True,
            "gpu_compute_provider": "Kaggle",
            "max_session_hours": 3,
            "private_dataset": True,
            "dataset_quality_gate": True,
            "automatic_daily_schedule": False,
            "github_actions_is_orchestrator_not_gpu_host": True,
        },
        "safety": {
            "paid_resources_allowed": False,
            "secrets_returned": False,
            "training_started": False,
            "automatic_launch_enabled": False,
            "reason": "Le lancement est manuel depuis GitHub Actions ; aucun job n'a été lancé.",
        },
    }
