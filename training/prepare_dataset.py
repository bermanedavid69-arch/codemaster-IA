from __future__ import annotations

import json
from pathlib import Path

from merge_training_data import merge

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ALLOWED_ROLES = {"user", "assistant"}


def validate_file(path: Path) -> int:
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path}")
    valid = 0
    errors: list[str] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
                messages = item.get("messages")
                if not isinstance(messages, list) or len(messages) < 2:
                    raise ValueError("messages doit contenir au moins deux messages")
                previous_role = None
                for message in messages:
                    if not isinstance(message, dict):
                        raise ValueError("chaque message doit être un objet")
                    role = message.get("role")
                    content = message.get("content")
                    if role not in ALLOWED_ROLES:
                        raise ValueError(f"rôle non autorisé : {role}")
                    if not isinstance(content, str) or not content.strip():
                        raise ValueError("content doit être un texte non vide")
                    if role == previous_role:
                        raise ValueError("les rôles doivent alterner")
                    previous_role = role
                if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                    raise ValueError("la conversation doit commencer par user et finir par assistant")
                valid += 1
            except (json.JSONDecodeError, AttributeError, ValueError) as exc:
                errors.append(f"{path.name}:{line_number}: {exc}")
    if errors:
        raise ValueError("\\n".join(errors))
    return valid


def main() -> None:
    source_paths = [DATA_DIR / name for name in ["train_1000.jsonl","cybersecurity.jsonl","cybersecurity_cases.jsonl","cybersecurity_osint_01.jsonl","cybersecurity_osint_02.jsonl","cybersecurity_osint_03.jsonl","cybersecurity_osint_04.jsonl","cybersecurity_osint_05.jsonl","cybersecurity_osint_06.jsonl","cybersecurity_osint_07.jsonl","cybersecurity_osint_08.jsonl","cybersecurity_osint_09.jsonl","cybersecurity_osint_10.jsonl"]]
    shard_paths = sorted(DATA_DIR.glob("merged_training_*.jsonl"))
    if all(path.is_file() for path in source_paths):
        merge()
        shard_paths = sorted(DATA_DIR.glob("merged_training_*.jsonl"))
    elif not shard_paths:
        raise FileNotFoundError("Sources et fragments fusionnés absents : impossible de préparer l'entraînement.")
    training_count = sum(validate_file(path) for path in shard_paths)
    eval_count = validate_file(DATA_DIR / "eval.jsonl")
    print(f"Fragments fusionnés : {len(shard_paths)}")
    print(f"Corpus fusionné : {training_count} conversations valides")
    print(f"OK — eval.jsonl: {eval_count} conversations valides (hors entraînement)")
    if training_count < 200:
        raise ValueError(f"Corpus d'entraînement insuffisant : {training_count}/200")
    print(f"Aucun poids de modèle n'a été modifié.")


if __name__ == "__main__":
    main()
