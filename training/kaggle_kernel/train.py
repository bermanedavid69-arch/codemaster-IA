from __future__ import annotations
import json, os, runpy, sys, subprocess, shutil, hashlib, re, re
from datetime import datetime, timezone
from pathlib import Path
import torch

INPUT_ROOT = Path("/kaggle/input")
EXPECTED_DATASET_DIR = INPUT_ROOT / "codemaster-training-data"
OUTPUT_DIR = Path("/kaggle/working")
ADAPTER_DIR = OUTPUT_DIR / "codemaster-lora"
MERGED_DIR = OUTPUT_DIR / "codemaster-merged"
MAX_TRAINING_SECONDS = 18000
MAX_SEQUENCE_LENGTH = 1024


def is_training_dataset(path: Path) -> bool:
    required = (
        path / "train_qlora.py",
        path / "merge_adapter.py",
        path / "prepare_dataset.py",
        path / "check_dataset_quality.py",
        path / "data" / "train.jsonl",
        path / "data" / "eval.jsonl",
        path / "data" / "manifest.json",
        path / "codemaster-payload-manifest.json",
        path / "constraints-kaggle.txt",
        path / "constraints-kaggle.txt",
    )
    return all(item.is_file() for item in required)


def verify_training_payload(path: Path) -> None:
    manifest_path = path / "codemaster-payload-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise RuntimeError("Version du manifeste de scripts Kaggle inconnue.")

    required_scripts = ("train_qlora.py", "merge_adapter.py", "prepare_dataset.py", "check_dataset_quality.py", "constraints-kaggle.txt")
    hashes = manifest.get("scripts", {})
    for name in required_scripts:
        script_path = path / name
        expected = hashes.get(name)
        if not script_path.is_file() or not isinstance(expected, str):
            raise RuntimeError(f"Payload Kaggle incomplet : empreinte absente pour {name}.")
        actual = hashlib.sha256(script_path.read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError(f"Payload Kaggle altéré ou périmé : empreinte incorrecte pour {name}.")

    merge_source = (path / "merge_adapter.py").read_text(encoding="utf-8")
    lines = merge_source.splitlines()
    guard_lines = [index for index, line in enumerate(lines) if line == "_remove_unsupported_torchao()"]
    torch_import = next((index for index, line in enumerate(lines) if line == "import torch"), -1)
    peft_import = next((index for index, line in enumerate(lines) if line == "from peft import PeftModel"), -1)
    guard = guard_lines[-1] if guard_lines else -1
    if guard < 0 or torch_import < 0 or peft_import < 0 or not (guard < torch_import and guard < peft_import):
        raise RuntimeError(
            "Script de fusion Kaggle ancien ou non sécurisé : l’appel du garde TorchAO doit "
            "être une ligne autonome avant les imports de torch et PEFT. Republie le dataset corrigé."
        )
    print("Intégrité du payload Kaggle validée : scripts et garde TorchAO conformes.")


def locate_dataset() -> Path:
    # Prefer the canonical Kaggle mount, but do not assume Kaggle always
    # exposes a dataset under exactly the slug used in its metadata.
    if is_training_dataset(EXPECTED_DATASET_DIR):
        return EXPECTED_DATASET_DIR

    matches = []
    if INPUT_ROOT.is_dir():
        for candidate_file in INPUT_ROOT.rglob("train_qlora.py"):
            candidate = candidate_file.parent
            if is_training_dataset(candidate):
                matches.append(candidate)

    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise RuntimeError(
            "Plusieurs datasets CodeMaster complets ont été trouvés : "
            + ", ".join(str(path) for path in matches)
            + ". Corrige dataset_sources pour n'en attacher qu'un."
        )

    visible = []
    if INPUT_ROOT.is_dir():
        visible = sorted(str(path.relative_to(INPUT_ROOT)) for path in INPUT_ROOT.iterdir())
    raise FileNotFoundError(
        "Dataset CodeMaster absent ou incomplet dans /kaggle/input. "
        f"Chemin attendu : {EXPECTED_DATASET_DIR}. "
        f"Éléments visibles : {visible}. "
        "Vérifie que le dataset privé username/codemaster-training-data est "
        "bien attaché au kernel Kaggle et que sa dernière version est publiée."
    )


def main():
    if not torch.cuda.is_available():
        raise RuntimeError("Aucun GPU CUDA n'a été attribué à cette session Kaggle.")

    dataset_dir = locate_dataset()
    verify_training_payload(dataset_dir)
    data_dir = dataset_dir / "data"
    os.environ["CODEMASTER_DATA_DIR"] = str(data_dir)
    os.environ["CODEMASTER_OUTPUT_DIR"] = str(ADAPTER_DIR)
    os.environ["CODEMASTER_ADAPTER_DIR"] = str(ADAPTER_DIR)
    os.environ["CODEMASTER_MERGED_DIR"] = str(MERGED_DIR)
    os.environ["CODEMASTER_MAX_TRAINING_SECONDS"] = str(MAX_TRAINING_SECONDS)
    os.environ["CODEMASTER_MAX_LENGTH"] = str(MAX_SEQUENCE_LENGTH)
    sys.path.insert(0, str(dataset_dir))

    print(f"Dataset CodeMaster détecté : {dataset_dir}")
    gpu = torch.cuda.get_device_properties(0)
    free_disk = shutil.disk_usage(OUTPUT_DIR).free
    print(f"GPU : {torch.cuda.get_device_name(0)} ({gpu.total_memory / 1024**3:.1f} GiB)")
    print(f"Espace disque libre : {free_disk / 1024**3:.1f} GiB")
    if gpu.total_memory < 12 * 1024**3:
        raise RuntimeError("Mémoire GPU insuffisante : une Tesla T4 de 16 Go ou équivalent est requise.")
    if free_disk < 10 * 1024**3:
        raise RuntimeError("Espace disque insuffisant : au moins 10 Gio libres sont requis pour les poids et la fusion.")
    print(f"Durée maximale d'entraînement : {MAX_TRAINING_SECONDS // 60} minutes")

    resume_candidates = []
    for state_file in INPUT_ROOT.rglob("trainer_state.json"):
        checkpoint = state_file.parent
        if not checkpoint.name.startswith("checkpoint-") or not (checkpoint / "optimizer.pt").is_file():
            continue
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
            step = int(state.get("global_step", checkpoint.name.rsplit("-", 1)[1]))
        except Exception:
            continue
        resume_candidates.append((step, checkpoint))
    if resume_candidates:
        step, source_checkpoint = max(resume_candidates, key=lambda item: item[0])
        ADAPTER_DIR.mkdir(parents=True, exist_ok=True)
        destination = ADAPTER_DIR / source_checkpoint.name
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(source_checkpoint, destination)
        print(f"Checkpoint persistant restauré : {destination} (étape {step}).")
    else:
        print("Aucun checkpoint persistant trouvé : premier entraînement.")

    constraints_file = dataset_dir / "constraints-kaggle.txt"
    if not constraints_file.is_file():
        raise RuntimeError("Fichier de versions figées constraints-kaggle.txt absent du dataset Kaggle.")
    subprocess.run([
        sys.executable, "-m", "pip", "install", "--retries", "5", "--timeout", "60",
        "-c", str(constraints_file), "transformers", "peft", "accelerate",
        "bitsandbytes", "datasets", "sentencepiece", "safetensors", "packaging",
    ], check=True)
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"], check=True)
    # Fail before loading the base model if CUDA, corpus, disk or dependencies are unhealthy.
    subprocess.run([
        sys.executable, str(Path(__file__).with_name("preflight.py")),
        "--dataset-dir", str(dataset_dir), "--output-dir", str(ADAPTER_DIR),
    ], check=True)
    import importlib.util
    if importlib.util.find_spec("torchao") is not None:
        raise RuntimeError("torchao reste installé malgré la désinstallation ; fusion interrompue pour éviter le conflit de versions.")
    import inspect
    import transformers
    from transformers import TrainingArguments
    if "eval_strategy" not in inspect.signature(TrainingArguments).parameters:
        raise RuntimeError(
            f"Version Transformers incompatible : {transformers.__version__}. "
            "TrainingArguments doit accepter eval_strategy."
        )
    TrainingArguments(
        output_dir=str(OUTPUT_DIR / "preflight"),
        eval_strategy="epoch", save_strategy="epoch", report_to="none",
    )
    print(f"Pré-vol logiciel validé : Transformers {transformers.__version__}")

    runpy.run_path(str(dataset_dir / "prepare_dataset.py"), run_name="__main__")
    runpy.run_path(str(dataset_dir / "train_qlora.py"), run_name="__main__")
    import gc
    gc.collect()
    torch.cuda.empty_cache()

    # Run the merge in a fresh interpreter. QLoRA imports may leave optional
    # TorchAO/PEFT modules resident in this process; the child process executes
    # the TorchAO compatibility guard before importing torch or PEFT.
    if MERGED_DIR.exists():
        shutil.rmtree(MERGED_DIR)
    subprocess.run([sys.executable, str(dataset_dir / "merge_adapter.py")], check=True)

    if not (ADAPTER_DIR / "adapter_config.json").is_file() or not list(ADAPTER_DIR.glob("adapter_model.*")):
        raise RuntimeError("Artefact LoRA incomplet : configuration ou poids manquants.")
    if not (MERGED_DIR / "config.json").is_file() or not list(MERGED_DIR.glob("*.safetensors")):
        raise RuntimeError("Modèle fusionné incomplet : config.json ou poids safetensors manquants.")

    metrics_path = ADAPTER_DIR / "training_metrics.json"
    if not metrics_path.is_file():
        raise RuntimeError("Métriques d'entraînement absentes : comparaison du modèle impossible.")
    metric_history = json.loads(metrics_path.read_text(encoding="utf-8"))
    eval_losses = [
        float(item["eval_loss"]) for item in metric_history
        if isinstance(item, dict) and isinstance(item.get("eval_loss"), (int, float))
    ]
    if not eval_losses:
        raise RuntimeError("Aucune eval_loss mesurée : le candidat ne peut pas être comparé.")
    eval_file = data_dir / "eval.jsonl"
    eval_sha256 = hashlib.sha256(eval_file.read_bytes()).hexdigest()
    base_model = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
    training_state_path = ADAPTER_DIR / "training_state.json"
    if not training_state_path.is_file():
        raise RuntimeError("État d'entraînement absent : impossible de savoir si le cycle est terminé.")
    training_state = json.loads(training_state_path.read_text(encoding="utf-8"))
    manifest = {
        "project": "CodeMaster AI",
        "specialization": "cybersecurity_defensive_authorized_audit",
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "gpu": torch.cuda.get_device_name(0),
        "dataset_directory": str(dataset_dir),
        "adapter_directory": str(ADAPTER_DIR),
        "merged_model_directory": str(MERGED_DIR),
        "training_limit_seconds": MAX_TRAINING_SECONDS,
        "base_model": base_model,
        "eval_loss": float(training_state["final_eval_loss"]),
        "eval_dataset_sha256": eval_sha256,
        "eval_loss_history": eval_losses,
        "training_complete": bool(training_state.get("training_complete", False)),
        "training_global_step": training_state.get("global_step"),
        "training_max_steps": training_state.get("max_steps"),
        "training_epochs_target": training_state.get("num_train_epochs"),
        "training_epoch": training_state.get("epoch"),
        "train_examples": sum(1 for line in (data_dir / "train.jsonl").open(encoding="utf-8") if line.strip()),
        "eval_examples": sum(1 for line in eval_file.open(encoding="utf-8") if line.strip()),
        "note": "Pilot candidate; promote only after same-split comparison.",
    }
    (OUTPUT_DIR / "codemaster-training-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Entraînement pilote et fusion terminés.")


if __name__ == "__main__":
    main()
