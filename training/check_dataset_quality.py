from __future__ import annotations
import argparse, json, re, zlib
from collections import Counter
from pathlib import Path
import os

DATA_DIR = Path(os.getenv("CODEMASTER_DATA_DIR", str(Path(__file__).resolve().parent / "data" / "pilot")))
MIN_TRAIN_EXAMPLES = 500
MIN_EVAL_EXAMPLES = 50
MIN_UNIQUE_ANSWER_RATIO = 0.70
MIN_ANSWER_CHARS = 15
REPETITION_MIN_CHARS = 400
REPETITION_COMPRESSION_RATIO = 0.12
REPEATED_LINE_LIMIT = 5
REPEATED_ANSWER_GROUP = 3
TRUNCATION_ENDINGS = (",", ":", ";", "(", "-", "–", "—", "/", "\\")
EXAMPLES_PER_WARNING = 3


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


def _prompt(row: dict) -> str:
    return "\n".join(m["content"] for m in row["messages"] if m["role"] == "user")


def _answer(row: dict) -> str:
    return "\n".join(m["content"] for m in row["messages"] if m["role"] == "assistant")


def _is_repetitive(text: str) -> bool:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if lines and Counter(lines).most_common(1)[0][1] > REPEATED_LINE_LIMIT and len(lines) > REPEATED_LINE_LIMIT:
        return True
    raw = text.encode("utf-8")
    if len(raw) >= REPETITION_MIN_CHARS:
        return len(zlib.compress(raw)) / len(raw) < REPETITION_COMPRESSION_RATIO
    return False


def analyze_warnings(train: list[dict], evaluation: list[dict]) -> dict:
    """Signale les cas suspects sans jamais supprimer d'exemple.

    Retourne {"counts": {nom: n}, "examples": {nom: ["train:12", ...]}}.
    """
    found: dict[str, list[str]] = {}

    def flag(name: str, where: str) -> None:
        found.setdefault(name, []).append(where)

    for split_name, rows in (("train", train), ("eval", evaluation)):
        for index, row in enumerate(rows):
            answer = _answer(row)
            where = f"{split_name}:{index}"
            if len(answer.strip()) < MIN_ANSWER_CHARS:
                flag("reponse_tres_courte", where)
            if any(m["content"].count("```") % 2 for m in row["messages"]):
                flag("bloc_code_non_ferme_possible_troncature", where)
            if answer.rstrip().endswith(TRUNCATION_ENDINGS):
                flag("reponse_terminee_abruptement", where)
            if _is_repetitive(answer):
                flag("reponse_repetitive", where)

    answer_counts = Counter(norm(_answer(r)) for r in train)
    groups = [(a, n) for a, n in answer_counts.items() if n >= REPEATED_ANSWER_GROUP]
    for answer, n in sorted(groups, key=lambda g: -g[1])[:5]:
        flag("reponse_dupliquee_en_groupe", f"{n}x « {answer[:60]}… »")

    train_answers = set(answer_counts)
    eval_answer_hits = [i for i, r in enumerate(evaluation) if norm(_answer(r)) in train_answers]
    for index in eval_answer_hits:
        flag("reponse_eval_presente_dans_train", f"eval:{index}")

    return {
        "counts": {k: len(v) for k, v in sorted(found.items())},
        "examples": {k: v[:EXAMPLES_PER_WARNING] for k, v in sorted(found.items())},
    }


def _source_count(rows: list[dict], source_path: str) -> int:
    return sum(
        1 for r in rows
        if isinstance(r.get("metadata"), dict) and str(r["metadata"].get("source", "")).endswith(source_path)
    )


def check_protected(train: list[dict], evaluation: list[dict], protected: dict[str, int]) -> dict:
    report = {}
    for source_path, minimum in protected.items():
        in_train = _source_count(train, source_path)
        in_eval = _source_count(evaluation, source_path)
        report[source_path] = {"in_train": in_train, "in_eval": in_eval, "required_min": minimum}
        if in_train < minimum:
            raise ValueError(
                f"Exemples protégés absents du train : {source_path} → {in_train}/{minimum} "
                f"(dont {in_eval} dans l'évaluation)."
            )
        if in_eval:
            raise ValueError(f"Exemples protégés présents dans l'évaluation : {source_path} → {in_eval}.")
    return report


def validate_quality(
    data_dir: Path = DATA_DIR,
    protected: dict[str, int] | None = None,
    quiet: bool = False,
) -> dict:
    train = read_jsonl(data_dir / "train.jsonl")
    evaluation = read_jsonl(data_dir / "eval.jsonl")
    if len(train) < MIN_TRAIN_EXAMPLES:
        raise ValueError(f"Train insuffisant : {len(train)}/{MIN_TRAIN_EXAMPLES}")
    if len(evaluation) < MIN_EVAL_EXAMPLES:
        raise ValueError(f"Eval insuffisant : {len(evaluation)}/{MIN_EVAL_EXAMPLES}")

    def prompts(rows):
        return {norm(_prompt(row)) for row in rows}
    def answers(rows):
        return [norm(_answer(row)) for row in rows]

    train_prompts, eval_prompts = prompts(train), prompts(evaluation)
    if train_prompts & eval_prompts:
        raise ValueError(f"Fuite train/eval détectée : {len(train_prompts & eval_prompts)} prompts communs")
    answer_counts = Counter(answers(train))
    unique_answers = len(answer_counts)
    ratio = unique_answers / len(train)
    warnings = analyze_warnings(train, evaluation)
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
        "warnings": warnings,
        "passed": ratio >= MIN_UNIQUE_ANSWER_RATIO,
    }
    if protected:
        result["protected_examples"] = check_protected(train, evaluation, protected)
    if not quiet:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result["passed"]:
        raise ValueError(f"Diversité exacte des réponses insuffisante : {ratio:.1%}")
    return result


def render_report(result: dict) -> str:
    lines = [
        "# Rapport de qualité du dataset CodeMaster",
        "",
        f"- Exemples train : **{result['train_examples']}**",
        f"- Exemples eval : **{result['eval_examples']}**",
        f"- Prompts uniques (train / eval) : {result['unique_train_prompts']} / {result['unique_eval_prompts']}",
        f"- Réponses uniques dans le train : {result['unique_assistant_answers']} "
        f"({result['unique_assistant_ratio']:.1%}, minimum {result['minimum_unique_answer_ratio']:.0%})",
        f"- Chevauchement de prompts train/eval : **{result['train_eval_prompt_overlap']}**",
        f"- Verdict : **{'RÉUSSI' if result['passed'] else 'ÉCHEC'}**",
        "",
    ]
    protected = result.get("protected_examples")
    if protected:
        lines += ["## Exemples d'outils protégés (ADB, JADX, Python, Burp, Wireshark, SQLite)", ""]
        for path, info in protected.items():
            lines.append(f"- `{path}` : {info['in_train']} dans le train (minimum {info['required_min']}), {info['in_eval']} dans l'éval")
        lines.append(f"- Total dans le train : **{sum(i['in_train'] for i in protected.values())}**")
        lines.append("")
    warnings = result["warnings"]
    lines += ["## Cas suspects (signalés, jamais supprimés automatiquement)", ""]
    if not warnings["counts"]:
        lines.append("Aucun.")
    for name, count in warnings["counts"].items():
        sample = ", ".join(warnings["examples"][name])
        lines.append(f"- {name} : {count} (ex. {sample})")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--report", type=Path, default=None, help="Écrit un rapport Markdown lisible.")
    parser.add_argument("--require-tooling", action="store_true",
                        help="Exige les 129 exemples d'outils dans le train.")
    args = parser.parse_args()
    protected = None
    if args.require_tooling:
        from pipeline_checks import PROTECTED_MIN_COUNTS
        protected = PROTECTED_MIN_COUNTS
    result = validate_quality(args.data_dir, protected=protected)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(render_report(result), encoding="utf-8")
        print(f"Rapport écrit : {args.report}")


if __name__ == "__main__":
    main()
