import argparse
import json
import re
import sys
from pathlib import Path


SENSITIVE_MARKERS = (
    "password", "mot de passe", "pin:", "otp:", "access_token",
    "refresh_token", "api_key", "secret=", "bearer ",
    "client_secret", "private_key"
)


def inspect_file(path):
    accepted = []
    errors = []
    seen_ids = set()
    seen_prompts = set()

    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"Ligne {line_number}: JSON invalide ({exc.msg})")
            continue

        item_id = item.get("id")
        messages = item.get("messages")
        metadata = item.get("metadata", {})
        if not isinstance(item_id, str) or not item_id:
            errors.append(f"Ligne {line_number}: identifiant absent")
            continue
        if item_id in seen_ids:
            errors.append(f"Ligne {line_number}: identifiant dupliqué {item_id}")
            continue
        seen_ids.add(item_id)

        if not isinstance(messages, list) or len(messages) != 2:
            errors.append(f"Ligne {line_number}: deux messages user/assistant requis")
            continue
        if messages[0].get("role") != "user" or messages[1].get("role") != "assistant":
            errors.append(f"Ligne {line_number}: ordre user puis assistant requis")
            continue

        prompt = str(messages[0].get("content", "")).strip()
        answer = str(messages[1].get("content", "")).strip()
        if not prompt or not answer:
            errors.append(f"Ligne {line_number}: prompt ou réponse vide")
            continue
        normalized_prompt = re.sub(r"\s+", " ", prompt).casefold()
        if normalized_prompt in seen_prompts:
            errors.append(f"Ligne {line_number}: prompt dupliqué")
            continue
        seen_prompts.add(normalized_prompt)

        combined = (prompt + "\n" + answer).casefold()
        if any(marker in combined for marker in SENSITIVE_MARKERS):
            errors.append(f"Ligne {line_number}: marqueur de secret détecté")
            continue
        if metadata.get("source") != "android_user_review":
            errors.append(f"Ligne {line_number}: source non reconnue")
            continue
        if metadata.get("status") != "candidate":
            errors.append(f"Ligne {line_number}: statut inattendu")
            continue
        if metadata.get("human_confirmed") is not True:
            errors.append(f"Ligne {line_number}: réponse non confirmée par l'utilisateur")
            continue
        if metadata.get("sensitive_data_reviewed") is not True:
            errors.append(f"Ligne {line_number}: contrôle de confidentialité manquant")
            continue

        accepted.append(item)

    return accepted, errors


def main():
    parser = argparse.ArgumentParser(
        description="Vérifie les exemples de conversation CodeMaster sans les fusionner automatiquement au corpus."
    )
    parser.add_argument("--input", required=True, help="Fichier JSONL exporté depuis l'application")
    parser.add_argument("--output", default="training/data/reviewed_conversations.jsonl")
    parser.add_argument("--approve", action="store_true", help="Confirme l'approbation manuelle et écrit un nouveau fichier")
    args = parser.parse_args()

    source = Path(args.input)
    if not source.is_file():
        print(f"Fichier introuvable : {source}", file=sys.stderr)
        return 2

    accepted, errors = inspect_file(source)
    print(f"Exemples validés : {len(accepted)}")
    print(f"Problèmes détectés : {len(errors)}")
    for error in errors:
        print("- " + error)

    if not args.approve:
        print("Mode vérification uniquement : aucun fichier de sortie écrit.")
        print("Après revue humaine, relance avec --approve pour créer un fichier séparé.")
        return 1 if errors else 0

    if errors:
        print("Approbation refusée : corrige les problèmes avant l'export.", file=sys.stderr)
        return 2
    if not accepted:
        print("Aucun exemple valide à exporter.", file=sys.stderr)
        return 2

    destination = Path(args.output)
    if destination.exists():
        print(f"Le fichier existe déjà, aucun écrasement : {destination}", file=sys.stderr)
        return 2
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", encoding="utf-8", newline="\n") as output:
        for item in accepted:
            output.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"Export approuvé séparément : {destination}")
    print("Ce fichier n'est pas encore ajouté au pipeline d'entraînement.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
