from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
TRAIN_FILE = "merged_training.jsonl"
MIN_EXAMPLES = 200
MIN_UNIQUE_ASSISTANT_RATIO = 0.50


def validate_quality(data_dir: Path = DATA_DIR) -> dict:
    path = data_dir / TRAIN_FILE
    if not path.is_file():
        raise FileNotFoundError(f"Corpus absent : {path}")
    examples = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
                messages = item["messages"]
                if not messages or messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                    raise ValueError("conversation doit commencer par user et finir par assistant")
                prompt = messages[0]["content"].strip()
                answer = messages[-1]["content"].strip()
                if not prompt or not answer:
                    raise ValueError("prompt ou réponse vide")
                examples.append((prompt, answer))
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{TRAIN_FILE}:{line_number}: {exc}") from exc
    if len(examples) < MIN_EXAMPLES:
        raise ValueError(f"Corpus trop petit : {len(examples)}/{MIN_EXAMPLES} exemples.")
    answers = [answer for _, answer in examples]
    unique_answers = len(set(answers))
    ratio = unique_answers / len(answers)
    result = {
        "examples": len(examples),
        "unique_assistant_answers": unique_answers,
        "unique_assistant_ratio": round(ratio, 4),
        "repeated_answer_examples": sum(n - 1 for n in Counter(answers).values() if n > 1),
        "minimum_examples": MIN_EXAMPLES,
        "minimum_unique_assistant_ratio": MIN_UNIQUE_ASSISTANT_RATIO,
        "passed": ratio > MIN_UNIQUE_ASSISTANT_RATIO,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed"]:
        raise ValueError(f"Diversité insuffisante : {ratio:.1%}, il faut dépasser 50%.")
    return result


if __name__ == "__main__":
    validate_quality()
