from __future__ import annotations
import json, os, time
from pathlib import Path
import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
    Trainer, TrainerCallback, TrainingArguments,
)
from check_dataset_quality import validate_quality, read_jsonl

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("CODEMASTER_DATA_DIR", str(ROOT / "data" / "pilot")))
OUTPUT_DIR = Path(os.getenv("CODEMASTER_OUTPUT_DIR", str(ROOT / "outputs" / "codemaster-lora")))
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
MAX_LENGTH = min(1024, max(256, int(os.getenv("CODEMASTER_MAX_LENGTH", "1024"))))
MAX_RUNTIME_SECONDS = min(18000, max(60, int(os.getenv("CODEMASTER_MAX_TRAINING_SECONDS", "18000"))))
# Interrupteur du correctif « perte uniquement sur les réponses de l'assistant ». Désactivé par défaut :
# l'activer change la valeur de eval_loss (non comparable au champion actuel) et la dynamique d'un
# entraînement déjà commencé. Voir training/README.md avant de passer CODEMASTER_ASSISTANT_ONLY_LOSS=1.
ASSISTANT_ONLY_LOSS = os.getenv("CODEMASTER_ASSISTANT_ONLY_LOSS", "0") == "1"
CYBER_SYSTEM_PROMPT = (
    "Tu es CodeMaster Cyber, un assistant spécialisé en cybersécurité défensive, "
    "audit autorisé, réponse à incident, sécurité réseau, systèmes, cloud, "
    "développement sécurisé, analyse de vulnérabilités et laboratoires pédagogiques. "
    "Réponds en français clair par défaut, ou dans la langue demandée. "
    "Avant toute opération sensible, vérifie le périmètre et l'autorisation. "
    "Privilégie les explications, la détection, la prévention, le durcissement, "
    "la remédiation et les exercices isolés. Ne fournis pas d'aide opérationnelle "
    "pour voler des identifiants, déployer un malware, exfiltrer des données, "
    "contourner un accès réel ou compromettre une cible sans autorisation. "
    "Propose une alternative défensive et explique les risques. "
    "N'invente jamais un scan, un test, une commande exécutée ou un résultat."
)


def build_example(tokenizer, messages, max_length: int = MAX_LENGTH, system_prompt: str = CYBER_SYSTEM_PROMPT):
    """Tokenise une conversation et ne calcule la perte QUE sur les réponses de l'assistant."""
    full_messages = [{"role": "system", "content": system_prompt}, *messages]
    text = tokenizer.apply_chat_template(full_messages, tokenize=False, add_generation_prompt=False)
    encoded = tokenizer(text, truncation=True, max_length=max_length, padding=False)
    input_ids = list(encoded["input_ids"])
    labels = [-100] * len(input_ids)
    for index, message in enumerate(full_messages):
        if message.get("role") != "assistant":
            continue
        start_text = tokenizer.apply_chat_template(full_messages[:index], tokenize=False, add_generation_prompt=True)
        end_text = tokenizer.apply_chat_template(full_messages[:index + 1], tokenize=False, add_generation_prompt=False)
        start = len(tokenizer(start_text, add_special_tokens=False)["input_ids"])
        end = len(tokenizer(end_text, add_special_tokens=False)["input_ids"])
        for position in range(start, min(end, len(labels))):
            labels[position] = input_ids[position]
    return {"input_ids": input_ids, "attention_mask": list(encoded["attention_mask"]), "labels": labels}


class CausalLMCollator:
    def __init__(self, tokenizer):
        self.tokenizer = tokenizer

    def __call__(self, features):
        if features and "labels" in features[0]:
            # Mode « réponses de l'assistant seulement » : étiquettes déjà calculées, remplissage à -100.
            labels = [list(feature["labels"]) for feature in features]
            inputs = [{key: value for key, value in feature.items() if key != "labels"} for feature in features]
            batch = self.tokenizer.pad(inputs, padding=True, return_tensors="pt")
            width = batch["input_ids"].shape[1]
            batch["labels"] = torch.tensor([row + [-100] * (width - len(row)) for row in labels], dtype=torch.long)
            return batch
        batch = self.tokenizer.pad(features, padding=True, return_tensors="pt")
        labels = batch["input_ids"].clone()
        labels[batch["attention_mask"] == 0] = -100
        batch["labels"] = labels
        return batch


class TrainingTimeLimitCallback(TrainerCallback):
    def __init__(self, max_seconds: int):
        self.max_seconds = max_seconds
        self.started_at = 0.0
    def on_train_begin(self, args, state, control, **kwargs):
        self.started_at = time.monotonic()
        return control
    def on_step_end(self, args, state, control, **kwargs):
        if self.started_at and time.monotonic() - self.started_at >= self.max_seconds:
            control.should_save = True
            control.should_training_stop = True
        return control

def load_rows():
    quality = validate_quality(DATA_DIR)
    train = read_jsonl(DATA_DIR / "train.jsonl")
    evaluation = read_jsonl(DATA_DIR / "eval.jsonl")
    return train, evaluation, quality

def main() -> None:
    rows, eval_rows, quality = load_rows()
    print(json.dumps({"quality": quality, "base_model": BASE_MODEL, "assistant_only_loss": ASSISTANT_ONLY_LOSS}, ensure_ascii=False))
    if not torch.cuda.is_available():
        raise RuntimeError("Aucun GPU CUDA détecté. Lance l'entraînement sur Kaggle, pas sur le PC Windows 4 Go.")
    print(f"GPU : {torch.cuda.get_device_name(0)}")

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    quantization = BitsAndBytesConfig(
        load_in_4bit=True, bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL, quantization_config=quantization, device_map="auto", torch_dtype=torch.float16,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = get_peft_model(model, LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM", target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    ))
    model.print_trainable_parameters()

    if ASSISTANT_ONLY_LOSS:
        def tokenize_rows(source_rows, name):
            examples = [build_example(tokenizer, row["messages"]) for row in source_rows]
            usable = [example for example in examples if any(label != -100 for label in example["labels"])]
            print(f"{name} : {len(usable)} exemples utilisables, {len(examples) - len(usable)} écartés (réponse tronquée ou absente)")
            if not usable:
                raise RuntimeError(f"Aucun exemple {name} exploitable après tokenisation.")
            return Dataset.from_list(usable)
        train_tokenized = tokenize_rows(rows, "train")
        eval_tokenized = tokenize_rows(eval_rows, "eval")
    else:
        def format_rows(rows):
            return Dataset.from_list([
                {"text": tokenizer.apply_chat_template(
                    [{"role": "system", "content": CYBER_SYSTEM_PROMPT}, *row["messages"]],
                    tokenize=False, add_generation_prompt=False
                )}
                for row in rows
            ])
        train_dataset, eval_dataset = format_rows(rows), format_rows(eval_rows)

        def tokenize_batch(batch):
            return tokenizer(batch["text"], truncation=True, max_length=MAX_LENGTH, padding=False)

        train_tokenized = train_dataset.map(tokenize_batch, batched=True, remove_columns=train_dataset.column_names)
        eval_tokenized = eval_dataset.map(tokenize_batch, batched=True, remove_columns=eval_dataset.column_names)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    checkpoints = []
    for candidate in OUTPUT_DIR.glob("checkpoint-*"):
        try:
            step = int(candidate.name.rsplit("-", 1)[1])
        except ValueError:
            continue
        if (candidate / "trainer_state.json").is_file() and (candidate / "optimizer.pt").is_file():
            checkpoints.append((step, candidate))
    resume_checkpoint = max(checkpoints, key=lambda item: item[0])[1] if checkpoints else None
    if resume_checkpoint:
        print(f"Reprise exacte de l'entraînement depuis {resume_checkpoint} (étape {max(checkpoints)[0]}).")
    else:
        print("Aucun checkpoint complet : démarrage d'un nouvel entraînement.")
    args = TrainingArguments(
        output_dir=str(OUTPUT_DIR), per_device_train_batch_size=1,
        per_device_eval_batch_size=1, gradient_accumulation_steps=8,
        num_train_epochs=5, learning_rate=2e-4, warmup_ratio=0.03,
        logging_steps=10, save_strategy="steps", save_steps=50, save_total_limit=3,
        eval_strategy="steps", eval_steps=50, load_best_model_at_end=False,
        fp16=True, gradient_checkpointing=True, optim="paged_adamw_8bit",
        report_to="none", remove_unused_columns=False,
    )
    trainer = Trainer(
        model=model, args=args, train_dataset=train_tokenized, eval_dataset=eval_tokenized,
        data_collator=CausalLMCollator(tokenizer),
        callbacks=[TrainingTimeLimitCallback(MAX_RUNTIME_SECONDS)],
    )
    print(f"Durée maximale : {MAX_RUNTIME_SECONDS // 60} minutes")
    trainer.train(resume_from_checkpoint=str(resume_checkpoint) if resume_checkpoint else None)
    final_eval_metrics = trainer.evaluate()
    if not isinstance(final_eval_metrics.get("eval_loss"), (int, float)):
        raise RuntimeError("L'évaluation finale n'a pas produit de eval_loss numérique.")
    trainer._save_checkpoint(trainer.model, trial=None)
    trainer.save_state()
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    (OUTPUT_DIR / "training_metrics.json").write_text(
        json.dumps(trainer.state.log_history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (OUTPUT_DIR / "pilot_dataset_manifest.json").write_text(
        (DATA_DIR / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    training_complete = trainer.state.global_step >= trainer.state.max_steps
    (OUTPUT_DIR / "training_state.json").write_text(
        json.dumps({
            "global_step": trainer.state.global_step,
            "max_steps": trainer.state.max_steps,
            "epoch": trainer.state.epoch,
            "num_train_epochs": args.num_train_epochs,
            "training_complete": training_complete,
            "final_eval_loss": final_eval_metrics.get("eval_loss"),
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if not (OUTPUT_DIR / "adapter_config.json").is_file():
        raise RuntimeError("La configuration de l'adaptateur LoRA est absente après sauvegarde.")
    if not list(OUTPUT_DIR.glob("adapter_model.*")):
        raise RuntimeError("Les poids de l'adaptateur LoRA sont absents après sauvegarde.")
    print(f"Adaptateur enregistré et vérifié dans : {OUTPUT_DIR}")

if __name__ == "__main__":
    main()
