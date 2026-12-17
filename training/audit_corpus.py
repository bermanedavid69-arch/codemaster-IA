from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any


def normalize(value: str) -> str:
    value = value.casefold()
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_messages(item: Any) -> tuple[bool, str, str, str]:
    if not isinstance(item, dict):
        return False, "", "", "line is not a JSON object"
    messages = item.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return False, "", "", "messages must contain at least two entries"

    previous = None
    user_texts: list[str] = []
    assistant_texts: list[str] = []
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            return False, "", "", f"message {index} is not an object"
        role = message.get("role")
        content = message.get("content")
        if role not in {"user", "assistant"}:
            return False, "", "", f"message {index} has unsupported role"
        if role == previous:
            return False, "", "", f"message {index} breaks role alternation"
        if not isinstance(content, str) or not content.strip():
            return False, "", "", f"message {index} has empty/non-text content"
        (user_texts if role == "user" else assistant_texts).append(content)
        previous = role

    if messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
        return False, "", "", "conversation must start with user and end with assistant"
    return True, normalize("\n".join(user_texts)), normalize("\n".join(assistant_texts)), ""


def audit(data_dir: Path) -> dict[str, Any]:
    files = sorted(data_dir.glob("*.jsonl"))
    if not files:
        raise FileNotFoundError(f"No JSONL files found in {data_dir}")

    file_hashes: dict[str, list[str]] = defaultdict(list)
    records: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    per_file: dict[str, dict[str, int]] = {}
    exact_conversation_hashes: dict[str, list[str]] = defaultdict(list)
    prompt_locations: dict[str, list[str]] = defaultdict(list)
    answer_locations: dict[str, list[str]] = defaultdict(list)
    near_prompt_buckets: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for path in files:
        file_hashes[sha256_file(path)].append(path.name)
        counts = {"lines": 0, "valid": 0, "invalid": 0, "blank": 0}
        per_file[path.name] = counts
        with path.open("r", encoding="utf-8-sig") as handle:
            for line_number, raw in enumerate(handle, start=1):
                if not raw.strip():
                    counts["blank"] += 1
                    continue
                counts["lines"] += 1
                try:
                    item = json.loads(raw)
                    ok, prompt, answer, reason = validate_messages(item)
                    if not ok:
                        raise ValueError(reason)
                except (json.JSONDecodeError, ValueError) as exc:
                    counts["invalid"] += 1
                    invalid.append({"file": path.name, "line": line_number, "reason": str(exc)})
                    continue

                counts["valid"] += 1
                canonical = json.dumps(item, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                conversation_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
                location = f"{path.name}:{line_number}"
                exact_conversation_hashes[conversation_hash].append(location)
                prompt_locations[prompt].append(location)
                answer_locations[answer].append(location)
                first_tokens = " ".join(prompt.split()[:6])
                if first_tokens:
                    near_prompt_buckets[first_tokens].append((location, prompt))
                records.append({"file": path.name, "line": line_number})

    exact_file_duplicates = [
        {"sha256": digest, "files": names}
        for digest, names in file_hashes.items() if len(names) > 1
    ]
    duplicate_conversations = [
        {"sha256": digest, "locations": locations}
        for digest, locations in exact_conversation_hashes.items() if len(locations) > 1
    ]
    duplicate_prompts = [
        {"prompt": prompt[:240], "locations": locations}
        for prompt, locations in prompt_locations.items() if len(locations) > 1
    ]
    repeated_answers = [
        {"answer": answer[:240], "occurrences": len(locations), "locations": locations[:20]}
        for answer, locations in answer_locations.items() if len(locations) > 1
    ]

    near_candidates = []
    comparisons = 0
    for bucket in near_prompt_buckets.values():
        if len(bucket) < 2:
            continue
        # Bound work on template-heavy buckets; this is a candidate detector, not a proof.
        sample = bucket[:100]
        for i in range(len(sample)):
            for j in range(i + 1, len(sample)):
                comparisons += 1
                if comparisons > 50000:
                    break
                left_loc, left = sample[i]
                right_loc, right = sample[j]
                if left == right:
                    continue
                similarity = SequenceMatcher(None, left, right, autojunk=False).ratio()
                if similarity >= 0.88:
                    near_candidates.append({
                        "similarity": round(similarity, 4),
                        "left": left_loc,
                        "right": right_loc,
                        "left_prompt": left[:180],
                        "right_prompt": right[:180],
                    })
            if comparisons > 50000:
                break
        if comparisons > 50000:
            break

    total_valid = sum(item["valid"] for item in per_file.values())
    total_invalid = sum(item["invalid"] for item in per_file.values())
    result = {
        "audit_version": 1,
        "data_directory": str(data_dir),
        "files_scanned": len(files),
        "total_nonblank_lines": sum(item["lines"] for item in per_file.values()),
        "valid_examples": total_valid,
        "invalid_examples": total_invalid,
        "blank_lines": sum(item["blank"] for item in per_file.values()),
        "per_file": per_file,
        "exact_duplicate_files": exact_file_duplicates,
        "exact_duplicate_conversations": duplicate_conversations,
        "duplicate_prompts": duplicate_prompts,
        "repeated_answers": repeated_answers,
        "near_duplicate_prompt_candidates": near_candidates,
        "near_duplicate_comparisons": comparisons,
        "invalid_records": invalid,
        "training_eval_separation": {
            "eval_files": [p.name for p in files if "eval" in p.name.casefold() or "test" in p.name.casefold()],
            "note": "This audit reports filenames; confirm the actual split policy before training."
        },
        "mutated_source_files": False,
        "automatic_merging_performed": False
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only JSONL corpus audit for CodeMaster AI.")
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parent / "data")
    parser.add_argument("--output", type=Path, default=Path("corpus_audit_report.json"))
    args = parser.parse_args()

    report = audit(args.data_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "files_scanned": report["files_scanned"],
        "valid_examples": report["valid_examples"],
        "invalid_examples": report["invalid_examples"],
        "exact_duplicate_files": len(report["exact_duplicate_files"]),
        "duplicate_prompts": len(report["duplicate_prompts"]),
        "near_duplicate_prompt_candidates": len(report["near_duplicate_prompt_candidates"]),
        "report": str(args.output.resolve()),
        "read_only": True
    }, ensure_ascii=False, indent=2))
    return 1 if report["invalid_examples"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
