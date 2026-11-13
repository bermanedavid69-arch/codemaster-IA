from __future__ import annotations

import json
from pathlib import Path

from merge_training_data import merge

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
ALLOWED_ROLES = {"user", "assistant"}


def validate_file(path: Path) -> int:
    if not path.is_file():
        raise FileNotFoundError(f"Fichier introuvable : {path}")
    valid = 0
    with path.open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
                messages = item.get("messages")
                if not isinstance(messages, list) or len(messages) < 2:
                    raise ValueError("messages doit contenir au moins deux messages")
                previous = None
                for message in messages:
                    if not isinstance(message, dict):
                        raise ValueError("message non objet")
                    role, content = message.get("role"), message.get("content")
                    if role not in ALLOWED_ROLES or role == previous:
                        raise ValueError("rôle invalide ou alternance incorrecte")
                    if not isinstance(content, str) or not content.strip():
                        raise ValueError("content vide ou non textuel")
                    previous = role
                if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                    raise ValueError("début/fin de conversation invalide")
                valid += 1
            except (json.JSONDecodeError, AttributeError, ValueError) as exc:
                raise ValueError(f"{path.name}:{line_number}: {exc}") from exc
    return valid


def main() -> None:
    merge()
    shard_paths = sorted(DATA_DIR.glob("merged_training_*.jsonl"))
    training_count = sum(validate_file(path) for path in shard_paths)
    eval_count = validate_file(DATA_DIR / "eval.jsonl")
    manifest = json.loads((DATA_DIR / "corpus_manifest.json").read_text(encoding="utf-8"))
    expected = manifest["merged_training"]["examples"]
    if training_count != expected:
        raise ValueError(f"Manifeste incohérent : {expected} annoncés, {training_count} validés")
    print(f"Fragments fusionnés : {len(shard_paths)}")
    print(f"Corpus fusionné : {training_count} conversations valides")
    print(f"OK — eval.jsonl : {eval_count} conversations séparées")
    if training_count < 200:
        raise ValueError(f"Corpus insuffisant : {training_count}/200")
    print("Préparation terminée; aucun poids de modèle n'a été modifié.")


if __name__ == "__main__":
    main()
