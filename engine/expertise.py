from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CASE_FILE = ROOT_DIR / "training" / "data" / "cybersecurity_cases.jsonl"
TOKEN_RE = re.compile(r"[a-z0-9À-ÿ_+-]{3,}", re.IGNORECASE)
STOP_WORDS = {
    "avec", "dans", "pour", "plus", "comment", "quelle", "quels", "quel",
    "est", "une", "des", "les", "sur", "mon", "ma", "mes", "que", "qui",
    "the", "and", "for", "with", "from", "this", "that", "are", "you",
}


def _tokens(value: str) -> list[str]:
    return [
        token.lower()
        for token in TOKEN_RE.findall(value)
        if token.lower() not in STOP_WORDS
    ]


def load_cases() -> list[dict]:
    if not CASE_FILE.exists():
        return []
    cases = []
    with CASE_FILE.open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
                messages = item["messages"]
                if (
                    not isinstance(item.get("id"), str)
                    or len(messages) < 2
                    or messages[0].get("role") != "user"
                    or messages[-1].get("role") != "assistant"
                ):
                    continue
                question = messages[0]["content"]
                answer = messages[-1]["content"]
                if isinstance(question, str) and isinstance(answer, str):
                    cases.append({
                        "id": item["id"],
                        "question": question,
                        "answer": answer,
                        "tokens": set(_tokens(question + " " + answer)),
                    })
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                continue
    return cases


def search_cases(query: str, limit: int = 3) -> list[dict]:
    query_tokens = set(_tokens(query))
    if not query_tokens:
        return []
    cases = load_cases()
    if not cases:
        return []
    document_frequency = {
        token: sum(token in case["tokens"] for case in cases)
        for token in query_tokens
    }
    ranked = []
    for case in cases:
        overlap = query_tokens.intersection(case["tokens"])
        if not overlap:
            continue
        score = sum(
            math.log(1 + len(cases) / (1 + document_frequency[token]))
            for token in overlap
        )
        score += len(overlap) / max(1, len(query_tokens))
        ranked.append((score, case))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "id": case["id"],
            "question": case["question"],
            "answer": case["answer"],
            "score": round(score, 3),
        }
        for score, case in ranked[:max(1, min(limit, 5))]
    ]


def build_expertise_context(query: str, limit: int = 2) -> str:
    matches = search_cases(query, limit=limit)
    if not matches:
        return ""
    sections = [
        "EXEMPLES TECHNIQUES INTERNES DE CYBERSÉCURITÉ",
        "Utilise ces cas comme exemples de méthode et de profondeur, pas comme vérité universelle. "
        "Adapte l'analyse au contexte présent, vérifie les versions et distingue faits, hypothèses et preuves.",
    ]
    for index, item in enumerate(matches, 1):
        sections.append(
            f"Cas {index} — {item['id']}\n"
            f"Question similaire : {item['question']}\n"
            f"Réponse de référence : {item['answer']}"
        )
    return "\n\n".join(sections)[:5200]


def expertise_profile() -> dict:
    cases = load_cases()
    domains = sorted({
        token for case in cases for token in case["tokens"]
        if token in {
            "réseau", "linux", "windows", "api", "owasp", "tls", "dns",
            "ransomware", "phishing", "cloud", "kerberos", "cryptographie",
            "active", "directory", "incident", "forensic",
        }
    })
    return {
        "engine": "CodeMaster Cybersecurity Expertise",
        "retrieval": "lexical IDF ranking over reviewed case dialogues",
        "case_count": len(cases),
        "case_file": "training/data/cybersecurity_cases.jsonl",
        "domains_detected": domains,
        "limitations": [
            "La recherche est lexicale, pas une compréhension sémantique par embeddings.",
            "Les exemples améliorent le contexte du dialogue mais ne modifient pas les poids du modèle.",
            "La qualité dépend du corpus et doit être évaluée par des tests indépendants.",
        ],
    }
