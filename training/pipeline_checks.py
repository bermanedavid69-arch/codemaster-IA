"""Contrôles partagés du pipeline d'entraînement CodeMaster.

Ce module n'utilise que la bibliothèque standard : il est exécutable sans GPU,
sans torch et sans accès réseau, donc testable en CI et embarquable dans le
dataset Kaggle privé.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

# Exemples d'outils (ADB, JADX, Python, Burp Suite Community, Wireshark, SQLite)
# qui doivent toujours se retrouver dans le jeu d'entraînement final.
# Valeurs minimales : si un fichier est tronqué, le pipeline s'arrête.
PROTECTED_MIN_COUNTS: dict[str, int] = {
    "training/data/tooling/tooling_foundations_fr.jsonl": 29,
    "training/data/tooling/tooling_practical_exercises_100_fr.jsonl": 100,
}
PROTECTED_TOTAL_MIN = sum(PROTECTED_MIN_COUNTS.values())  # 129

DATASET_SLUG = "codemaster-training-data"
KERNEL_SLUG = "codemaster-private-training"

REQUIRED_DATA_FILES = ("train.jsonl", "eval.jsonl", "manifest.json")
REQUIRED_SCRIPTS = (
    "train_qlora.py",
    "merge_adapter.py",
    "prepare_dataset.py",
    "check_dataset_quality.py",
    "pipeline_checks.py",
    "smoke_test.py",
    "evaluate_model.py",
)

STATUS_FILE = "codemaster-run-status.json"
TRAINING_RESULT_FILE = "training_result.json"
STATE_COMPLETED = "completed"
STATE_PARTIAL = "partial_time_limit"
STATE_INTERRUPTED = "interrupted"
STATE_FAILED = "failed"
ALL_STATES = (STATE_COMPLETED, STATE_PARTIAL, STATE_INTERRUPTED, STATE_FAILED)


class PipelineError(RuntimeError):
    """Erreur de base : le pipeline s'arrête avec un diagnostic explicite."""


class DatasetMountError(PipelineError):
    """Le dataset n'est pas monté à l'endroit attendu dans Kaggle."""


class DatasetContentError(PipelineError):
    """Le dataset est monté mais incomplet, corrompu ou obsolète."""


class GPUUnavailableError(PipelineError):
    """Aucun GPU CUDA utilisable (ou mémoire insuffisante)."""


class CheckpointSaveError(PipelineError):
    """Échec de sauvegarde d'un checkpoint, d'un adaptateur ou d'un modèle."""


class ArtifactValidationError(PipelineError):
    """L'artefact final est absent, incomplet ou invalide."""


# --------------------------------------------------------------------------
# Journaux structurés (une ligne JSON par événement, jamais de secret)
# --------------------------------------------------------------------------
def log_event(event: str, **fields: Any) -> None:
    record = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "event": event}
    record.update(fields)
    print(json.dumps(record, ensure_ascii=False, default=str), flush=True)


# --------------------------------------------------------------------------
# Fichiers et empreintes
# --------------------------------------------------------------------------
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def count_jsonl_records(path: Path) -> int:
    count = 0
    with Path(path).open("r", encoding="utf-8") as handle:
        for raw in handle:
            if raw.strip():
                count += 1
    return count


def write_json_atomic(path: Path, payload: Any) -> None:
    """Écrit un JSON via un fichier temporaire pour qu'une coupure ne laisse pas un fichier partiel."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def compute_dataset_fingerprint(builder_version: str, train_sha256: str, eval_sha256: str) -> str:
    """Empreinte déterministe : ne dépend ni de la date ni de la machine."""
    return sha256_bytes(f"{builder_version}\n{train_sha256}\n{eval_sha256}".encode("utf-8"))


# --------------------------------------------------------------------------
# Contenu du dataset (payload local ou dataset monté dans Kaggle)
# --------------------------------------------------------------------------
def verify_dataset_contents(dataset_dir: Path, expected_fingerprint: str | None = None) -> dict:
    """Vérifie fichiers, empreintes, nombre d'exemples et version. Lève DatasetContentError."""
    dataset_dir = Path(dataset_dir)
    data_dir = dataset_dir / "data"
    missing = [f"data/{n}" for n in REQUIRED_DATA_FILES if not (data_dir / n).is_file()]
    missing += [n for n in REQUIRED_SCRIPTS if not (dataset_dir / n).is_file()]
    if missing:
        raise DatasetContentError(
            f"Dataset incomplet dans {dataset_dir} : fichiers manquants = {sorted(missing)}"
        )
    try:
        manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetContentError(f"manifest.json illisible : {exc}") from exc
    if not isinstance(manifest, dict) or "files" not in manifest or "dataset_fingerprint" not in manifest:
        raise DatasetContentError(
            "manifest.json sans 'files' ni 'dataset_fingerprint' : dataset produit par un ancien constructeur."
        )
    if expected_fingerprint and manifest["dataset_fingerprint"] != expected_fingerprint:
        raise DatasetContentError(
            "Version du dataset obsolète ou inattendue : "
            f"manifeste={str(manifest['dataset_fingerprint'])[:12]}… attendu={expected_fingerprint[:12]}…"
        )
    counts: dict[str, int] = {}
    for name in ("train.jsonl", "eval.jsonl"):
        declared = manifest["files"].get(name)
        if not isinstance(declared, dict):
            raise DatasetContentError(f"manifest.json ne décrit pas {name}")
        path = data_dir / name
        actual_sha = sha256_file(path)
        if actual_sha != declared.get("sha256"):
            raise DatasetContentError(
                f"{name} ne correspond pas au manifeste (SHA-256 différent) : dataset corrompu ou incomplet."
            )
        actual_count = count_jsonl_records(path)
        if actual_count != declared.get("examples"):
            raise DatasetContentError(
                f"{name} : {actual_count} exemples lus, {declared.get('examples')} attendus par le manifeste."
            )
        counts[name] = actual_count
    protected = manifest.get("protected_examples")
    if protected is not None:
        total = protected.get("total_in_train", 0)
        required = protected.get("total_required_min", PROTECTED_TOTAL_MIN)
        if total < required:
            raise DatasetContentError(
                f"Exemples d'outils protégés insuffisants dans le train : {total}/{required}."
            )
    return {
        "dataset_dir": str(dataset_dir),
        "fingerprint": manifest["dataset_fingerprint"],
        "train_examples": counts["train.jsonl"],
        "eval_examples": counts["eval.jsonl"],
        "protected_in_train": (protected or {}).get("total_in_train"),
    }


def check_loaded_counts(manifest_path: Path, n_train: int, n_eval: int) -> None:
    """Le nombre d'exemples réellement chargés doit égaler celui du manifeste."""
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    files = manifest.get("files", {})
    exp_train = files.get("train.jsonl", {}).get("examples")
    exp_eval = files.get("eval.jsonl", {}).get("examples")
    if exp_train is None or exp_eval is None:
        raise DatasetContentError("Manifeste sans comptage d'exemples : impossible de confirmer le chargement.")
    if (n_train, n_eval) != (exp_train, exp_eval):
        raise DatasetContentError(
            f"Exemples chargés ({n_train} train / {n_eval} eval) ≠ préparés ({exp_train} / {exp_eval})."
        )


# --------------------------------------------------------------------------
# GPU, disque, sauvegardes
# --------------------------------------------------------------------------
def preflight_gpu(torch_module: Any, min_total_gb: float = 12.0, min_free_gb: float = 10.0) -> dict:
    if not torch_module.cuda.is_available():
        raise GPUUnavailableError(
            "Aucun GPU CUDA attribué à cette session. Vérifie enable_gpu / l'accélérateur du kernel et le quota GPU Kaggle."
        )
    name = torch_module.cuda.get_device_name(0)
    free_b, total_b = torch_module.cuda.mem_get_info(0)
    free_gb, total_gb = free_b / 1024**3, total_b / 1024**3
    if total_gb < min_total_gb:
        raise GPUUnavailableError(
            f"GPU {name} : {total_gb:.1f} Go de mémoire, au moins {min_total_gb:.0f} Go attendus (T4 16 Go)."
        )
    if free_gb < min_free_gb:
        raise GPUUnavailableError(
            f"GPU {name} : seulement {free_gb:.1f} Go libres sur {total_gb:.1f} Go (minimum {min_free_gb:.0f} Go)."
        )
    info = {"name": name, "total_gb": round(total_gb, 2), "free_gb": round(free_gb, 2)}
    log_event("gpu_preflight_ok", **info)
    return info


def ensure_free_space(path: Path, min_gb: float) -> float:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    free_gb = shutil.disk_usage(path).free / 1024**3
    if free_gb < min_gb:
        raise CheckpointSaveError(
            f"Espace disque insuffisant dans {path} : {free_gb:.1f} Go libres, {min_gb:.0f} Go requis."
        )
    return free_gb


def safe_save(action: Callable[[], Any], what: str, destination: Path) -> Any:
    """Exécute une sauvegarde et transforme toute erreur en CheckpointSaveError explicite."""
    try:
        return action()
    except Exception as exc:  # noqa: BLE001 - on veut tout signaler clairement
        raise CheckpointSaveError(
            f"Échec de sauvegarde de {what} dans {destination} : {type(exc).__name__}: {exc}"
        ) from exc


# --------------------------------------------------------------------------
# État du run : terminé, partiel (limite de temps), interrompu, échoué
# --------------------------------------------------------------------------
def classify_training(result: dict) -> str:
    if result.get("interrupted"):
        return STATE_INTERRUPTED
    step = int(result.get("global_step") or 0)
    max_steps = int(result.get("max_steps") or 0)
    if step <= 0:
        return STATE_FAILED
    if result.get("stopped_by_time_limit") and step < max_steps:
        return STATE_PARTIAL
    if max_steps > 0 and step >= max_steps:
        return STATE_COMPLETED
    return STATE_FAILED


def write_status(output_dir: Path, state: str, **details: Any) -> Path:
    if state not in ALL_STATES:
        raise ValueError(f"État inconnu : {state}")
    path = Path(output_dir) / STATUS_FILE
    payload = {"state": state, "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    payload.update(details)
    write_json_atomic(path, payload)
    log_event("run_status", state=state, **{k: v for k, v in details.items() if k != "traceback"})
    return path


def read_status(output_dir: Path) -> dict:
    path = Path(output_dir) / STATUS_FILE
    if not path.is_file():
        raise ArtifactValidationError(f"Fichier d'état absent : {path.name} (le kernel n'a pas terminé proprement).")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactValidationError(f"Fichier d'état illisible : {exc}") from exc
    if data.get("state") not in ALL_STATES:
        raise ArtifactValidationError(f"État invalide dans {path.name} : {data.get('state')!r}")
    return data


# --------------------------------------------------------------------------
# Artefacts finaux
# --------------------------------------------------------------------------
def check_safetensors(path: Path) -> None:
    """Contrôle d'intégrité léger : en-tête lisible et fichier au moins aussi long que déclaré."""
    path = Path(path)
    size = path.stat().st_size
    if size < 16:
        raise ArtifactValidationError(f"{path.name} est vide ou trop petit ({size} octets).")
    with path.open("rb") as handle:
        header_len = int.from_bytes(handle.read(8), "little")
        if header_len <= 0 or header_len > size - 8:
            raise ArtifactValidationError(f"{path.name} : en-tête safetensors invalide.")
        try:
            header = json.loads(handle.read(header_len).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ArtifactValidationError(f"{path.name} : en-tête safetensors illisible ({exc}).") from exc
    end = 0
    for key, meta in header.items():
        if key == "__metadata__":
            continue
        offsets = meta.get("data_offsets") if isinstance(meta, dict) else None
        if not offsets or len(offsets) != 2:
            raise ArtifactValidationError(f"{path.name} : tenseur {key} sans offsets valides.")
        end = max(end, offsets[1])
    if size < 8 + header_len + end:
        raise ArtifactValidationError(f"{path.name} est tronqué (données manquantes).")


def validate_artifacts(
    output_dir: Path,
    allowed_states: Iterable[str] = (STATE_COMPLETED,),
    min_merged_bytes: int = 1_000_000_000,
    min_adapter_bytes: int = 100_000,
) -> dict:
    """Valide un répertoire de sortie Kaggle téléchargé. Lève ArtifactValidationError."""
    output_dir = Path(output_dir)
    allowed = tuple(allowed_states)
    status = read_status(output_dir)
    if status["state"] not in allowed:
        raise ArtifactValidationError(
            f"État du run = {status['state']!r} (acceptés : {list(allowed)}). "
            f"Détail : {status.get('error') or status.get('reason') or 'aucun'}"
        )
    adapter = output_dir / "codemaster-lora"
    merged = output_dir / "codemaster-merged"
    problems: list[str] = []
    for name in ("adapter_config.json", "adapter_model.safetensors", "training_metrics.json"):
        if not (adapter / name).is_file():
            problems.append(f"codemaster-lora/{name} absent")
    if (adapter / "adapter_model.safetensors").is_file():
        if (adapter / "adapter_model.safetensors").stat().st_size < min_adapter_bytes:
            problems.append("adapter_model.safetensors trop petit")
    if not (merged / "config.json").is_file():
        problems.append("codemaster-merged/config.json absent")
    if not any((merged / n).is_file() for n in ("tokenizer.json", "tokenizer_config.json")):
        problems.append("codemaster-merged : tokenizer absent")
    shards = sorted(merged.glob("*.safetensors")) if merged.is_dir() else []
    if not shards:
        problems.append("codemaster-merged : aucun fichier .safetensors")
    elif sum(p.stat().st_size for p in shards) < min_merged_bytes:
        problems.append("codemaster-merged : poids trop petits (sauvegarde interrompue ?)")
    if problems:
        raise ArtifactValidationError("Artefact final invalide : " + " ; ".join(problems))
    for path in [adapter / "adapter_model.safetensors", *shards]:
        check_safetensors(path)
    try:
        metrics = json.loads((adapter / "training_metrics.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArtifactValidationError(f"training_metrics.json illisible : {exc}") from exc
    if not isinstance(metrics, list) or not metrics:
        raise ArtifactValidationError("training_metrics.json vide : aucun pas d'entraînement enregistré.")
    return {"state": status["state"], "shards": len(shards), "status": status}
