from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

SOURCE_BRANCHES = [
    "main",
    "data/android-windows-remote-admin-practical-1000",
    "data/attacker-tools-programs-defense-500",
    "data/authorized-remote-control-500",
    "data/cybersecurity-10x1000-advanced-series",
    "data/cybersecurity-batch-002-mobile-money",
    "data/cybersecurity-corpus-batch-001",
    "data/cybersecurity-corpus-deduplicated-13954",
    "data/cybersecurity-new-domains-100k-series-001",
    "data/deep-dark-web-navigation-series-011-020",
    "data/hacking-all-domains-10x1000",
    "data/internet-navigation-self-learning-500",
    "data/mobile-money-cybersecurity-pilot",
    "data/mobile-money-security-series-001-010",
    "data/wifi-security-hacking-protection-200",
    "merge/verified-cybersecurity-clean",
]
SUSPICIOUS_TERMS = re.compile(
    r"\b(credential dump|stealer|keylogger|ransomware|reverse shell|"
    r"exfiltrat\w*|persistence|bypass|brute.?force|phishing|"
    r"payload|botnet|command.and.control|token theft|exploit chain|"
    r"crack(?:ing)?|malware|privilege escalation)\b",
    re.IGNORECASE,
)


def git(*args: str, text_mode: bool = True) -> str | bytes:
    result = subprocess.run(
        ["git", *args], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    return result.stdout.decode("utf-8") if text_mode else result.stdout


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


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
        role, content = message.get("role"), message.get("content")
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


def scan() -> dict:
    seen_commits: set[str] = set()
    blob_occurrences: dict[str, list[str]] = defaultdict(list)
    conversation_occurrences: dict[str, list[str]] = defaultdict(list)
    prompt_occurrences: dict[str, list[str]] = defaultdict(list)
    answer_occurrences: dict[str, list[str]] = defaultdict(list)
    per_file = []
    per_branch = []
    invalid_examples = 0
    total_examples = 0
    eval_examples = 0
    security_review_examples = 0
    candidate_examples = 0
    train_conversation_hashes: set[str] = set()
    eval_conversation_hashes: set[str] = set()
    security_flagged_hashes: set[str] = set()

    for branch in SOURCE_BRANCHES:
        ref = f"refs/remotes/origin/{branch}"
        try:
            commit = git("rev-parse", ref).strip()
            if commit in seen_commits:
                per_branch.append({"branch": branch, "commit": commit, "skipped": "same_commit_as_another_ref"})
                continue
            seen_commits.add(commit)
            paths = git("ls-tree", "-r", "--name-only", ref, "--", "training/data").splitlines()
        except subprocess.CalledProcessError:
            per_branch.append({"branch": branch, "error": "branch_not_fetched_or_missing"})
            continue

        branch_files = 0
        branch_examples = 0
        for path in paths:
            if not path.lower().endswith(".jsonl"):
                continue
            try:
                blob_sha = git("rev-parse", f"{ref}:{path}").strip()
                raw = git("show", f"{ref}:{path}", text_mode=False)
            except subprocess.CalledProcessError:
                continue
            location = f"{branch}:{path}"
            blob_occurrences[blob_sha].append(location)
            branch_files += 1
            file_valid = 0
            file_invalid = 0
            file_eval = 0
            file_candidate = 0
            file_security_review = 0
            file_prompt_hashes: set[str] = set()
            file_answer_hashes: set[str] = set()
            file_conversation_hashes: set[str] = set()
            for line_number, raw_line in enumerate(raw.splitlines(), start=1):
                if not raw_line.strip():
                    continue
                total_examples += 1
                branch_examples += 1
                try:
                    item = json.loads(raw_line)
                    messages, error = validate_messages(item)
                    if error:
                        raise ValueError(error)
                except (json.JSONDecodeError, ValueError):
                    invalid_examples += 1
                    file_invalid += 1
                    continue

                file_valid += 1
                loc = f"{location}:{line_number}"
                record_hash = sha256(canonical(messages))
                prompt = "\n".join(m["content"] for m in messages if m["role"] == "user")
                answer = "\n".join(m["content"] for m in messages if m["role"] == "assistant")
                prompt_hash, answer_hash = sha256(prompt.casefold()), sha256(answer.casefold())
                conversation_occurrences[record_hash].append(loc)
                prompt_occurrences[prompt_hash].append(loc)
                answer_occurrences[answer_hash].append(loc)
                file_conversation_hashes.add(record_hash)
                file_prompt_hashes.add(prompt_hash)
                file_answer_hashes.add(answer_hash)

                is_eval = Path(path).name == "eval.jsonl" or str(item.get("split", "")).casefold() in {"eval", "validation", "test"}
                if is_eval:
                    eval_examples += 1
                    file_eval += 1
                    eval_conversation_hashes.add(record_hash)
                else:
                    candidate_examples += 1
                    file_candidate += 1
                    train_conversation_hashes.add(record_hash)
                    if SUSPICIOUS_TERMS.search(prompt + "\n" + answer):
                        security_review_examples += 1
                        file_security_review += 1
                        security_flagged_hashes.add(record_hash)

            per_file.append({
                "branch": branch,
                "path": path,
                "blob_sha": blob_sha,
                "bytes": len(raw),
                "examples": file_valid + file_invalid,
                "valid": file_valid,
                "invalid": file_invalid,
                "eval": file_eval,
                "train_candidates": file_candidate,
                "security_manual_review_flags": file_security_review,
                "unique_conversations": len(file_conversation_hashes),
                "unique_prompts": len(file_prompt_hashes),
                "unique_answers": len(file_answer_hashes),
                "unique_answer_ratio": round(len(file_answer_hashes) / file_valid, 4) if file_valid else 0.0,
                "repeated_answer_excess": file_valid - len(file_answer_hashes),
            })

        per_branch.append({
            "branch": branch,
            "commit": commit,
            "jsonl_files": branch_files,
            "examples": branch_examples,
        })

    duplicate_blob_groups = [v for v in blob_occurrences.values() if len(v) > 1]
    duplicate_conversation_groups = [v for v in conversation_occurrences.values() if len(v) > 1]
    duplicate_prompt_groups = [v for v in prompt_occurrences.values() if len(v) > 1]
    duplicate_answer_groups = [v for v in answer_occurrences.values() if len(v) > 1]

    return {
        "audit_version": 1,
        "scope": "JSONL files under training/data across listed unique branch commits",
        "branches_requested": SOURCE_BRANCHES,
        "branches_scanned": len(seen_commits),
        "branch_results": per_branch,
        "files_scanned": len(per_file),
        "total_nonblank_examples": total_examples,
        "valid_examples": total_examples - invalid_examples,
        "invalid_examples": invalid_examples,
        "evaluation_examples_occurrences": eval_examples,
        "train_candidate_occurrences": candidate_examples,
        "security_manual_review_flag_occurrences": security_review_examples,
        "unique_file_blobs": len(blob_occurrences),
        "duplicate_file_blob_groups": len(duplicate_blob_groups),
        "duplicate_file_blob_excess_occurrences": sum(len(v) - 1 for v in duplicate_blob_groups),
        "duplicate_file_blob_locations": duplicate_blob_groups,
        "unique_conversations": len(conversation_occurrences),
        "unique_train_conversations": len(train_conversation_hashes),
        "unique_eval_conversations": len(eval_conversation_hashes),
        "train_eval_exact_conversation_leakage": len(train_conversation_hashes & eval_conversation_hashes),
        "unique_prompts": len(prompt_occurrences),
        "unique_answers": len(answer_occurrences),
        "unique_security_flagged_conversations": len(security_flagged_hashes),
        "exact_duplicate_conversation_groups": len(duplicate_conversation_groups),
        "exact_duplicate_conversation_excess_occurrences": sum(len(v) - 1 for v in duplicate_conversation_groups),
        "exact_duplicate_prompt_groups": len(duplicate_prompt_groups),
        "exact_duplicate_prompt_excess_occurrences": sum(len(v) - 1 for v in duplicate_prompt_groups),
        "exact_duplicate_answer_groups": len(duplicate_answer_groups),
        "exact_duplicate_answer_excess_occurrences": sum(len(v) - 1 for v in duplicate_answer_groups),
        "per_file": per_file,
        "limitations": [
            "Structural and exact-duplicate analysis only; no factual or expert review.",
            "Security keyword flags are conservative review hints, not proof of unsafe content.",
            "No approximate semantic duplicate search is performed.",
            "No source files are modified or deleted.",
            "Evaluation files are counted but must never enter training.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("training/all_branches_corpus_audit.json"))
    args = parser.parse_args()
    report = scan()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    keys = (
        "branches_scanned", "files_scanned", "total_nonblank_examples", "valid_examples",
        "invalid_examples", "evaluation_examples_occurrences", "train_candidate_occurrences",
        "security_manual_review_flag_occurrences", "unique_conversations", "unique_train_conversations",
        "unique_eval_conversations", "train_eval_exact_conversation_leakage", "unique_prompts", "unique_answers",
        "unique_security_flagged_conversations", "unique_file_blobs",
        "duplicate_file_blob_groups", "duplicate_file_blob_excess_occurrences",
        "unique_conversations", "exact_duplicate_conversation_groups",
        "exact_duplicate_conversation_excess_occurrences", "exact_duplicate_prompt_groups",
        "exact_duplicate_prompt_excess_occurrences", "exact_duplicate_answer_groups",
        "exact_duplicate_answer_excess_occurrences",
    )
    print(json.dumps({k: report[k] for k in keys}, ensure_ascii=False, indent=2))
    if report["invalid_examples"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
