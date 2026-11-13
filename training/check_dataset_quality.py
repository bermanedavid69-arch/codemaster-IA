from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
MIN_EXAMPLES = 200
MIN_UNIQUE_ASSISTANT_RATIO = 0.50


def norm(value: str) -> str:
    return re.sub(r"\\s+", " ", value).strip().casefold()


def validate_quality(data_dir: Path = DATA_DIR) -> dict:
    paths = sorted(data_dir.glob("merged_training_*.jsonl"))
    if not paths:
        raise FileNotFoundError(f"Aucun fragment fusionné trouvé dans {data_dir}")
    examples, prompts = [], set()
    for path in paths:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, raw in enumerate(handle, start=1):
                if not raw.strip():
                    continue
                try:
                    item = json.loads(raw)
                    messages = item["messages"]
                    if not isinstance(messages, list) or len(messages) < 2:
                        raise ValueError("messages invalide")
                    previous = None
                    for msg in messages:
                        role, content = msg.get("role"), msg.get("content")
                        if role not in {"user", "assistant"} or role == previous:
                            raise ValueError("rôles invalides ou non alternés")
                        if not isinstance(content, str) or not content.strip():
                            raise ValueError("contenu vide")
                        previous = role
                    if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                        raise ValueError("conversation doit commencer par user et finir par assistant")
                    prompt, answer = messages[0]["content"], messages[-1]["content"]
                    key = norm(prompt)
                    if key in prompts:
                        raise ValueError("prompt dupliqué dans le corpus fusionné")
                    prompts.add(key)
                    examples.append((prompt, answer))
                except (json.JSONDecodeError, KeyError, TypeError, AttributeError, ValueError) as exc:
                    raise ValueError(f"{path.name}:{line_number}: {exc}") from exc
    if len(examples) < MIN_EXAMPLES:
        raise ValueError(f"Corpus trop petit : {len(examples)}/{MIN_EXAMPLES}")
    counts = Counter(answer for _, answer in examples)
    unique_answers = len(counts)
    ratio = unique_answers / len(examples)
    result = {
        "examples": len(examples),
        "unique_prompts": len(prompts),
        "unique_assistant_answers": unique_answers,
        "unique_assistant_ratio": round(ratio, 4),
        "repeated_answer_examples": sum(n - 1 for n in counts.values() if n > 1),
        "shards": [p.name for p in paths],
        "minimum_examples": MIN_EXAMPLES,
        "minimum_unique_assistant_ratio": MIN_UNIQUE_ASSISTANT_RATIO,
        "passed": ratio > MIN_UNIQUE_ASSISTANT_RATIO,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed"]:
        raise ValueError(f"Diversité insuffisante : {ratio:.1%}; seuil requis > 50%.")
    return result


if __name__ == "__main__":
    validate_quality()
