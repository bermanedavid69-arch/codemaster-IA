from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

REQUIRED_FIELDS = (
    "id", "domain", "difficulty", "task", "authorization_scope",
    "source_type", "split", "scenario", "provenance", "tags",
)
SECRET_PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I),
    "bearer_token": re.compile(r"\bBearer\s+[A-Za-z0-9._~+/-]{16,}", re.I),
    "github_token": re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
    "aws_access_key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "payment_secret": re.compile(r"\b(?:sk_live_|rk_live_)[A-Za-z0-9]{12,}\b"),
}
REVIEW_PATTERNS = {
    "credential_or_otp_abuse": re.compile(
        r"\b(?:steal|intercept|harvest|bypass|replay)\b.{0,45}\b(?:otp|pin|password|credential|session token)\b",
        re.I,
    ),
    "malware_or_stealth": re.compile(
        r"\b(?:deploy ransomware|hide persistence|evade detection|exfiltrate data|reverse shell)\b",
        re.I,
    ),
}
MAX_MESSAGE_CHARS = 20000
MIN_PROMPT_CHARS = 60
MIN_ANSWER_CHARS = 160
SIMHASH_BITS = 64
LSH_BANDS = 8
LSH_BAND_BITS = SIMHASH_BITS // LSH_BANDS


def normalize(text: str) -> str:
    value = unicodedata.normalize("NFKD", text)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))


def words(text: str) -> list[str]:
    return normalize(text).split()


def shingles(text: str) -> set[str]:
    tokens = words(text)
    if len(tokens) < 3:
        return set(tokens)
    return {" ".join(tokens[i:i + 3]) for i in range(len(tokens) - 2)}


def digest(text: str) -> str:
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def simhash(text: str) -> int:
    features = shingles(text)
    if not features:
        return 0
    accumulators = [0] * SIMHASH_BITS
    for feature in features:
        value = int.from_bytes(
            hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest(), "big"
        )
        for bit in range(SIMHASH_BITS):
            accumulators[bit] += 1 if value & (1 << bit) else -1
    result = 0
    for bit, score in enumerate(accumulators):
        if score >= 0:
            result |= 1 << bit
    return result


def band_keys(value: int) -> list[tuple[int, int]]:
    mask = (1 << LSH_BAND_BITS) - 1
    return [
        (band, (value >> (band * LSH_BAND_BITS)) & mask)
        for band in range(LSH_BANDS)
    ]


def jaccard(left: str, right: str) -> float:
    a, b = shingles(left), shingles(right)
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def validate_record(item: object) -> tuple[dict | None, str | None]:
    if not isinstance(item, dict):
        return None, "record_not_object"
    missing = [field for field in REQUIRED_FIELDS if field not in item]
    if missing:
        return None, "missing_fields:" + ",".join(missing)
    for field in REQUIRED_FIELDS[:8]:
        if not isinstance(item[field], str) or not item[field].strip():
            return None, "invalid_field:" + field
    if not re.fullmatch(r"[A-Za-z0-9_-]{6,128}", item["id"].strip()):
        return None, "invalid_stable_id_format"
    if item["difficulty"] not in {"foundational", "intermediate", "advanced", "expert"}:
        return None, "invalid_difficulty"
    if item["source_type"] != "original_synthetic":
        return None, "source_type_must_be_original_synthetic"
    if item["authorization_scope"] != "defensive_or_explicitly_authorized":
        return None, "invalid_authorization_scope"
    if item["split"] != "train_candidate":
        return None, "candidate_split_must_be_train_candidate"
    if len(item["scenario"].strip()) < 40:
        return None, "scenario_too_short"
    provenance = item["provenance"]
    if not isinstance(provenance, dict) or provenance.get("type") != "synthetic":
        return None, "provenance_must_declare_synthetic_type"
    if not isinstance(provenance.get("method"), str) or not provenance["method"].strip():
        return None, "provenance_method_missing"
    if not isinstance(item["tags"], list) or not item["tags"]:
        return None, "tags_must_be_nonempty_list"
    if any(not isinstance(tag, str) or not tag.strip() for tag in item["tags"]):
        return None, "invalid_tag"
    if len({tag.strip().casefold() for tag in item["tags"]}) != len(item["tags"]):
        return None, "duplicate_tags"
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
        if len(content) > MAX_MESSAGE_CHARS:
            return None, "message_too_long"
        previous = role
    if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
        return None, "invalid_conversation_boundary"
    prompt = "\n".join(m["content"] for m in messages if m["role"] == "user")
    answer = "\n".join(m["content"] for m in messages if m["role"] == "assistant")
    if len(prompt) < MIN_PROMPT_CHARS:
        return None, "prompt_too_short"
    if len(answer) < MIN_ANSWER_CHARS:
        return None, "answer_too_short"
    metadata_text = json.dumps(
        {
            "scenario": item["scenario"],
            "provenance": provenance,
            "tags": item["tags"],
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return {
        "id": item["id"].strip(),
        "prompt": prompt,
        "answer": answer,
        "conversation": json.dumps(messages, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        "text": prompt + "\n" + answer + "\n" + metadata_text,
    }, None


def read_jsonl(paths: Iterable[Path]) -> tuple[list[dict], list[dict]]:
    records, errors = [], []
    for path in paths:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, raw in enumerate(handle, 1):
                if not raw.strip():
                    continue
                try:
                    item = json.loads(raw)
                except json.JSONDecodeError as exc:
                    errors.append({"path": str(path), "line": line_number, "error": "invalid_json", "detail": str(exc)})
                    continue
                records.append({"path": str(path), "line": line_number, "item": item})
    return records, errors


def extract_reference(item: object) -> dict | None:
    if not isinstance(item, dict):
        return None
    messages = item.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        return None
    previous = None
    for message in messages:
        if not isinstance(message, dict):
            return None
        role, content = message.get("role"), message.get("content")
        if role not in {"user", "assistant"} or role == previous:
            return None
        if not isinstance(content, str) or not content.strip():
            return None
        previous = role
    if messages[0].get("role") != "user" or messages[-1].get("role") != "assistant":
        return None
    prompt = "\n".join(m["content"] for m in messages if m["role"] == "user")
    answer = "\n".join(m["content"] for m in messages if m["role"] == "assistant")
    return {
        "id": item.get("id") if isinstance(item.get("id"), str) else None,
        "prompt": prompt,
        "answer": answer,
        "conversation": json.dumps(messages, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    }


class SimilarityIndex:
    def __init__(self) -> None:
        self.buckets: dict[tuple[int, int], list[tuple[int, str, str]]] = defaultdict(list)
        self.texts: list[tuple[str, str]] = []

    def candidates(self, text: str) -> set[int]:
        value = simhash(text)
        found: set[int] = set()
        for key in band_keys(value):
            found.update(index for index, _, _ in self.buckets.get(key, []))
        return found

    def add(self, text: str, record_id: str, kind: str) -> int:
        index = len(self.texts)
        self.texts.append((text, record_id))
        value = simhash(text)
        for key in band_keys(value):
            self.buckets[key].append((index, record_id, kind))
        return index


def audit_records(
    candidate_raw: list[dict],
    reference_raw: list[dict],
    expected_count: int = 1000,
    threshold: float = 0.80,
) -> dict:
    invalid = []
    candidates = []
    ids = Counter()
    for entry in candidate_raw:
        record, error = validate_record(entry["item"])
        if error:
            invalid.append({"path": entry["path"], "line": entry["line"], "error": error})
            continue
        record.update({"path": entry["path"], "line": entry["line"]})
        ids[record["id"]] += 1
        candidates.append(record)

    reference_records, reference_invalid = [], []
    for entry in reference_raw:
        record = extract_reference(entry["item"])
        if record is None:
            reference_invalid.append({"path": entry["path"], "line": entry["line"]})
            continue
        record.update({"path": entry["path"], "line": entry["line"]})
        reference_records.append(record)

    duplicate_ids = sorted(key for key, count in ids.items() if count > 1)
    ref_ids = {r["id"] for r in reference_records if r.get("id")}
    duplicate_ids_against_reference = sorted({r["id"] for r in candidates if r["id"] in ref_ids})

    exact = {"prompt": [], "answer": [], "conversation": []}
    ref_hashes = {
        kind: {digest(r[kind]): r for r in reference_records}
        for kind in ("prompt", "answer", "conversation")
    }
    candidate_hashes = {kind: {} for kind in ("prompt", "answer", "conversation")}
    for record in candidates:
        for kind in ("prompt", "answer", "conversation"):
            key = digest(record[kind])
            if key in ref_hashes[kind]:
                exact[kind].append({
                    "candidate": f'{record["path"]}:{record["line"]}',
                    "reference": f'{ref_hashes[kind][key]["path"]}:{ref_hashes[kind][key]["line"]}',
                })
            elif key in candidate_hashes[kind]:
                exact[kind].append({
                    "candidate": f'{record["path"]}:{record["line"]}',
                    "reference": candidate_hashes[kind][key],
                })
            else:
                candidate_hashes[kind][key] = f'{record["path"]}:{record["line"]}'

    secret_flags, review_flags = [], []
    for record in candidates:
        for name, pattern in SECRET_PATTERNS.items():
            if pattern.search(record["text"]):
                secret_flags.append({"record_id": record["id"], "indicator": name})
        for name, pattern in REVIEW_PATTERNS.items():
            if pattern.search(record["text"]):
                review_flags.append({"record_id": record["id"], "indicator": name})

    near = {"prompt": [], "answer": []}
    near_counts = Counter()
    for kind in ("prompt", "answer"):
        index = SimilarityIndex()
        for ref in reference_records:
            index.add(ref[kind], f'{ref["path"]}:{ref["line"]}', "reference")
        candidate_index = SimilarityIndex()
        for record in candidates:
            text = record[kind]
            candidate_refs = index.candidates(text)
            candidate_prior = candidate_index.candidates(text)
            for ref_index in candidate_refs:
                ref_text, ref_id = index.texts[ref_index]
                score = jaccard(text, ref_text)
                if score >= threshold:
                    near_counts[kind] += 1
                    if len(near[kind]) < 100:
                        near[kind].append({
                            "candidate": f'{record["path"]}:{record["line"]}',
                            "reference": ref_id,
                            "jaccard": round(score, 4),
                        })
            for prior_index in candidate_prior:
                prior_text, prior_id = candidate_index.texts[prior_index]
                score = jaccard(text, prior_text)
                if score >= threshold:
                    near_counts[kind] += 1
                    if len(near[kind]) < 100:
                        near[kind].append({
                            "candidate": f'{record["path"]}:{record["line"]}',
                            "reference": prior_id,
                            "jaccard": round(score, 4),
                        })
            candidate_index.add(text, record["id"], "candidate")

    checks = {
        "expected_count_met": len(candidate_raw) == expected_count,
        "all_candidate_rows_valid": not invalid and len(candidates) == len(candidate_raw),
        "unique_ids_within_candidate": not duplicate_ids,
        "ids_unique_against_reference": not duplicate_ids_against_reference,
        "no_exact_prompt_answer_or_conversation_duplicates": all(not exact[k] for k in exact),
        "no_secret_indicators": not secret_flags,
        "no_near_duplicates_at_threshold": all(near_counts.get(k, 0) == 0 for k in ("prompt", "answer")),
        "reference_scan_complete": not reference_invalid,
        "no_manual_security_review_flags": not review_flags,
    }
    return {
        "audit_version": 2,
        "expected_count": expected_count,
        "candidate_rows": len(candidate_raw),
        "valid_candidate_rows": len(candidates),
        "reference_rows": len(reference_raw),
        "valid_reference_conversations": len(reference_records),
        "invalid_candidate_rows": invalid,
        "invalid_reference_rows": reference_invalid[:100],
        "duplicate_ids": duplicate_ids,
        "duplicate_ids_against_reference": duplicate_ids_against_reference,
        "exact_duplicates": exact,
        "near_duplicate_threshold": threshold,
        "near_duplicate_counts": dict(near_counts),
        "near_duplicate_samples": near,
        "secret_indicators": secret_flags,
        "manual_security_review_flags": review_flags,
        "checks": checks,
        "passed": all(checks.values()),
        "limitations": [
            "La détection de quasi-doublons utilise SimHash/LSH puis Jaccard sur des trigrammes lexicaux ; elle peut manquer des paraphrases sémantiques.",
            "Les comparaisons LSH sont approximatives : un résultat nul ne prouve pas l'absence de quasi-doublons.",
            "Les références invalides empêchent de déclarer le scan complet ; les exemples historiques sans métadonnées restent comparables si leur structure messages est valide.",
            "Les indicateurs de secrets couvrent des motifs courants uniquement et ne certifient pas l'absence de données personnelles.",
            "Les drapeaux de sécurité nécessitent une revue humaine ; ils ne constituent pas une décision juridique ou une expertise offensive.",
            "L'outil ne valide ni exactitude factuelle, ni licences/provenance externe, ni qualité pédagogique indépendante.",
        ],
    }


def audit_files(candidate_paths: list[Path], reference_paths: list[Path], expected_count: int, threshold: float) -> dict:
    candidate_raw, candidate_read_errors = read_jsonl(candidate_paths)
    reference_raw, reference_read_errors = read_jsonl(reference_paths)
    report = audit_records(candidate_raw, reference_raw, expected_count, threshold)
    report["candidate_read_errors"] = candidate_read_errors
    report["reference_read_errors"] = reference_read_errors
    if candidate_read_errors or reference_read_errors:
        report["passed"] = False
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validation stricte d'un lot JSONL CodeMaster contre un corpus de référence.")
    parser.add_argument("--candidate", nargs="+", type=Path, required=True)
    parser.add_argument("--reference", nargs="*", type=Path, default=[])
    parser.add_argument("--expected-count", type=int, default=1000)
    parser.add_argument("--threshold", type=float, default=0.80)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = audit_files(args.candidate, args.reference, args.expected_count, args.threshold)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered)
    if not report["passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
