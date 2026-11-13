from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SOURCE_FILES = (
    "merged_training_01.jsonl",
    "merged_training_02.jsonl",
    "merged_training_03.jsonl",
    "merged_training_04.jsonl",
    "train.jsonl",
    "deep_dark_web_navigation_enriched_100.jsonl",
    "cybersecurity_hacking_series_01_1000_part1.jsonl",
    "cybersecurity_hacking_series_01_1000_part2.jsonl",
    "cybersecurity_hacking_series_02_1000_part1.jsonl",
    "cybersecurity_hacking_series_02_1000_part2.jsonl",
    "cybersecurity_hacking_series_03_1000_part1.jsonl",
    "cybersecurity_hacking_series_03_1000_part2.jsonl",
    "cybersecurity_hacking_series_04_1000_part1.jsonl",
    "cybersecurity_hacking_series_04_1000_part2.jsonl",
    "cybersecurity_hacking_series_05_1000_part1.jsonl",
    "cybersecurity_hacking_series_05_1000_part2.jsonl",
    "cybersecurity_hacking_series_06_1000_part1.jsonl",
    "cybersecurity_hacking_series_06_1000_part2.jsonl",
    "cybersecurity_hacking_series_07_1000_part1.jsonl",
    "cybersecurity_hacking_series_07_1000_part2.jsonl",
    "cybersecurity_hacking_series_08_1000_part1.jsonl",
    "cybersecurity_hacking_series_08_1000_part2.jsonl",
    "cybersecurity_hacking_series_09_1000_part1.jsonl",
    "cybersecurity_hacking_series_09_1000_part2.jsonl",
    "cybersecurity_hacking_series_10_1000_part1.jsonl",
    "cybersecurity_hacking_series_10_1000_part2.jsonl",
)
SHARD_SIZE = 500
OUTPUT_PREFIX = "merged_training"


def normalize_prompt(value: str) -> str:
    return re.sub(r"\\s+", " ", value).strip().casefold()


def validate_messages(messages: object) -> list[dict]:
    if not isinstance(messages, list) or len(messages) < 2:
        raise ValueError("messages doit contenir au moins deux éléments")
    previous = None
    for message in messages:
        if not isinstance(message, dict):
            raise ValueError("chaque message doit être un objet")
        role, content = message.get("role"), message.get("content")
        if role not in {"user", "assistant"}:
            raise ValueError(f"rôle non autorisé : {role}")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("content doit être un texte non vide")
        if role == previous:
            raise ValueError("les rôles doivent alterner")
        previous = role
    if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
        raise ValueError("la conversation doit commencer par user et finir par assistant")
    return messages


def merge() -> dict:
    seen: set[str] = set()
    merged: list[dict] = []
    duplicates = 0
    for filename in SOURCE_FILES:
        path = DATA_DIR / filename
        if not path.is_file():
            raise FileNotFoundError(f"Source d'entraînement absente : {path}")
        with path.open("r", encoding="utf-8") as handle:
            for line_number, raw in enumerate(handle, start=1):
                if not raw.strip():
                    continue
                try:
                    item = json.loads(raw)
                    messages = validate_messages(item.get("messages"))
                    key = normalize_prompt(messages[0]["content"])
                    if not key:
                        raise ValueError("prompt utilisateur vide")
                    if key in seen:
                        duplicates += 1
                        continue
                    seen.add(key)
                    merged.append({"messages": messages})
                except (json.JSONDecodeError, AttributeError, KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"{filename}:{line_number}: {exc}") from exc

    outputs = set()
    shard_paths = []
    for index in range(0, len(merged), SHARD_SIZE):
        shard_number = index // SHARD_SIZE + 1
        output = DATA_DIR / f"{OUTPUT_PREFIX}_{shard_number:02d}.jsonl"
        outputs.add(output.name)
        chunk = merged[index:index + SHARD_SIZE]
        with output.open("w", encoding="utf-8", newline="\\n") as handle:
            for item in chunk:
                handle.write(json.dumps(item, ensure_ascii=False) + "\\n")
        shard_paths.append({"file": output.name, "examples": len(chunk)})

    for stale in DATA_DIR.glob(f"{OUTPUT_PREFIX}_*.jsonl"):
        if stale.name not in outputs:
            stale.unlink()

    result = {"sources": list(SOURCE_FILES), "examples": len(merged),
              "duplicate_prompts_removed": duplicates, "shards": shard_paths}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    merge()
