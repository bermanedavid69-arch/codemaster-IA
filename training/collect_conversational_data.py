from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

DATASET_ID = "angeluriot/french_instruct"
DATASET_REVISION = "main"
OUTPUT_NAME = "conversations_fr_external.jsonl"


def clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\\s+", " ", value).strip()


def convert_record(row: dict) -> list[dict] | None:
    conversation = row.get("conversation")
    if not isinstance(conversation, list):
        conversation = row.get("messages")
    if not isinstance(conversation, list):
        return None

    messages = []
    for turn in conversation:
        if not isinstance(turn, dict):
            continue
        role = str(turn.get("role", "")).strip().casefold()
        content = clean_text(turn.get("text", turn.get("content", "")))
        if role not in {"user", "assistant"} or not content:
            continue
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] += "\\n" + content
        else:
            messages.append({"role": role, "content": content})

    if not messages or messages[0]["role"] != "user":
        return None
    if messages[-1]["role"] != "assistant":
        return None
    if len(messages) < 2:
        return None

    context = clean_text(row.get("context", ""))
    if context:
        messages[0]["content"] = "Contexte : " + context + "\\n\\n" + messages[0]["content"]

    for index, message in enumerate(messages):
        if message["role"] != ("user" if index % 2 == 0 else "assistant"):
            return None
        if len(message["content"]) < 2:
            return None
    return messages


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("training/data/collected_external"))
    parser.add_argument("--max-records", type=int, default=0, help="0 = toutes les conversations admissibles")
    args = parser.parse_args()

    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit("Dépendance manquante : installe datasets==3.6.0") from exc

    print(f"Téléchargement de {DATASET_ID} depuis Hugging Face (révision {DATASET_REVISION})")
    dataset = load_dataset(DATASET_ID, revision=DATASET_REVISION, split="train")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / OUTPUT_NAME

    seen = set()
    counts = Counter()
    kept = 0
    with output.open("w", encoding="utf-8", newline="\\n") as handle:
        for row in dataset:
            counts["downloaded"] += 1
            author = str(row.get("author", "")).casefold()
            style = str(row.get("style", "")).casefold()
            # Favor human-authored or explicitly human-style responses.
            if author not in {"human"} and style not in {"human", "human-style"}:
                counts["filtered_nonhuman_style"] += 1
                continue
            messages = convert_record(row)
            if messages is None:
                counts["invalid_conversation"] += 1
                continue
            key_payload = json.dumps(messages, ensure_ascii=False, sort_keys=True)
            digest = hashlib.sha256(key_payload.encode("utf-8")).hexdigest()
            if digest in seen:
                counts["duplicate_conversation"] += 1
                continue
            seen.add(digest)
            record = {
                "messages": messages,
                "metadata": {
                    "source": DATASET_ID,
                    "source_revision": DATASET_REVISION,
                    "license": "MIT",
                    "author": author or None,
                    "style": style or None,
                    "conversation_turns": len(messages) // 2,
                },
            }
            handle.write(json.dumps(record, ensure_ascii=False) + "\\n")
            kept += 1
            if args.max_records and kept >= args.max_records:
                break

    manifest = {
        "dataset": DATASET_ID,
        "revision": DATASET_REVISION,
        "license": "MIT",
        "output": str(output),
        "examples": kept,
        "counts": dict(counts),
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "selection": "author=human OR style=human/human-style; valid alternating user/assistant turns; exact conversation deduplication",
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    if kept < 1000:
        raise RuntimeError(f"Collecte insuffisante : seulement {kept} conversations valides.")


if __name__ == "__main__":
    main()
