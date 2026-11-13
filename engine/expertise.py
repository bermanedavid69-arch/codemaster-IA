from __future__ import annotations

import json
import math
import os
import re
import threading
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CASE_FILE = ROOT_DIR / "training" / "data" / "cybersecurity_cases.jsonl"
MODEL_NAME = os.getenv(
    "CODEMASTER_EMBEDDING_MODEL",
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
)
TOKEN_RE = re.compile(r"[a-z0-9À-ÿ_+-]{3,}", re.IGNORECASE)
STOP_WORDS = {
    "avec", "dans", "pour", "plus", "comment", "quelle", "quels", "quel",
    "est", "une", "des", "les", "sur", "mon", "ma", "mes", "que", "qui",
    "the", "and", "for", "with", "from", "this", "that", "are", "you",
}

_CASES: list[dict] | None = None
_MODEL = None
_VECTORS: list[list[float]] | None = None
_SEMANTIC_ERROR: str | None = None
_LOCK = threading.Lock()


def _tokens(value: str) -> list[str]:
    return [
        token.lower()
        for token in TOKEN_RE.findall(value)
        if token.lower() not in STOP_WORDS
    ]


def load_cases() -> list[dict]:
    global _CASES
    if _CASES is not None:
        return _CASES
    cases = []
    if not CASE_FILE.exists():
        _CASES = cases
        return cases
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
                        "search_text": question + "\n" + answer,
                        "tokens": set(_tokens(question + " " + answer)),
                    })
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                continue
    _CASES = cases
    return cases


def _lexical_scores(query: str, cases: list[dict]) -> list[float]:
    query_tokens = set(_tokens(query))
    if not query_tokens or not cases:
        return [0.0] * len(cases)
    document_frequency = {
        token: sum(token in case["tokens"] for case in cases)
        for token in query_tokens
    }
    raw_scores = []
    for case in cases:
        overlap = query_tokens.intersection(case["tokens"])
        score = sum(
            math.log(1 + len(cases) / (1 + document_frequency[token]))
            for token in overlap
        )
        score += len(overlap) / max(1, len(query_tokens))
        raw_scores.append(score)
    maximum = max(raw_scores, default=0.0)
    return [score / maximum if maximum else 0.0 for score in raw_scores]


def _as_vector_list(vector) -> list[float]:
    return vector.tolist() if hasattr(vector, "tolist") else list(vector)


def _load_semantic_index(cases: list[dict]) -> bool:
    global _MODEL, _VECTORS, _SEMANTIC_ERROR
    if _VECTORS is not None and _MODEL is not None:
        return True
    if _SEMANTIC_ERROR:
        return False
    with _LOCK:
        if _VECTORS is not None and _MODEL is not None:
            return True
        if _SEMANTIC_ERROR:
            return False
        try:
            from fastembed import TextEmbedding
            _MODEL = TextEmbedding(model_name=MODEL_NAME)
            texts = [case["search_text"] for case in cases]
            _VECTORS = [_as_vector_list(vector) for vector in _MODEL.embed(texts)]
            return True
        except Exception as exc:
            _SEMANTIC_ERROR = f"{type(exc).__name__}: {exc}"
            _MODEL = None
            _VECTORS = None
            return False


def _cosine(left: list[float], right: list[float]) -> float:
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return dot / (left_norm * right_norm)


def search_cases(query: str, limit: int = 3) -> list[dict]:
    cases = load_cases()
    if not cases or not query.strip():
        return []

    lexical = _lexical_scores(query, cases)
    semantic_available = _load_semantic_index(cases)
    semantic_scores = [0.0] * len(cases)
    raw_semantic_scores = [0.0] * len(cases)

    if semantic_available and _MODEL is not None and _VECTORS is not None:
        try:
            query_vector = _as_vector_list(next(_MODEL.embed([query])))
            raw_semantic_scores = [
                max(-1.0, min(1.0, _cosine(query_vector, vector)))
                for vector in _VECTORS
            ]
            # Normalize cosine similarities to [0, 1] before hybrid ranking.
            semantic_scores = [(score + 1.0) / 2.0 for score in raw_semantic_scores]
            combined = [
                0.78 * semantic_scores[index] + 0.22 * lexical[index]
                for index in range(len(cases))
            ]
            method = "hybrid_semantic_multilingual_minilm_plus_lexical"
        except Exception as exc:
            global _SEMANTIC_ERROR
            _SEMANTIC_ERROR = f"{type(exc).__name__}: {exc}"
            combined = lexical
            method = "lexical_fallback"
    else:
        combined = lexical
        method = "lexical_fallback"

    ranked = sorted(
        range(len(cases)),
        key=lambda index: combined[index],
        reverse=True,
    )
    if method.startswith("hybrid"):
        ranked = [
            index for index in ranked
            if lexical[index] > 0 or raw_semantic_scores[index] >= 0.30
        ]
    results = []
    for index in ranked[:max(1, min(limit, 5))]:
        if combined[index] <= 0:
            continue
        case = cases[index]
        results.append({
            "id": case["id"],
            "question": case["question"],
            "answer": case["answer"],
            "score": round(combined[index], 4),
            "semantic_score": round(raw_semantic_scores[index], 4) if method.startswith("hybrid") else None,
            "retrieval": method,
        })
    return results


def build_expertise_context(query: str, limit: int = 2) -> str:
    matches = search_cases(query, limit=limit)
    if not matches:
        return ""
    sections = [
        "EXEMPLES TECHNIQUES INTERNES DE CYBERSÉCURITÉ",
        "Ces cas sont des analogies pédagogiques, pas des preuves du cas présent. "
        "Adapte-les aux faits, versions et contraintes réellement fournis.",
    ]
    for index, item in enumerate(matches, 1):
        sections.append(
            f"Cas {index} — {item['id']} (pertinence {item['score']})\n"
            f"Question similaire : {item['question']}\n"
            f"Réponse de référence : {item['answer']}"
        )
    return "\n\n".join(sections)[:5200]


def expertise_profile() -> dict:
    cases = load_cases()
    semantic_installed = False
    try:
        import fastembed  # noqa: F401
        semantic_installed = True
    except ImportError:
        pass
    return {
        "engine": "CodeMaster Cybersecurity Expertise",
        "retrieval": "hybrid multilingual MiniLM embeddings + lexical IDF",
        "semantic_model": MODEL_NAME,
        "semantic_dependency_installed": semantic_installed,
        "semantic_index_loaded": _VECTORS is not None,
        "semantic_error": _SEMANTIC_ERROR,
        "case_count": len(cases),
        "case_file": "training/data/cybersecurity_cases.jsonl",
        "limitations": [
            "Le premier chargement du modèle télécharge ses poids et peut prendre du temps.",
            "Sans fastembed ou si le modèle ne peut pas être chargé, la recherche revient au classement lexical.",
            "Les exemples améliorent le contexte du dialogue mais ne modifient pas les poids du modèle.",
            "La qualité doit être mesurée sur un jeu d'évaluation indépendant.",
        ],
    }
