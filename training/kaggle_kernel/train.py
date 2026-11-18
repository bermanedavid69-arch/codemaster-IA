from __future__ import annotations
import json, os, runpy, sys, subprocess, shutil, hashlib
from datetime import datetime, timezone
from pathlib import Path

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
    )
    return all(item.is_file() for item in required)


def verify_training_payload(path: Path) -> None:
    manifest_path = path / "codemaster-payload-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise RuntimeError("Version du manifeste de scripts Kaggle inconnue.")

    required_scripts = ("train_qlora.py", "merge_adapter.py", "prepare_dataset.py", "check_dataset_quality.py")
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
    guard = merge_source.find("TORCHAO_AUDIT = _remove_unsupported_torchao()")
    torch_import = merge_source.find("import torch\n")
    peft_import = merge_source.find("from peft import PeftModel")
    if guard < 0 or torch_import < 0 or peft_import < 0 or guard > torch_import or guard > peft_import:
        raise RuntimeError(
            "Script de fusion Kaggle ancien ou non sécurisé : le contrôle TorchAO doit "
            "être exécuté avant les imports de torch et PEFT. Republie le dataset depuis la branche corrigée."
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
    # Install the complete Python stack before importing torch, PEFT or Transformers.
    subprocess.run([
        sys.executable, "-m", "pip", "install", "--retries", "5", "--timeout", "60",
        "--upgrade-strategy", "only-if-needed",
        "packaging==25.0", "transformers==4.57.6", "datasets==3.6.0",
        "peft==0.21.3", "bitsandbytes==0.50.2", "accelerate==1.12.0",
        "safetensors>=0.6.2,<1.0", "sentencepiece==0.2.1",
    ], check=True)
    subprocess.run([sys.executable, "-m", "pip", "uninstall", "-y", "torchao"],
                    check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    import importlib
    import importlib.util
    from importlib.metadata import PackageNotFoundError, version
    importlib.invalidate_caches()
    try:
        torchao_dist = version("torchao")
    except PackageNotFoundError:
        torchao_dist = None
    try:
        torchao_spec = importlib.util.find_spec("torchao")
        if torchao_spec is not None:
            import site
            import sysconfig
            allowed_roots = {Path(p).resolve() for p in site.getsitepackages()}
            purelib = sysconfig.get_paths().get("purelib")
            if purelib:
                allowed_roots.add(Path(purelib).resolve())
            for location in list(torchao_spec.submodule_search_locations or []):
                package_dir = Path(location).resolve()
                if package_dir.name == "torchao" and package_dir.parent in allowed_roots:
                    shutil.rmtree(package_dir)
            importlib.invalidate_caches()
            torchao_spec = importlib.util.find_spec("torchao")
    except (ImportError, ValueError) as exc:
        raise RuntimeError(f"Vérification TorchAO impossible : {exc}") from exc
    loaded_torchao_before_torch = sorted(
        name for name in sys.modules if name == "torchao" or name.startswith("torchao.")
    )
    if torchao_dist is not None or torchao_spec is not None or loaded_torchao_before_torch:
        raise RuntimeError(f"TorchAO non supprimé : distribution={torchao_dist!r}, "
                           f"module={getattr(torchao_spec, 'origin', None)!r}, "
                           f"modules_chargés={loaded_torchao_before_torch!r}")
    subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
    import torch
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

    # Reuse a previously recovered adapter if Kaggle attached it as an input dataset.
    recovered_adapters = []
    for config_file in INPUT_ROOT.rglob("adapter_config.json"):
        candidate = config_file.parent
        if (list(candidate.glob("adapter_model*.safetensors"))
                and (candidate / "training_metrics.json").is_file()
                and (candidate / "training_state.json").is_file()):
            recovered_adapters.append(candidate)
    if not (ADAPTER_DIR / "adapter_config.json").is_file() and recovered_adapters:
        if len(recovered_adapters) != 1:
            raise RuntimeError("Plusieurs adaptateurs LoRA candidats trouvés : "
                               + ", ".join(str(p) for p in recovered_adapters))
        shutil.copytree(recovered_adapters[0], ADAPTER_DIR, dirs_exist_ok=True)
        print(f"Adaptateur LoRA récupéré : {recovered_adapters[0]}")
    if (ADAPTER_DIR / "adapter_config.json").is_file() and (
        not (ADAPTER_DIR / "training_metrics.json").is_file()
        or not (ADAPTER_DIR / "training_state.json").is_file()
    ):
        raise RuntimeError(
            "Adaptateur trouvé mais preuves d'entraînement absentes (training_metrics.json/training_state.json). "
            "Il est conservé sans modification ; ne pas le promouvoir ni relancer un entraînement automatiquement."
        )
    if (ADAPTER_DIR / "adapter_config.json").is_file():
        recovered_state = json.loads((ADAPTER_DIR / "training_state.json").read_text(encoding="utf-8"))
        if recovered_state.get("training_complete") is True:
            print("Adaptateur déjà entraîné jusqu'au bout : entraînement ignoré, fusion seule.")
        else:
            resumable = [
                path for path in ADAPTER_DIR.glob("checkpoint-*")
                if (path / "trainer_state.json").is_file() and (path / "optimizer.pt").is_file()
            ]
            if not resumable:
                raise RuntimeError(
                    "L'adaptateur récupéré est incomplet et aucun checkpoint complet avec optimizer.pt "
                    "n'a été restauré. Adaptateur conservé ; aucun réentraînement depuis zéro ne sera lancé."
                )
            print("Adaptateur incomplet mais checkpoint exact disponible : reprise de l'entraînement.")
            runpy.run_path(str(dataset_dir / "prepare_dataset.py"), run_name="__main__")
            runpy.run_path(str(dataset_dir / "train_qlora.py"), run_name="__main__")
    else:
        runpy.run_path(str(dataset_dir / "prepare_dataset.py"), run_name="__main__")
        runpy.run_path(str(dataset_dir / "train_qlora.py"), run_name="__main__")
    import gc
    gc.collect()
    torch.cuda.empty_cache()
    package_audit = {}
    for package in ("torch","transformers","datasets","peft","bitsandbytes","accelerate","safetensors","packaging"):
        package_audit[package] = version(package)
    loaded_torchao = sorted(name for name in sys.modules if name == "torchao" or name.startswith("torchao."))
    if loaded_torchao:
        raise RuntimeError("Modules TorchAO chargés dans le processus principal : " + ", ".join(loaded_torchao[:20]))
    try:
        torchao_dist_after = version("torchao")
    except PackageNotFoundError:
        torchao_dist_after = None
    torchao_spec_after = importlib.util.find_spec("torchao")
    if torchao_dist_after is not None or torchao_spec_after is not None:
        raise RuntimeError("TorchAO est réapparu dans le processus principal : "
                           + json.dumps({"distribution":torchao_dist_after,
                                         "import_spec":getattr(torchao_spec_after,"origin",None),
                                         "loaded_modules":loaded_torchao}))
    print("Audit des versions et modules du processus principal : "
          + json.dumps({"packages":package_audit,"torchao_distribution_before_import":torchao_dist,
                        "torchao_distribution_after_training":torchao_dist_after,
                        "torchao_import_spec_after_training":None,
                        "torchao_loaded_modules":loaded_torchao},ensure_ascii=False))

    # Run the merge in a fresh interpreter. QLoRA imports may leave optional
    # TorchAO/PEFT modules resident in this process; the child process executes
    # the TorchAO compatibility guard before importing torch or PEFT.
    subprocess.run([sys.executable, str(dataset_dir / "merge_adapter.py")], check=True)

    if not (ADAPTER_DIR / "adapter_config.json").is_file() or not list(ADAPTER_DIR.glob("adapter_model*")):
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
        "package_audit": package_audit,
        "torchao_distribution": torchao_dist_after,
        "torchao_import_spec": None,
        "torchao_loaded_modules": loaded_torchao,
        "note": "Pilot candidate; promote only after same-split comparison.",
    }
    (OUTPUT_DIR / "codemaster-training-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Entraînement pilote et fusion terminés.")


if __name__ == "__main__":
    main()
