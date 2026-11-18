from __future__ import annotations

import importlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone

INPUT_ROOT = Path("/kaggle/input")
OUTPUT_ROOT = Path("/kaggle/working")
ADAPTER_ROOT = OUTPUT_ROOT / "codemaster-lora"
MERGED_ROOT = OUTPUT_ROOT / "codemaster-merged"
BASE_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"


def find_adapter() -> Path:
    matches = []
    for config in INPUT_ROOT.rglob("adapter_config.json"):
        folder = config.parent
        if (list(folder.glob("adapter_model*.safetensors"))
                and (folder / "training_metrics.json").is_file()
                and (folder / "training_state.json").is_file()):
            matches.append(folder)
    if len(matches) != 1:
        raise RuntimeError(
            "Il faut exactement un adaptateur LoRA récupéré avec ses preuves. "
            f"Candidats trouvés : {[str(p) for p in matches]}"
        )
    return matches[0]


def main() -> None:
    if not INPUT_ROOT.is_dir():
        raise RuntimeError("/kaggle/input est absent : le dataset privé n'est pas monté.")

    source_adapter = find_adapter()
    state = json.loads((source_adapter / "training_state.json").read_text(encoding="utf-8"))
    if state.get("training_complete") is not True:
        raise RuntimeError(
            "L'entraînement indiqué dans training_state.json n'est pas terminé. "
            "Fusion refusée : aucun nouvel entraînement ne sera lancé."
        )

    config = json.loads((source_adapter / "adapter_config.json").read_text(encoding="utf-8"))
    if str(config.get("peft_type", "")).upper() != "LORA":
        raise RuntimeError("L'adaptateur récupéré n'est pas de type LoRA.")
    configured_base = str(config.get("base_model_name_or_path") or "").rstrip("/")
    if configured_base and configured_base != BASE_MODEL:
        raise RuntimeError(
            f"Base incompatible : adaptateur={configured_base}, attendu={BASE_MODEL}."
        )

    if ADAPTER_ROOT.exists():
        shutil.rmtree(ADAPTER_ROOT)
    shutil.copytree(source_adapter, ADAPTER_ROOT)

    subprocess.run([
        sys.executable, "-m", "pip", "install", "--retries", "5", "--timeout", "60",
        "--upgrade-strategy", "only-if-needed",
        "packaging==25.0", "transformers==4.57.6", "peft==0.21.3",
        "accelerate==1.12.0", "safetensors>=0.6.2,<1.0",
        "sentencepiece==0.2.1",
    ], check=True)

    subprocess.run(
        [sys.executable, "-m", "pip", "uninstall", "-y", "torchao"],
        check=False, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=180,
    )
    importlib.invalidate_caches()
    try:
        from importlib.metadata import PackageNotFoundError, version
        torchao_version = version("torchao")
    except PackageNotFoundError:
        torchao_version = None
    torchao_spec = importlib.util.find_spec("torchao")
    if torchao_version is not None or torchao_spec is not None:
        raise RuntimeError(
            "TorchAO n'a pas été complètement retiré avant la fusion : "
            f"distribution={torchao_version!r}, "
            f"module={getattr(torchao_spec, 'origin', None)!r}"
        )

    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("Aucun GPU CUDA n'a été attribué par Kaggle.")
    gpu = torch.cuda.get_device_properties(0)
    if gpu.total_memory < 12 * 1024**3:
        raise RuntimeError(
            f"GPU insuffisant : {gpu.total_memory / 1024**3:.1f} Gio ; 12 Gio minimum."
        )
    free_disk = shutil.disk_usage(OUTPUT_ROOT).free
    if free_disk < 10 * 1024**3:
        raise RuntimeError(
            f"Espace disque insuffisant : {free_disk / 1024**3:.1f} Gio ; 10 Gio minimum."
        )

    merge_script = Path(__file__).with_name("merge_adapter.py")
    if not merge_script.is_file():
        raise FileNotFoundError("merge_adapter.py absent du kernel de fusion.")

    os.environ["CODEMASTER_BASE_MODEL"] = BASE_MODEL
    os.environ["CODEMASTER_ADAPTER_DIR"] = str(ADAPTER_ROOT)
    os.environ["CODEMASTER_MERGED_DIR"] = str(MERGED_ROOT)

    print(f"Adaptateur vérifié : {source_adapter}")
    print(f"GPU attribué : {torch.cuda.get_device_name(0)}")
    print("État entraînement : terminé. Lancement de la fusion seule.")
    subprocess.run([sys.executable, str(merge_script)], check=True)

    report_path = MERGED_ROOT / "merge-report.json"
    config_path = MERGED_ROOT / "config.json"
    weight_files = list(MERGED_ROOT.glob("*.safetensors"))
    if not report_path.is_file() or not config_path.is_file() or not weight_files:
        raise RuntimeError("La sortie de fusion est incomplète.")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("status") != "passed":
        raise RuntimeError("Le rapport de fusion n'indique pas status=passed.")

    manifest = {
        "project": "CodeMaster AI",
        "operation": "merge_only",
        "status": "passed",
        "base_model": BASE_MODEL,
        "gpu": torch.cuda.get_device_name(0),
        "source_adapter": str(source_adapter),
        "merged_model": str(MERGED_ROOT),
        "weight_files": [p.name for p in weight_files],
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "training_restarted": False,
        "merge_report": report,
    }
    (OUTPUT_ROOT / "codemaster-merge-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("CODEMASTER_MERGE_STATUS=PASSED")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
