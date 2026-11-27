from __future__ import annotations
import argparse, hashlib, json, re, subprocess
from collections import Counter, defaultdict
from pathlib import Path

MAIN_REF = "refs/remotes/origin/main"
VERIFIED_REF = "refs/remotes/origin/merge/verified-cybersecurity-clean"
MERGED_CORPUS_FILES = [
    f"training/data/merged_training_{number:02d}.jsonl"
    for number in range(1, 5)
]
REPETITIVE_EXCLUDED_FILES = [
    f"training/data/merged_training_{number:02d}.jsonl"
    for number in range(5, 25)
]
BASE_FILES = MERGED_CORPUS_FILES + [
    "training/data/conversations_courantes_fr_2000.jsonl",
    "training/data/train.jsonl", "training/data/train_1000.jsonl",
    "training/data/cybersecurity.jsonl", "training/data/cybersecurity_cases.jsonl",
    "training/data/tooling/tooling_foundations_fr.jsonl",
    "training/data/tooling/tooling_practical_exercises_100_fr.jsonl",
]
VERIFIED_CORE = "training/data/cybersecurity_verified_001_core.jsonl"
DARKWEB_EXCLUDED = "training/data/deep_dark_web_navigation_enriched_100.jsonl"
EVAL_FILE = "training/data/eval.jsonl"
MANUAL_REVIEW = re.compile(
    r"\b(steal(?:ing)? credentials|credential theft|keylogger|ransomware deployment|"
    r"deploy ransomware|create malware|malware payload|reverse shell|"
    r"exfiltrat(?:e|ion) (?:the )?(?:data|credentials)|hide (?:a )?persistence|"
    r"bypass (?:authentication|login|security)|phishing kit|brute.?force attack|"
    r"unauthorized access)\b", re.IGNORECASE
)

def git_show(ref: str, path: str) -> str:
    result = subprocess.run(["git", "show", f"{ref}:{path}"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout.decode("utf-8")

def load_jsonl_text(content: str, source: str) -> list[dict]:
    rows = []
    for number, raw in enumerate(content.splitlines(), 1):
        if raw.strip():
            try: rows.append(json.loads(raw))
            except json.JSONDecodeError as exc: raise ValueError(f"{source}:{number}: JSON invalide: {exc}") from exc
    return rows

def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()

def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def messages_of(item: object) -> list[dict] | None:
    if not isinstance(item, dict): return None
    messages = item.get("messages")
    if not isinstance(messages, list) or len(messages) < 2: return None
    previous = None
    for msg in messages:
        if not isinstance(msg, dict): return None
        role, content = msg.get("role"), msg.get("content")
        if role not in {"user", "assistant"} or role == previous: return None
        if not isinstance(content, str) or not content.strip(): return None
        previous = role
    if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant": return None
    return messages

def text_ngrams(value: str, size: int = 5) -> set[str]:
    value = normalize(value)
    compact = re.sub(r"\\s+", " ", value)
    if len(compact) <= size:
        return {compact} if compact else set()
    return {compact[index:index + size] for index in range(len(compact) - size + 1)}

def jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)

def prompt_and_answer(messages: list[dict]) -> tuple[str, str]:
    return (
        "\n".join(m["content"] for m in messages if m["role"] == "user"),
        "\n".join(m["content"] for m in messages if m["role"] == "assistant"),
    )

def select_and_split(candidates, eval_items, excluded_hashes=None, eval_percent=15, repetitive_hashes=None):
    excluded_hashes = excluded_hashes or set()
    repetitive_hashes = repetitive_hashes or set()
    seen_prompts, seen_answers = {}, set()
    accepted, counts = [], Counter()
    accepted_signatures = []
    prompt_gram_index = defaultdict(set)
    for item, source in candidates:
        messages = messages_of(item)
        if messages is None:
            counts["invalid"] += 1; continue
        conv_key = digest(json.dumps(messages, ensure_ascii=False, sort_keys=True))
        if conv_key in repetitive_hashes:
            counts["excluded_repetitive_archive"] += 1; continue
        if conv_key in excluded_hashes:
            counts["excluded_darkweb_archive"] += 1; continue
        if str(item.get("split", "")).casefold() in {"eval", "validation", "test"}:
            counts["excluded_eval_marker"] += 1; continue
        prompt, answer = prompt_and_answer(messages)
        if MANUAL_REVIEW.search(prompt + "\n" + answer):
            counts["quarantined_manual_security_review"] += 1; continue
        normalized_prompt, normalized_answer = normalize(prompt), normalize(answer)
        prompt_key, answer_key = digest(normalized_prompt), digest(normalized_answer)
        if prompt_key in seen_prompts:
            counts["duplicate_prompt"] += 1
            if seen_prompts[prompt_key] != answer_key: counts["conflicting_prompt_answers"] += 1
            continue
        if answer_key in seen_answers:
            counts["repeated_exact_answer"] += 1; continue

        prompt_grams = text_ngrams(normalized_prompt)
        answer_grams = text_ngrams(normalized_answer)
        near_duplicate = False
        candidate_indices = set()
        rarest_existing = None
        for gram in prompt_grams:
            matches = prompt_gram_index.get(gram)
            if matches and (rarest_existing is None or len(matches) < len(rarest_existing)):
                rarest_existing = matches
        if rarest_existing:
            candidate_indices = rarest_existing
        for index in candidate_indices:
            prior_prompt_grams, prior_answer_grams = accepted_signatures[index]
            if jaccard(prompt_grams, prior_prompt_grams) >= 0.92 and jaccard(answer_grams, prior_answer_grams) >= 0.92:
                near_duplicate = True
                break
        if near_duplicate:
            counts["near_duplicate_prompt_and_answer"] += 1
            continue

        seen_prompts[prompt_key] = answer_key
        seen_answers.add(answer_key)
        accepted_signatures.append((prompt_grams, answer_grams))
        accepted_index = len(accepted_signatures) - 1
        for gram in prompt_grams:
            prompt_gram_index[gram].add(accepted_index)
        accepted.append(({"messages": messages, "metadata": {"source": source}}, source, prompt_key))

    eval_rows, eval_prompts = [], set()
    for item, source in eval_items:
        messages = messages_of(item)
        if messages is None:
            counts["invalid_eval"] += 1; continue
        prompt, _ = prompt_and_answer(messages)
        key = digest(normalize(prompt))
        if key in eval_prompts:
            counts["duplicate_eval_prompt"] += 1; continue
        eval_prompts.add(key)
        eval_rows.append({"messages": messages, "metadata": {"source": source, "split": "eval"}})

    before = len(accepted)
    accepted = [row for row in accepted if row[2] not in eval_prompts]
    counts["train_eval_prompt_conflicts_removed"] = before - len(accepted)

    train_rows, heldout_rows = [], []
    for row, source, prompt_key in accepted:
        if int(prompt_key[:8], 16) % 100 < eval_percent:
            heldout_rows.append({"messages": row["messages"], "metadata": {"source": source, "split": "eval_holdout"}})
        else:
            train_rows.append(row)
    for row in heldout_rows:
        key = digest(normalize(prompt_and_answer(row["messages"])[0]))
        if key not in eval_prompts:
            eval_rows.append(row); eval_prompts.add(key)

    train_prompts = {digest(normalize(prompt_and_answer(r["messages"])[0])) for r in train_rows}
    stats = {
        "candidate_records_seen": len(candidates), "accepted_before_split": len(accepted),
        "train_examples": len(train_rows), "eval_examples": len(eval_rows),
        "unique_train_prompts": len(train_prompts), "unique_eval_prompts": len(eval_prompts),
        "train_eval_prompt_overlap": len(train_prompts & eval_prompts), **dict(counts),
    }
    return train_rows, eval_rows, stats

def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows: handle.write(json.dumps(row, ensure_ascii=False) + "\n")

def build(output_dir: Path) -> dict:
    candidates = []
    for path in BASE_FILES:
        candidates.extend((row, f"main:{path}") for row in load_jsonl_text(git_show(MAIN_REF, path), path))
    core = load_jsonl_text(git_show(VERIFIED_REF, VERIFIED_CORE), VERIFIED_CORE)
    core = [row for row in core if row.get("domain") != "wifi_security"]
    candidates.extend((row, f"merge/verified-cybersecurity-clean:{VERIFIED_CORE}") for row in core)

    repetitive_hashes = set()
    for path in REPETITIVE_EXCLUDED_FILES:
        rows = load_jsonl_text(git_show(MAIN_REF, path), path)
        repetitive_hashes.update(
            digest(json.dumps(messages, ensure_ascii=False, sort_keys=True))
            for row in rows if (messages := messages_of(row)) is not None
        )

    dark_rows = load_jsonl_text(git_show(MAIN_REF, DARKWEB_EXCLUDED), DARKWEB_EXCLUDED)
    dark_hashes = {
        digest(json.dumps(messages, ensure_ascii=False, sort_keys=True))
        for row in dark_rows if (messages := messages_of(row)) is not None
    }
    eval_items = [
        (row, f"main:{EVAL_FILE}")
        for row in load_jsonl_text(git_show(MAIN_REF, EVAL_FILE), EVAL_FILE)
    ]
    train, evaluation, stats = select_and_split(
        candidates, eval_items, dark_hashes, 15, repetitive_hashes
    )
    if len(train) < 500: raise ValueError(f"Corpus pilote trop petit : {len(train)} train (minimum 500).")
    if len(evaluation) < 50: raise ValueError(f"Évaluation trop petite : {len(evaluation)} (minimum 50).")
    if stats["train_eval_prompt_overlap"] != 0: raise ValueError("Fuite de prompts entre train et eval.")
    output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(output_dir / "train.jsonl", train)
    write_jsonl(output_dir / "eval.jsonl", evaluation)
    manifest = {
        "project": "CodeMaster AI", "dataset_type": "pilot",
        "created_by": "training/build_pilot_dataset.py",
        "sources": BASE_FILES + [f"merge/verified-cybersecurity-clean:{VERIFIED_CORE}"],
        "excluded_archive": DARKWEB_EXCLUDED,
        "excluded_repetitive_sources": REPETITIVE_EXCLUDED_FILES,
        "evaluation_source": EVAL_FILE,
        "metrics": stats,
        "limitations": [
            "Pilot corpus is still dominated by OSINT and cybersecurity; it is not balanced general-purpose data.",
            "Exact-answer deduplication does not detect semantic paraphrases or factual errors.",
            "Security keyword quarantine is conservative and does not replace expert review.",
            "Do not treat this pilot as production-quality training data.",
        ],
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return manifest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("training/data/pilot"))
    args = parser.parse_args()
    build(args.output_dir)

if __name__ == "__main__":
    main()
