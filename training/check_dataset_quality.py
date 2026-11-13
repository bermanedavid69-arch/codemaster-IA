from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
TRAIN_FILES = ("train_1000.jsonl", "cybersecurity.jsonl", "cybersecurity_cases.jsonl")
MIN_EXAMPLES = 1000
MIN_UNIQUE_ASSISTANT_RATIO = 0.20


def validate_quality(data_dir: Path = DATA_DIR) -> dict:
    examples = []
    for filename in TRAIN_FILES:
        path = data_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Corpus absent : {path}")
        with path.open("r", encoding="utf-8") as handle:
            for line_number, raw in enumerate(handle, start=1):
                if not raw.strip():
                    continue
                try:
                    item = json.loads(raw)
                    messages = item["messages"]
                    if not messages or messages[-1]["role"] != "assistant":
                        raise ValueError("dernier message assistant absent")
                    answer = messages[-1]["content"].strip()
                    if not answer:
                        raise ValueError("réponse assistant vide")
                    examples.append((messages[0]["content"].strip(), answer))
                except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"{filename}:{line_number}: {exc}") from exc

    if len(examples) < MIN_EXAMPLES:
        raise ValueError(f"Corpus trop petit : {len(examples)}/{MIN_EXAMPLES} exemples.")

    answers = [answer for _, answer in examples]
    unique_answers = len(set(answers))
    answer_ratio = unique_answers / len(answers)
    duplicate_answer_count = sum(count - 1 for count in Counter(answers).values() if count > 1)
    result = {
        "examples": len(examples),
        "unique_assistant_answers": unique_answers,
        "unique_assistant_ratio": round(answer_ratio, 4),
        "repeated_answer_examples": duplicate_answer_count,
        "minimum_unique_assistant_ratio": MIN_UNIQUE_ASSISTANT_RATIO,
        "passed": answer_ratio >= MIN_UNIQUE_ASSISTANT_RATIO,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed"]:
        raise ValueError(
            "Qualité insuffisante : trop de réponses assistant sont répétées "
            f"({answer_ratio:.1%}, minimum requis {MIN_UNIQUE_ASSISTANT_RATIO:.0%}). "
            "Enrichis le corpus avec des réponses réellement variées et relues avant entraînement."
        )
    return result


if __name__ == "__main__":
    validate_quality()
