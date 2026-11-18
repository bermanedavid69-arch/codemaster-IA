from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

MIN_TOKEN_SET_SIZE_RATIO = 0.75

REQUIRED_METADATA = (
    "id", "domain", "difficulty", "task",
    "authorization_scope", "source_type", "split",
)
SECRET_PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "bearer_token": re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}", re.I),
    "github_token": re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key_header": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}


@dataclass(frozen=True)
class Record:
    path: str
    line: int
    prompt: str
    answer: str
    conversation: str


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    without_marks = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[^\W_]+", without_marks.casefold(), flags=re.UNICODE))


def token_set(text: str) -> set[str]:
    return {word for word in normalize(text).split() if len(word) > 2}


def jaccard(left: set[str], right: set[str]) -> float:
    if not left and not right:
        return 1.0
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def validate_messages(item: object) -> tuple[list[dict] | None, str | None]:
    if not isinstance(item, dict):
        return None, "record_not_object"
    messages = item.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return None, "messages_missing_or_short"
    previous = None
    for message in messages:
        if not isinstance(message, dict):
            return None, "message_not_object"
        role = message.get("role")
        content = message.get("content")
        if role not in {"user", "assistant"}:
            return None, "unsupported_role"
        if role == previous:
            return None, "roles_not_alternating"
        if not isinstance(content, str) or not content.strip():
            return None, "empty_content"
        previous = role
    if messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
        return None, "invalid_conversation_boundary"
    return messages, None


def near_pairs(texts: list[str], threshold: float, max_rows: int) -> dict:
    if len(texts) > max_rows:
        return {
            "complete": False,
            "rows": len(texts),
            "max_rows": max_rows,
            "pairs_compared": 0,
            "pairs_at_or_above_threshold": None,
            "sample_pairs": [],
            "reason": "per-file pairwise limit exceeded; no pass may be inferred",
        }

    sets = [token_set(text) for text in texts]
    compared = 0
    matches = []
    for left_index in range(len(sets)):
        left = sets[left_index]
        if not left:
            continue
        for right_index in range(left_index + 1, len(sets)):
            right = sets[right_index]
            if not right:
                continue
            if min(len(left), len(right)) / max(len(left), len(right)) < MIN_TOKEN_SET_SIZE_RATIO:
                continue
            compared += 1
            score = jaccard(left, right)
            if score >= threshold:
                matches.append({
                    "left_index": left_index,
                    "right_index": right_index,
                    "jaccard": round(score, 4),
                })
    matches.sort(key=lambda item: (-item["jaccard"], item["left_index"], item["right_index"]))
    return {
        "complete": True,
        "rows": len(texts),
        "max_rows": max_rows,
        "pairs_compared": compared,
        "pairs_at_or_above_threshold": len(matches),
        "sample_pairs": matches[:20],
        "reason": None,
    }


def analyze(paths: list[Path], threshold: float = 0.80, max_rows_per_file: int = 2500) -> dict:
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be in (0, 1]")
    records: list[Record] = []
    per_file = []
    invalid = []
    missing_metadata = Counter()
    secret_flag_records = 0

    for path in paths:
        file_records = []
        file_invalid = []
        with path.open("r", encoding="utf-8") as handle:
            for line_number, raw in enumerate(handle, 1):
                if not raw.strip():
                    continue
                try:
                    item = json.loads(raw)
                except json.JSONDecodeError as exc:
                    file_invalid.append({"line": line_number, "error": "invalid_json", "detail": str(exc)})
                    continue
                messages, error = validate_messages(item)
                if error:
                    file_invalid.append({"line": line_number, "error": error})
                    continue

                for field in REQUIRED_METADATA:
                    if item.get(field) in (None, ""):
                        missing_metadata[field] += 1

                prompt = "\n".join(m["content"] for m in messages if m["role"] == "user")
                answer = "\n".join(m["content"] for m in messages if m["role"] == "assistant")
                conversation = json.dumps(messages, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                if any(pattern.search(prompt + "\n" + answer) for pattern in SECRET_PATTERNS.values()):
                    secret_flag_records += 1
                record = Record(str(path), line_number, prompt, answer, conversation)
                records.append(record)
                file_records.append(record)

        invalid.extend({"path": str(path), **entry} for entry in file_invalid)
        prompts = [record.prompt for record in file_records]
        answers = [record.answer for record in file_records]
        per_file.append({
            "path": str(path),
            "nonblank_rows": len(file_records) + len(file_invalid),
            "valid_conversations": len(file_records),
            "invalid_rows": len(file_invalid),
            "unique_prompts_exact": len({normalize(value) for value in prompts}),
            "unique_answers_exact": len({normalize(value) for value in answers}),
            "near_prompt_pairs": near_pairs(prompts, threshold, max_rows_per_file),
            "near_answer_pairs": near_pairs(answers, threshold, max_rows_per_file),
        })

    prompt_counts = Counter(normalize(record.prompt) for record in records)
    answer_counts = Counter(normalize(record.answer) for record in records)
    conversation_counts = Counter(normalize(record.conversation) for record in records)
    duplicate_summary = {
        "prompt_groups": sum(count > 1 for count in prompt_counts.values()),
        "prompt_excess_occurrences": sum(count - 1 for count in prompt_counts.values() if count > 1),
        "answer_groups": sum(count > 1 for count in answer_counts.values()),
        "answer_excess_occurrences": sum(count - 1 for count in answer_counts.values() if count > 1),
        "conversation_groups": sum(count > 1 for count in conversation_counts.values()),
        "conversation_excess_occurrences": sum(count - 1 for count in conversation_counts.values() if count > 1),
    }
    return {
        "audit_version": 1,
        "threshold": threshold,
        "normalization": "Unicode NFKD, remove combining marks, casefold, alphanumeric word tokens; tokens shorter than 3 characters excluded for Jaccard",
        "files_requested": len(paths),
        "valid_conversations": len(records),
        "invalid_rows": len(invalid),
        "records_with_limited_secret_pattern_matches": secret_flag_records,
        "missing_metadata_fields": dict(missing_metadata),
        "normalized_duplicate_summary_across_all_input_files": duplicate_summary,
        "per_file": per_file,
        "scope_limitations": [
            "Near-duplicate comparisons are exhaustive only within each file and only when that file does not exceed max_rows_per_file; a 0.75 vocabulary-size ratio prefilter is applied.",
            "Cross-file exact duplicates are counted, but cross-file near-duplicate pairs are not compared by this utility.",
            "Jaccard is a lexical similarity heuristic, not semantic equivalence or expert review.",
            "Secret patterns are limited indicators and do not certify privacy or absence of credentials.",
            "The report does not establish factual accuracy, provenance rights, safety, or pedagogical quality.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit exact and lexical near-duplicates in CodeMaster JSONL files.")
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--threshold", type=float, default=0.80)
    parser.add_argument("--max-rows-per-file", type=int, default=2500)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = analyze(args.files, args.threshold, args.max_rows_per_file)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)
    if report["invalid_rows"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
