"""Évaluation après entraînement : modèle de base vs modèle fusionné.

Mesure la loss/perplexité sur les données d'évaluation réservées, génère des réponses sur des
consignes fixes (français, programmation, cybersécurité défensive) et calcule un indicateur de
répétition. Une baisse de loss n'est PAS présentée comme preuve de compétence : le rapport contient
les réponses brutes pour relecture humaine.
"""
from __future__ import annotations
import gc, json, math, os
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from check_dataset_quality import read_jsonl
from pipeline_checks import log_event, write_json_atomic

DATA_DIR = Path(os.environ["CODEMASTER_DATA_DIR"])
MERGED_DIR = Path(os.environ["CODEMASTER_MERGED_DIR"])
REPORT = Path(os.getenv("CODEMASTER_EVAL_REPORT", "/kaggle/working/evaluation_report.json"))
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
EVAL_EXAMPLES = int(os.getenv("CODEMASTER_EVAL_EXAMPLES", "100"))
PROMPTS = {
    "francais": "Explique en trois phrases simples ce qu'est une adresse IP.",
    "programmation": "Écris une fonction Python qui renvoie les nombres pairs d'une liste, avec un exemple d'appel.",
    "cybersecurite_defensive": "Comment vérifier qu'une application Android ne stocke pas de mot de passe en clair ? Donne une démarche défensive.",
    "outils": "À quoi sert la commande `adb devices` et que signifie le statut « unauthorized » ?",
}


def repetition_score(text: str) -> float:
    words = text.split()
    if len(words) < 8:
        return 0.0
    grams = list(zip(words, words[1:], words[2:]))
    return round(1 - len(set(grams)) / len(grams), 4)  # 0 = aucune répétition de trigrammes


def eval_loss(model, tokenizer, rows) -> float:
    total, count = 0.0, 0
    model.eval()
    for row in rows:
        text = tokenizer.apply_chat_template(row["messages"], tokenize=False)
        enc = tokenizer(text, return_tensors="pt", truncation=True, max_length=1024).to(model.device)
        with torch.no_grad():
            loss = model(**enc, labels=enc["input_ids"]).loss.item()
        tokens = enc["input_ids"].shape[-1] - 1
        total += loss * tokens
        count += tokens
    return total / max(count, 1)


def generate(model, tokenizer, prompt: str) -> str:
    text = tokenizer.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
    enc = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=220, do_sample=False, repetition_penalty=1.0)
    return tokenizer.decode(out[0][enc["input_ids"].shape[-1]:], skip_special_tokens=True)


def run(path, label, rows):
    tokenizer = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.float16, device_map="auto")
    loss = eval_loss(model, tokenizer, rows)
    answers = {k: generate(model, tokenizer, p) for k, p in PROMPTS.items()}
    result = {
        "model": label, "eval_loss": round(loss, 4), "perplexity": round(math.exp(min(loss, 20)), 4),
        "answers": answers, "repetition": {k: repetition_score(v) for k, v in answers.items()},
        "empty_answers": [k for k, v in answers.items() if not v.strip()],
    }
    del model
    gc.collect()
    torch.cuda.empty_cache()
    return result


def main() -> None:
    rows = read_jsonl(DATA_DIR / "eval.jsonl")[:EVAL_EXAMPLES]
    base, tuned = run(BASE_MODEL, "base", rows), run(str(MERGED_DIR), "merged", rows)
    report = {
        "eval_examples_used": len(rows), "base": base, "merged": tuned,
        "eval_loss_delta": round(tuned["eval_loss"] - base["eval_loss"], 4),
        "regression_flags": [k for k in PROMPTS if tuned["repetition"][k] > max(0.3, base["repetition"][k] + 0.2)]
                            + [f"vide:{k}" for k in tuned["empty_answers"]],
        "note": "Une baisse de loss ne prouve pas la compétence : relire les réponses brutes ci-dessus.",
    }
    write_json_atomic(REPORT, report)
    log_event("evaluation_done", eval_loss_base=base["eval_loss"], eval_loss_merged=tuned["eval_loss"],
              flags=report["regression_flags"])


if __name__ == "__main__":
    main()
