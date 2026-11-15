from __future__ import annotations
import argparse, hashlib, json, re, subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from pipeline_checks import (
    PROTECTED_MIN_COUNTS, PROTECTED_TOTAL_MIN, compute_dataset_fingerprint,
    count_jsonl_records, sha256_bytes, sha256_file,
)
from check_dataset_quality import validate_quality

BUILDER_VERSION = "2.0.0"
MAIN_REF = "refs/remotes/origin/main"
VERIFIED_REF = "refs/remotes/origin/merge/verified-cybersecurity-clean"
BASE_FILES = [
    "training/data/merged_training_01.jsonl", "training/data/merged_training_02.jsonl",
    "training/data/merged_training_03.jsonl", "training/data/merged_training_04.jsonl",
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

def source_label(ref: str, path: str) -> str:
    """Étiquette de source ; 'main:' conservé pour la compatibilité avec les anciens corpus."""
    return f"main:{path}" if ref == MAIN_REF else f"{ref}:{path}"

def git_show(ref: str, path: str) -> str:
    result = subprocess.run(["git", "show", f"{ref}:{path}"], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout.decode("utf-8")

def git_rev(ref: str) -> str:
    try:
        out = subprocess.run(["git", "rev-parse", ref], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return out.stdout.decode("utf-8").strip()
    except (subprocess.CalledProcessError, OSError):
        return "unknown"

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

def prompt_and_answer(messages: list[dict]) -> tuple[str, str]:
    return (
        "\n".join(m["content"] for m in messages if m["role"] == "user"),
        "\n".join(m["content"] for m in messages if m["role"] == "assistant"),
    )

def category_of(item: object) -> str:
    if not isinstance(item, dict): return "unspecified"
    meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
    return str(meta.get("topic") or item.get("domain") or item.get("topic") or "unspecified")

def select_and_split(candidates, eval_items, excluded_hashes=None, eval_percent=15, protected_sources=None):
    """Sélectionne et sépare les données.

    Les sources listées dans ``protected_sources`` (les 129 exemples d'outils) ne sont jamais
    dédupliquées, jamais mises en quarantaine silencieusement et jamais envoyées en évaluation :
    un exemple protégé invalide, à revoir ou en conflit avec l'évaluation arrête la construction.
    """
    excluded_hashes = excluded_hashes or set()
    protected_sources = set(protected_sources or ())
    seen_prompts, seen_answers = {}, set()
    accepted, counts = [], Counter()
    ordered = [c for c in candidates if c[1] in protected_sources] + [c for c in candidates if c[1] not in protected_sources]
    for item, source in ordered:
        is_protected = source in protected_sources
        messages = messages_of(item)
        if messages is None:
            if is_protected:
                raise ValueError(f"Exemple protégé invalide dans {source} : structure de conversation incorrecte.")
            counts["invalid"] += 1; continue
        conv_key = digest(json.dumps(messages, ensure_ascii=False, sort_keys=True))
        if conv_key in excluded_hashes:
            if is_protected:
                raise ValueError(f"Exemple protégé de {source} présent dans l'archive exclue : décision humaine requise.")
            counts["excluded_darkweb_archive"] += 1; continue
        if str(item.get("split", "")).casefold() in {"eval", "validation", "test"}:
            if is_protected:
                raise ValueError(f"Exemple protégé de {source} marqué comme évaluation : décision humaine requise.")
            counts["excluded_eval_marker"] += 1; continue
        prompt, answer = prompt_and_answer(messages)
        match = MANUAL_REVIEW.search(prompt + "\n" + answer)
        if match:
            if is_protected:
                raise ValueError(
                    f"Exemple protégé de {source} déclenche la revue manuelle ({match.group(0)!r}) : "
                    "vérifie-le et ajuste le filtre explicitement, il ne sera pas supprimé en silence."
                )
            counts["quarantined_manual_security_review"] += 1; continue
        prompt_key, answer_key = digest(normalize(prompt)), digest(normalize(answer))
        if is_protected:
            if prompt_key in seen_prompts:
                counts["protected_duplicate_prompt_kept"] += 1
            seen_prompts.setdefault(prompt_key, answer_key)
            seen_answers.add(answer_key)
            accepted.append(({"messages": messages, "metadata": {"source": source, "category": category_of(item)}}, source, prompt_key))
            continue
        if prompt_key in seen_prompts:
            counts["duplicate_prompt"] += 1
            if seen_prompts[prompt_key] != answer_key: counts["conflicting_prompt_answers"] += 1
            continue
        if answer_key in seen_answers:
            counts["repeated_exact_answer"] += 1; continue
        seen_prompts[prompt_key] = answer_key
        seen_answers.add(answer_key)
        accepted.append(({"messages": messages, "metadata": {"source": source, "category": category_of(item)}}, source, prompt_key))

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
        eval_rows.append({"messages": messages, "metadata": {"source": source, "split": "eval", "category": category_of(item)}})

    protected_conflicts = [row for row in accepted if row[2] in eval_prompts and row[1] in protected_sources]
    if protected_conflicts:
        raise ValueError(
            f"{len(protected_conflicts)} exemple(s) protégé(s) ont le même prompt qu'un exemple d'évaluation "
            "(fuite train/eval) : décision humaine requise."
        )
    before = len(accepted)
    accepted = [row for row in accepted if row[2] not in eval_prompts]
    counts["train_eval_prompt_conflicts_removed"] = before - len(accepted)

    train_rows, heldout_rows = [], []
    for row, source, prompt_key in accepted:
        if source not in protected_sources and int(prompt_key[:8], 16) % 100 < eval_percent:
            heldout_rows.append({"messages": row["messages"], "metadata": {"source": source, "split": "eval_holdout", "category": row["metadata"]["category"]}})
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
        "train_eval_prompt_overlap": len(train_prompts & eval_prompts),
        "protected_examples_in_train": sum(1 for r in train_rows if r["metadata"]["source"] in protected_sources),
        "train_by_source": dict(Counter(r["metadata"]["source"] for r in train_rows)),
        "train_by_category": dict(Counter(r["metadata"]["category"] for r in train_rows)),
        "eval_by_category": dict(Counter(r["metadata"]["category"] for r in eval_rows)),
        **dict(counts),
    }
    return train_rows, eval_rows, stats

def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows: handle.write(json.dumps(row, ensure_ascii=False) + "\n")

def build(output_dir: Path, source_ref: str = MAIN_REF) -> dict:
    candidates, source_files, loaded_counts = [], {}, {}
    for path in BASE_FILES:
        content = git_show(source_ref, path)
        rows = load_jsonl_text(content, path)
        loaded_counts[path] = len(rows)
        source_files[path] = {"sha256": sha256_bytes(content.encode("utf-8")), "records": len(rows)}
        candidates.extend((row, source_label(source_ref, path)) for row in rows)
    core_content = git_show(VERIFIED_REF, VERIFIED_CORE)
    core = load_jsonl_text(core_content, VERIFIED_CORE)
    source_files[f"merge/verified-cybersecurity-clean:{VERIFIED_CORE}"] = {
        "sha256": sha256_bytes(core_content.encode("utf-8")), "records": len(core)}
    core = [row for row in core if row.get("domain") != "wifi_security"]
    candidates.extend((row, f"merge/verified-cybersecurity-clean:{VERIFIED_CORE}") for row in core)

    dark_rows = load_jsonl_text(git_show(source_ref, DARKWEB_EXCLUDED), DARKWEB_EXCLUDED)
    dark_hashes = {
        digest(json.dumps(messages, ensure_ascii=False, sort_keys=True))
        for row in dark_rows if (messages := messages_of(row)) is not None
    }
    eval_content = git_show(source_ref, EVAL_FILE)
    eval_rows_raw = load_jsonl_text(eval_content, EVAL_FILE)
    source_files[EVAL_FILE] = {"sha256": sha256_bytes(eval_content.encode("utf-8")), "records": len(eval_rows_raw)}
    eval_items = [(row, source_label(source_ref, EVAL_FILE)) for row in eval_rows_raw]

    protected_labels = {source_label(source_ref, p) for p in PROTECTED_MIN_COUNTS}
    for path, minimum in PROTECTED_MIN_COUNTS.items():
        if loaded_counts[path] < minimum:
            raise ValueError(f"{path} contient {loaded_counts[path]} exemples, minimum attendu {minimum} : fichier tronqué ?")
    train, evaluation, stats = select_and_split(candidates, eval_items, dark_hashes, 15, protected_sources=protected_labels)
    if len(train) < 500: raise ValueError(f"Corpus pilote trop petit : {len(train)} train (minimum 500).")
    if len(evaluation) < 50: raise ValueError(f"Évaluation trop petite : {len(evaluation)} (minimum 50).")
    if stats["train_eval_prompt_overlap"] != 0: raise ValueError("Fuite de prompts entre train et eval.")

    protected_report = {}
    for path in PROTECTED_MIN_COUNTS:
        label = source_label(source_ref, path)
        in_train = sum(1 for r in train if r["metadata"]["source"] == label)
        if in_train != loaded_counts[path]:
            raise ValueError(f"{path} : {in_train} exemples dans le train sur {loaded_counts[path]} chargés (aucun ne doit manquer).")
        protected_report[path] = {"loaded": loaded_counts[path], "in_train": in_train, "required_min": PROTECTED_MIN_COUNTS[path]}
    total_in_train = sum(v["in_train"] for v in protected_report.values())
    if total_in_train < PROTECTED_TOTAL_MIN:
        raise ValueError(f"Exemples d'outils dans le train : {total_in_train}/{PROTECTED_TOTAL_MIN}.")
    protected_report["total_in_train"] = total_in_train
    protected_report["total_required_min"] = PROTECTED_TOTAL_MIN

    output_dir.mkdir(parents=True, exist_ok=True)
    write_jsonl(output_dir / "train.jsonl", train)
    write_jsonl(output_dir / "eval.jsonl", evaluation)
    quality = validate_quality(output_dir, protected=PROTECTED_MIN_COUNTS, quiet=True)
    train_sha, eval_sha = sha256_file(output_dir / "train.jsonl"), sha256_file(output_dir / "eval.jsonl")
    manifest = {
        "project": "CodeMaster AI", "dataset_type": "pilot",
        "created_by": "training/build_pilot_dataset.py",
        "builder_version": BUILDER_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_ref": source_ref, "source_commit": git_rev(source_ref),
        "dataset_fingerprint": compute_dataset_fingerprint(BUILDER_VERSION, train_sha, eval_sha),
        "files": {
            "train.jsonl": {"sha256": train_sha, "examples": len(train), "bytes": (output_dir / "train.jsonl").stat().st_size},
            "eval.jsonl": {"sha256": eval_sha, "examples": len(evaluation), "bytes": (output_dir / "eval.jsonl").stat().st_size},
        },
        "source_files": source_files,
        "split": {"train": len(train), "eval": len(evaluation), "holdout_percent": 15},
        "protected_examples": protected_report,
        "quality_checks": quality,
        "sources": BASE_FILES + [f"merge/verified-cybersecurity-clean:{VERIFIED_CORE}"],
        "excluded_archive": DARKWEB_EXCLUDED, "evaluation_source": EVAL_FILE,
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
    print(f"Exemples d'outils protégés dans le train : {total_in_train}/{PROTECTED_TOTAL_MIN}")
    return manifest

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("training/data/pilot"))
    parser.add_argument("--source-ref", default=MAIN_REF,
                        help="Référence git d'où lire les sources (par défaut origin/main).")
    args = parser.parse_args()
    build(args.output_dir, args.source_ref)

if __name__ == "__main__":
    main()
