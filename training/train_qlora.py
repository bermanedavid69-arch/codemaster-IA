from __future__ import annotations
import inspect, json, math, os, time
from datetime import datetime, timezone
from pathlib import Path
import torch
from datasets import Dataset
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
    DataCollatorForLanguageModeling, Trainer, TrainerCallback, TrainingArguments,
)
from transformers.trainer_utils import get_last_checkpoint
from check_dataset_quality import validate_quality, read_jsonl
from pipeline_checks import (
    CheckpointSaveError, check_loaded_counts, ensure_free_space, log_event, safe_save, write_json_atomic,
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("CODEMASTER_DATA_DIR", str(ROOT / "data" / "pilot")))
OUTPUT_DIR = Path(os.getenv("CODEMASTER_OUTPUT_DIR", str(ROOT / "outputs" / "codemaster-lora")))
RESULT_FILE = Path(os.getenv("CODEMASTER_RESULT_FILE", str(OUTPUT_DIR.parent / "training_result.json")))
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
MAX_LENGTH = 1024
MAX_RUNTIME_SECONDS = min(10800, max(60, int(os.getenv("CODEMASTER_MAX_TRAINING_SECONDS", "10800"))))


class TrainingTimeLimitCallback(TrainerCallback):
    def __init__(self, max_seconds: int):
        self.max_seconds = max_seconds
        self.started_at = 0.0
        self.stopped_by_time_limit = False

    def on_train_begin(self, args, state, control, **kwargs):
        self.started_at = time.monotonic()
        return control

    def on_step_end(self, args, state, control, **kwargs):
        if self.started_at and time.monotonic() - self.started_at >= self.max_seconds:
            self.stopped_by_time_limit = True
            control.should_save = True
            control.should_training_stop = True
        return control


class MonitorCallback(TrainerCallback):
    """Suivi de la loss, de la perplexité, de la mémoire GPU et du temps (fichier JSONL récupérable)."""

    def __init__(self, path: Path):
        self.path = path
        self.started = time.monotonic()
        self.first_loss = None
        self.last_loss = None
        self.last_eval_loss = None
        self.last_perplexity = None

    def on_log(self, args, state, control, logs=None, **kwargs):
        logs = logs or {}
        record = {
            "step": state.global_step, "epoch": state.epoch,
            "elapsed_s": round(time.monotonic() - self.started, 1),
            "gpu_allocated_gb": round(torch.cuda.memory_allocated() / 1024**3, 2),
            "gpu_peak_gb": round(torch.cuda.max_memory_allocated() / 1024**3, 2),
        }
        if "loss" in logs:
            record["loss"] = logs["loss"]
            self.first_loss = logs["loss"] if self.first_loss is None else self.first_loss
            self.last_loss = logs["loss"]
        if "eval_loss" in logs:
            record["eval_loss"] = logs["eval_loss"]
            self.last_eval_loss = logs["eval_loss"]
            self.last_perplexity = round(math.exp(min(logs["eval_loss"], 20)), 4)
            record["eval_perplexity"] = self.last_perplexity
        try:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
        except OSError as exc:  # le suivi ne doit jamais interrompre l'entraînement
            print(f"Suivi non écrit : {exc}", flush=True)
        if "loss" in logs or "eval_loss" in logs:
            print(json.dumps(record), flush=True)
        return control


def load_rows():
    quality = validate_quality(DATA_DIR)
    train = read_jsonl(DATA_DIR / "train.jsonl")
    evaluation = read_jsonl(DATA_DIR / "eval.jsonl")
    manifest = DATA_DIR / "manifest.json"
    if manifest.is_file():
        check_loaded_counts(manifest, len(train), len(evaluation))
    else:
        raise FileNotFoundError(f"manifest.json absent de {DATA_DIR} : impossible de confirmer le dataset chargé.")
    return train, evaluation, quality


def evaluation_argument_name() -> str:
    """transformers ≥ 4.46 attend `eval_strategy` ; les anciennes versions `evaluation_strategy`."""
    params = inspect.signature(TrainingArguments.__init__).parameters
    return "eval_strategy" if "eval_strategy" in params else "evaluation_strategy"


def write_result(payload: dict) -> None:
    safe_save(lambda: write_json_atomic(RESULT_FILE, payload), "le résultat d'entraînement", RESULT_FILE)


def main() -> None:
    rows, eval_rows, quality = load_rows()
    print(json.dumps({"quality": quality, "base_model": BASE_MODEL}, ensure_ascii=False))
    if not torch.cuda.is_available():
        raise RuntimeError("Aucun GPU CUDA détecté. Lance l'entraînement sur Kaggle, pas sur le PC Windows 4 Go.")
    print(f"GPU : {torch.cuda.get_device_name(0)}")
    ensure_free_space(OUTPUT_DIR, 6)

    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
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
    log_event("model_loaded", base_model=BASE_MODEL, gpu_allocated_gb=round(torch.cuda.memory_allocated() / 1024**3, 2))

    def format_rows(rows):
        return Dataset.from_list([
            {"text": tokenizer.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=False)}
            for row in rows
        ])
    train_dataset, eval_dataset = format_rows(rows), format_rows(eval_rows)

    def tokenize_batch(batch):
        # Pas de padding ici : le collateur complète chaque lot à la longueur utile (bien plus rapide
        # que de remplir chaque exemple jusqu'à 1024 tokens).
        return tokenizer(batch["text"], truncation=True, max_length=MAX_LENGTH)

    train_tokenized = train_dataset.map(tokenize_batch, batched=True, remove_columns=train_dataset.column_names)
    eval_tokenized = eval_dataset.map(tokenize_batch, batched=True, remove_columns=eval_dataset.column_names)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    args = TrainingArguments(
        output_dir=str(OUTPUT_DIR), per_device_train_batch_size=1,
        per_device_eval_batch_size=2, gradient_accumulation_steps=8,
        num_train_epochs=2, learning_rate=2e-4, warmup_ratio=0.03,
        logging_steps=5, save_strategy="steps", save_steps=25, save_total_limit=3,
        eval_steps=25, load_best_model_at_end=True,
        metric_for_best_model="eval_loss", greater_is_better=False,
        fp16=True, gradient_checkpointing=True, optim="paged_adamw_8bit",
        report_to="none", remove_unused_columns=False,
        gradient_checkpointing_kwargs={"use_reentrant": False},
        **{evaluation_argument_name(): "steps"},
    )
    time_limit = TrainingTimeLimitCallback(MAX_RUNTIME_SECONDS)
    monitor = MonitorCallback(RESULT_FILE.parent / "training_progress.jsonl")
    started_at = datetime.now(timezone.utc)
    trainer = Trainer(
        model=model, args=args, train_dataset=train_tokenized, eval_dataset=eval_tokenized,
        data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False),
        callbacks=[time_limit, monitor],
    )
    resume = get_last_checkpoint(str(OUTPUT_DIR)) if OUTPUT_DIR.is_dir() else None
    if resume:
        log_event("resume_from_checkpoint", checkpoint=resume)
    print(f"Durée maximale : {MAX_RUNTIME_SECONDS // 60} minutes")

    interrupted = False
    try:
        trainer.train(resume_from_checkpoint=resume)
    except KeyboardInterrupt:
        interrupted = True
        log_event("training_interrupted", global_step=trainer.state.global_step)
    except OSError as exc:
        raise CheckpointSaveError(f"Erreur d'écriture pendant l'entraînement (checkpoint ?) : {exc}") from exc

    result = {
        "interrupted": interrupted,
        "stopped_by_time_limit": time_limit.stopped_by_time_limit,
        "global_step": int(trainer.state.global_step),
        "max_steps": int(trainer.state.max_steps),
        "epoch": trainer.state.epoch,
        "best_metric": trainer.state.best_metric,
        "train_examples": len(rows), "eval_examples": len(eval_rows),
        "peak_gpu_memory_gb": round(torch.cuda.max_memory_allocated() / 1024**3, 2),
        "gpu_name": torch.cuda.get_device_name(0),
        "started_at": started_at.isoformat(timespec="seconds"),
        "ended_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "duration_seconds": round((datetime.now(timezone.utc) - started_at).total_seconds(), 1),
        "initial_loss": monitor.first_loss, "final_loss": monitor.last_loss,
        "last_eval_loss": monitor.last_eval_loss, "last_eval_perplexity": monitor.last_perplexity,
        "checkpoints_on_disk": len(list(OUTPUT_DIR.glob("checkpoint-*"))),
    }
    # Sauvegarde de l'adaptateur même en cas d'interruption : ce qui a été appris n'est pas perdu.
    if result["global_step"] > 0:
        safe_save(trainer.save_state, "l'état du trainer", OUTPUT_DIR)
        safe_save(lambda: model.save_pretrained(OUTPUT_DIR), "l'adaptateur LoRA", OUTPUT_DIR)
        safe_save(lambda: tokenizer.save_pretrained(OUTPUT_DIR), "le tokenizer", OUTPUT_DIR)
        safe_save(lambda: write_json_atomic(OUTPUT_DIR / "training_metrics.json", trainer.state.log_history),
                  "les métriques d'entraînement", OUTPUT_DIR)
        safe_save(lambda: (OUTPUT_DIR / "pilot_dataset_manifest.json").write_text(
            (DATA_DIR / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8"),
            "le manifeste du dataset", OUTPUT_DIR)
    write_result(result)
    log_event("training_finished", **result)
    if interrupted:
        raise KeyboardInterrupt("Entraînement interrompu (adaptateur partiel sauvegardé)")
    print(f"Adaptateur enregistré dans : {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
