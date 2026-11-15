"""Script exécuté par le kernel Kaggle privé de CodeMaster.

Le workflow GitHub Actions remplace le marqueur de configuration ci-dessous par la
configuration réelle (propriétaire, slug du dataset, empreinte attendue, durée).
Ce fichier doit rester utilisable tel quel (valeurs par défaut) pour les tests.
"""
from __future__ import annotations

import importlib.metadata as importlib_metadata
import json
import os
import runpy
import signal
import subprocess
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

EMBEDDED_CONFIG_JSON = "__CODEMASTER_CONFIG__"
UNRENDERED = "__CODEMASTER" + "_CONFIG__"
DEFAULT_CONFIG = {
    "owner": "",
    "dataset_slug": "codemaster-training-data",
    "dataset_fingerprint": None,
    "max_training_seconds": 10800,
}
INPUT_ROOT = Path("/kaggle/input")
OUTPUT_DIR = Path("/kaggle/working")
ADAPTER_DIR = OUTPUT_DIR / "codemaster-lora"
MERGED_DIR = OUTPUT_DIR / "codemaster-merged"
STATUS_FILE = "codemaster-run-status.json"
MAX_SEARCH_DEPTH = 4


class KernelMountError(RuntimeError):
    pass


def load_config() -> dict:
    config = dict(DEFAULT_CONFIG)
    if EMBEDDED_CONFIG_JSON != UNRENDERED:
        config.update(json.loads(EMBEDDED_CONFIG_JSON))
    return config


def _read_fingerprint(directory: Path) -> str | None:
    try:
        manifest = json.loads((directory / "data" / "manifest.json").read_text(encoding="utf-8"))
        return manifest.get("dataset_fingerprint")
    except (OSError, json.JSONDecodeError):
        return None


def _describe_tree(root: Path, limit: int = 60) -> list[str]:
    lines: list[str] = []
    if not root.exists():
        return [f"(le dossier {root} n'existe pas)"]
    for current, dirs, files in os.walk(root):
        depth = Path(current).relative_to(root).parts
        if len(depth) >= MAX_SEARCH_DEPTH:
            dirs[:] = []
        for name in sorted(dirs) + sorted(files):
            lines.append(str(Path(current, name)))
            if len(lines) >= limit:
                return lines + ["…"]
    return lines or ["(vide)"]


def locate_dataset_dir(input_root: Path, config: dict, strict: bool = False) -> Path:
    """Retourne le dossier du dataset monté, en vérifiant le slug exact attendu.

    1. /kaggle/input/<slug> (chemin attendu)
    2. /kaggle/input/datasets/<propriétaire>/<slug> (autre convention de montage)
    3. Sinon, recherche d'un dossier contenant data/manifest.json dont l'empreinte égale celle
       attendue : le contenu est alors prouvé identique, un avertissement indique le vrai chemin
       (refusé si strict=True).
    """
    input_root = Path(input_root)
    slug, owner = config["dataset_slug"], config.get("owner", "")
    candidates = [input_root / slug]
    if owner:
        candidates.append(input_root / "datasets" / owner / slug)
    for candidate in candidates:
        if (candidate / "data" / "manifest.json").is_file():
            return candidate
    expected = config.get("dataset_fingerprint")
    if expected and not strict and input_root.is_dir():
        for current, dirs, _files in os.walk(input_root):
            current_path = Path(current)
            if len(current_path.relative_to(input_root).parts) >= MAX_SEARCH_DEPTH:
                dirs[:] = []
                continue
            if _read_fingerprint(current_path) == expected:
                print(json.dumps({"event": "dataset_mount_mismatch", "expected": str(candidates[0]),
                                  "found": str(current_path), "action": "utilisation après vérification de l'empreinte"}),
                      flush=True)
                return current_path
    listing = "\n  ".join(_describe_tree(input_root))
    raise KernelMountError(
        f"Dataset Kaggle privé introuvable à l'emplacement attendu : {candidates[0]}\n"
        f"Chemins essayés : {[str(c) for c in candidates]}\n"
        f"Contenu réel de {input_root} :\n  {listing}\n"
        "Causes probables : dataset non attaché au kernel, slug différent, ou dataset pas encore disponible."
    )


def _minimal_status(state: str, **details) -> None:
    """Écriture d'état utilisable avant l'import de pipeline_checks (dataset introuvable)."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"state": state, "written_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **details}
    tmp = OUTPUT_DIR / (STATUS_FILE + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, OUTPUT_DIR / STATUS_FILE)


def _check_versions() -> dict:
    versions = {name: importlib_metadata.version(name) for name in
                ("transformers", "datasets", "peft", "bitsandbytes", "accelerate", "torch")}
    major, minor = (int(x) for x in versions["transformers"].split(".")[:2])
    if major != 4 or minor < 46:
        raise RuntimeError(f"transformers {versions['transformers']} incompatible (4.46 ≤ version < 5 attendue).")
    return versions


def _on_sigterm(signum, frame):  # noqa: ARG001
    raise KeyboardInterrupt("SIGTERM reçu : arrêt demandé par Kaggle")


def main() -> None:
    config = load_config()
    signal.signal(signal.SIGTERM, _on_sigterm)
    pc = None
    try:
        dataset_dir = locate_dataset_dir(INPUT_ROOT, config)
        sys.path.insert(0, str(dataset_dir))
        import pipeline_checks as pc  # noqa: PLC0415 - disponible seulement une fois le dataset localisé

        pc.log_event("dataset_located", path=str(dataset_dir))
        summary = pc.verify_dataset_contents(dataset_dir, expected_fingerprint=config.get("dataset_fingerprint"))
        pc.log_event("dataset_verified", **summary)

        import torch  # noqa: PLC0415

        gpu = pc.preflight_gpu(torch)
        pc.ensure_free_space(OUTPUT_DIR, 8)

        os.environ["CODEMASTER_DATA_DIR"] = str(dataset_dir / "data")
        os.environ["CODEMASTER_OUTPUT_DIR"] = str(ADAPTER_DIR)
        os.environ["CODEMASTER_ADAPTER_DIR"] = str(ADAPTER_DIR)
        os.environ["CODEMASTER_MERGED_DIR"] = str(MERGED_DIR)
        os.environ["CODEMASTER_RESULT_FILE"] = str(OUTPUT_DIR / pc.TRAINING_RESULT_FILE)
        os.environ["CODEMASTER_MAX_TRAINING_SECONDS"] = str(config["max_training_seconds"])

        subprocess.run([
            sys.executable, "-m", "pip", "install", "-q",
            "transformers>=4.46,<5", "datasets>=3,<4", "peft>=0.14,<1",
            "bitsandbytes>=0.45,<1", "accelerate>=1,<2", "sentencepiece>=0.2,<1",
        ], check=True)
        versions = _check_versions()
        pc.log_event("libraries", **versions)

        runpy.run_path(str(dataset_dir / "prepare_dataset.py"), run_name="__main__")
        # Mini-cycle réel (4 pas, checkpoint, rechargement) : échoue vite, avant la session longue.
        runpy.run_path(str(dataset_dir / "smoke_test.py"), run_name="__main__")
        runpy.run_path(str(dataset_dir / "train_qlora.py"), run_name="__main__")

        result_path = OUTPUT_DIR / pc.TRAINING_RESULT_FILE
        if not result_path.is_file():
            raise RuntimeError("train_qlora.py n'a écrit aucun résultat d'entraînement : état inconnu, run considéré comme échoué.")
        result = json.loads(result_path.read_text(encoding="utf-8"))
        state = pc.classify_training(result)
        pc.log_event("training_classified", state=state, **{k: result.get(k) for k in ("global_step", "max_steps", "stopped_by_time_limit")})
        if state in (pc.STATE_FAILED, pc.STATE_INTERRUPTED):
            pc.write_status(OUTPUT_DIR, state, reason="entraînement non abouti", training=result, gpu=gpu)
            raise SystemExit(f"Entraînement {state} : pas de fusion, pas d'artefact final.")

        runpy.run_path(str(dataset_dir / "merge_adapter.py"), run_name="__main__")
        evaluation = {"status": "not_run"}
        try:
            runpy.run_path(str(dataset_dir / "evaluate_model.py"), run_name="__main__")
            evaluation = json.loads((OUTPUT_DIR / "evaluation_report.json").read_text(encoding="utf-8"))
            evaluation = {"status": "done", "eval_loss_delta": evaluation["eval_loss_delta"],
                          "regression_flags": evaluation["regression_flags"]}
        except Exception as eval_exc:  # noqa: BLE001 - le modèle est déjà sauvegardé et validé ci-dessous
            evaluation = {"status": "failed", "error": f"{type(eval_exc).__name__}: {eval_exc}"}
            pc.log_event("evaluation_failed", **evaluation)
        pc.write_status(OUTPUT_DIR, state, training=result, gpu=gpu, libraries=versions,
                        dataset=summary, evaluation=evaluation,
                        completed_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        check = pc.validate_artifacts(OUTPUT_DIR, allowed_states=(state,))
        (OUTPUT_DIR / "codemaster-training-manifest.json").write_text(json.dumps({
            "project": "CodeMaster AI", "state": check["state"], "dataset": summary, "gpu": gpu,
            "libraries": versions, "adapter_directory": str(ADAPTER_DIR), "merged_model_directory": str(MERGED_DIR),
            "note": "Pilot model; evaluate before local deployment.",
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        label = "terminés" if state == pc.STATE_COMPLETED else "terminés (PARTIEL : limite de temps atteinte)"
        print(f"Entraînement pilote et fusion {label}.")
    except KeyboardInterrupt as exc:
        _write_failure("interrupted", pc, f"Interruption : {exc}")
        raise
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        _write_failure("failed", pc, f"{type(exc).__name__}: {exc}", traceback.format_exc())
        raise


def _write_failure(state: str, pc, error: str, trace: str | None = None) -> None:
    try:
        if pc is not None:
            pc.write_status(OUTPUT_DIR, state, error=error, traceback=trace)
        else:
            _minimal_status(state, error=error, traceback=trace)
    except Exception as write_exc:  # noqa: BLE001
        print(f"Impossible d'écrire l'état du run : {write_exc}", flush=True)


if __name__ == "__main__":
    main()
