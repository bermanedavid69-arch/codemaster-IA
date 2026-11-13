from __future__ import annotations
import json, re
from collections import Counter
from pathlib import Path
import os

DATA_DIR = Path(os.getenv("CODEMASTER_DATA_DIR", str(Path(__file__).resolve().parent / "data" / "pilot")))
MIN_TRAIN_EXAMPLES = 500
MIN_EVAL_EXAMPLES = 50
MIN_UNIQUE_ANSWER_RATIO = 0.70

def norm(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()

def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"Fichier requis absent : {path}")
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, raw in enumerate(handle, 1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path.name}:{line_number}: JSON invalide: {exc}") from exc
            messages = item.get("messages") if isinstance(item, dict) else None
            if not isinstance(messages, list) or len(messages) < 2:
                raise ValueError(f"{path.name}:{line_number}: messages absent ou trop court")
            previous = None
            for msg in messages:
                if not isinstance(msg, dict):
                    raise ValueError(f"{path.name}:{line_number}: message non objet")
                role, content = msg.get("role"), msg.get("content")
                if role not in {"user", "assistant"} or role == previous:
                    raise ValueError(f"{path.name}:{line_number}: rôles invalides ou non alternés")
                if not isinstance(content, str) or not content.strip():
                    raise ValueError(f"{path.name}:{line_number}: contenu vide")
                previous = role
            if messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                raise ValueError(f"{path.name}:{line_number}: début/fin de conversation invalide")
            rows.append(item)
    return rows

def validate_quality(data_dir: Path = DATA_DIR) -> dict:
    train = read_jsonl(data_dir / "train.jsonl")
    evaluation = read_jsonl(data_dir / "eval.jsonl")
    if len(train) < MIN_TRAIN_EXAMPLES:
        raise ValueError(f"Train insuffisant : {len(train)}/{MIN_TRAIN_EXAMPLES}")
    if len(evaluation) < MIN_EVAL_EXAMPLES:
        raise ValueError(f"Eval insuffisant : {len(evaluation)}/{MIN_EVAL_EXAMPLES}")

    def prompts(rows):
        return {norm("\n".join(m["content"] for m in row["messages"] if m["role"] == "user")) for row in rows}
    def answers(rows):
        return [norm("\n".join(m["content"] for m in row["messages"] if m["role"] == "assistant")) for row in rows]

    train_prompts, eval_prompts = prompts(train), prompts(evaluation)
    if train_prompts & eval_prompts:
        raise ValueError(f"Fuite train/eval détectée : {len(train_prompts & eval_prompts)} prompts communs")
    answer_counts = Counter(answers(train))
    unique_answers = len(answer_counts)
    ratio = unique_answers / len(train)
    result = {
        "train_examples": len(train),
        "eval_examples": len(evaluation),
        "unique_train_prompts": len(train_prompts),
        "unique_eval_prompts": len(eval_prompts),
        "unique_assistant_answers": unique_answers,
        "unique_assistant_ratio": round(ratio, 4),
        "repeated_answer_excess": sum(n - 1 for n in answer_counts.values() if n > 1),
        "train_eval_prompt_overlap": 0,
        "minimum_train_examples": MIN_TRAIN_EXAMPLES,
        "minimum_eval_examples": MIN_EVAL_EXAMPLES,
        "minimum_unique_answer_ratio": MIN_UNIQUE_ANSWER_RATIO,
        "passed": ratio >= MIN_UNIQUE_ANSWER_RATIO,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed"]:
        raise ValueError(f"Diversité exacte des réponses insuffisante : {ratio:.1%}")
    return result

if __name__ == "__main__":
    validate_quality()
