from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
SOURCE_FILES = (
    "train_1000.jsonl",
    "cybersecurity.jsonl",
    "cybersecurity_cases.jsonl",
    "cybersecurity_osint_01.jsonl",
    "cybersecurity_osint_02.jsonl",
    "cybersecurity_osint_03.jsonl",
    "cybersecurity_osint_04.jsonl",
    "cybersecurity_osint_05.jsonl",
    "cybersecurity_osint_06.jsonl",
    "cybersecurity_osint_07.jsonl",
    "cybersecurity_osint_08.jsonl",
    "cybersecurity_osint_09.jsonl",
    "cybersecurity_osint_10.jsonl",
)
SHARD_SIZE = 450
OUTPUT_PREFIX = "merged_training"


def normalize_prompt(value: str) -> str:
    return re.sub(r"\\s+", " ", value).strip().casefold()


def merge() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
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
                    messages = item["messages"]
                    if not isinstance(messages, list) or len(messages) < 2:
                        raise ValueError("messages doit contenir au moins deux éléments")
                    if messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
                        raise ValueError("la conversation doit commencer par user et finir par assistant")
                    key = normalize_prompt(messages[0].get("content", ""))
                    if not key:
                        raise ValueError("prompt utilisateur vide")
                    if key in seen:
                        duplicates += 1
                        continue
                    seen.add(key)
                    merged.append({"messages": messages})
                except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"{filename}:{line_number}: {exc}") from exc

    shard_paths = []
    for index in range(0, len(merged), SHARD_SIZE):
        shard_number = index // SHARD_SIZE + 1
        output = DATA_DIR / f"{OUTPUT_PREFIX}_{shard_number:02d}.jsonl"
        with output.open("w", encoding="utf-8", newline="\\n") as handle:
            for item in merged[index:index + SHARD_SIZE]:
                handle.write(json.dumps(item, ensure_ascii=False) + "\\n")
        shard_paths.append({"file": output.name, "examples": len(merged[index:index + SHARD_SIZE])})

    result = {
        "sources": list(SOURCE_FILES),
        "examples": len(merged),
        "duplicate_prompts_removed": duplicates,
        "shards": shard_paths,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


if __name__ == "__main__":
    merge()
