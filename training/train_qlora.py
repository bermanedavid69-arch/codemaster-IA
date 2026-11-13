from __future__ import annotations

import json
import os
import time
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    DataCollatorForLanguageModeling,
    Trainer,
    TrainerCallback,
    TrainingArguments,
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
TRAIN_FILES = [DATA_DIR / "train_1000.jsonl", DATA_DIR / "cybersecurity.jsonl", DATA_DIR / "cybersecurity_cases.jsonl"]
OUTPUT_DIR = Path(os.getenv("CODEMASTER_OUTPUT_DIR", str(ROOT / "outputs" / "codemaster-lora")))
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "mylesgoose/Llama-3.2-1B-Instruct-abliterated")
MAX_LENGTH = 1024
MIN_TRAIN_EXAMPLES = 1000
MAX_RUNTIME_SECONDS = min(10800, max(60, int(os.getenv("CODEMASTER_MAX_TRAINING_SECONDS", "10800"))))


class TrainingTimeLimitCallback(TrainerCallback):
    def __init__(self, max_seconds: int) -> None:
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


def find_latest_checkpoint() -> str | None:
    checkpoints = []
    for path in OUTPUT_DIR.glob("checkpoint-*"):
        try:
            step = int(path.name.rsplit("-", 1)[1])
            checkpoints.append((step, path))
        except (ValueError, IndexError):
            continue
    return str(max(checkpoints, key=lambda item: item[0])[1]) if checkpoints else None


def load_conversations() -> list[dict]:
    from check_dataset_quality import validate_quality
    validate_quality(DATA_DIR)
    rows = []
    for train_file in TRAIN_FILES:
        if not train_file.exists():
            raise FileNotFoundError(f"Fichier d'entraînement introuvable : {train_file}")
        with train_file.open("r", encoding="utf-8") as handle:
            for line_number, raw in enumerate(handle, start=1):
                if not raw.strip():
                    continue
                item = json.loads(raw)
                messages = item["messages"]
                if not messages or messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
                    raise ValueError(f"Conversation invalide dans {train_file.name}, ligne {line_number}")
                rows.append({"messages": messages})
    if len(rows) < MIN_TRAIN_EXAMPLES:
        raise ValueError(
            f"Corpus trop petit : {len(rows)} conversations. Ajoute au moins "
            f"{MIN_TRAIN_EXAMPLES} conversations relues avant tout entraînement."
        )
    return rows


def main() -> None:
    rows = load_conversations()
    print(f"Conversations validées : {len(rows)}")
    if not torch.cuda.is_available():
        raise RuntimeError(
            "Aucun GPU CUDA détecté. L'entraînement QLoRA n'est pas prévu sur ce PC "
            "Windows avec 4 Go de RAM. Lance ce script dans un environnement GPU distant."
        )
    print(f"GPU : {torch.cuda.get_device_name(0)}")
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    quantization = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    model = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL, quantization_config=quantization, device_map="auto", torch_dtype=torch.float16,
    )
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    lora = LoraConfig(
        r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
        task_type="CAUSAL_LM", target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    )
    model = get_peft_model(model, lora)
    model.print_trainable_parameters()

    def format_example(example: dict) -> dict:
        text = tokenizer.apply_chat_template(example["messages"], tokenize=False, add_generation_prompt=False)
        return {"text": text}

    dataset = Dataset.from_list(rows).map(format_example)

    def tokenize_batch(batch: dict) -> dict:
        return tokenizer(batch["text"], truncation=True, max_length=MAX_LENGTH, padding="max_length")

    tokenized = dataset.map(tokenize_batch, batched=True, remove_columns=dataset.column_names)
    args = TrainingArguments(
        output_dir=str(OUTPUT_DIR), per_device_train_batch_size=1, gradient_accumulation_steps=8,
        num_train_epochs=2, learning_rate=2e-4, warmup_ratio=0.03, logging_steps=5,
        save_strategy="steps", save_steps=25, save_total_limit=3, fp16=True, gradient_checkpointing=True,
        optim="paged_adamw_8bit", report_to="none", remove_unused_columns=False,
    )
    trainer = Trainer(
        model=model, args=args, train_dataset=tokenized,
        data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False),
        callbacks=[TrainingTimeLimitCallback(MAX_RUNTIME_SECONDS)],
    )
    checkpoint = find_latest_checkpoint()
    print(f"Durée maximale de cette session : {MAX_RUNTIME_SECONDS // 60} minutes")
    if checkpoint:
        print(f"Reprise depuis le checkpoint : {checkpoint}")
    trainer.train(resume_from_checkpoint=checkpoint)
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print(f"Adaptateur CodeMaster enregistré dans : {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
