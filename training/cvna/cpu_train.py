from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

from .profile import inspect_resources

SYSTEM_PROMPT = (
    "Tu es CodeMaster Cyber, assistant spécialisé en cybersécurité défensive, "
    "audit autorisé, réponse à incident, sécurité réseau, développement sécurisé "
    "et apprentissage pédagogique. Réponds clairement en français par défaut. "
    "Vérifie le périmètre et l'autorisation avant toute opération sensible. "
    "Privilégie la prévention, la détection, le durcissement et la remédiation. "
    "N'invente jamais une opération exécutée ni un résultat."
)


def read_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            item = json.loads(line)
            if not isinstance(item.get("messages"), list) or not item["messages"]:
                raise ValueError(f"{path}:{number}: champ messages absent ou vide")
            rows.append(item)
    if not rows:
        raise ValueError(f"Dataset vide : {path}")
    return rows


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="CodeMaster CPU LoRA fallback (no CUDA, no bitsandbytes).")
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model", default=os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct"))
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--epochs", type=float, default=1.0)
    parser.add_argument("--max-seconds", type=int, default=3600)
    args = parser.parse_args()

    resources = inspect_resources()
    if not resources["cpu_training_eligible"]:
        raise RuntimeError(
            "CPU fallback refusé pour éviter le swap et les checkpoints corrompus : "
            + json.dumps(resources, ensure_ascii=False)
        )

    # Configure native CPU runtimes before importing PyTorch/MKL/OpenMP.
    from .accelerator import configure_native_runtime
    native_settings = configure_native_runtime(resources)

    import torch
    from datasets import Dataset
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainerCallback, TrainingArguments

    physical_cores = max(1, int(resources["physical_cores"]))
    threads = max(1, physical_cores - 1)
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    from .core import configure_virtual_core
    virtual_core, core_report = configure_virtual_core(torch, resources)
    threads = int(core_report["selected_threads"])
    try:
        torch.set_num_interop_threads(1)
    except RuntimeError:
        pass

    use_bf16 = bool(resources["bf16_cpu"])
    train_rows = read_jsonl(args.data_dir / "train.jsonl")
    eval_rows = read_jsonl(args.data_dir / "eval.jsonl")
    args.output_dir.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(args.model, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    def encode_rows(rows: list[dict]) -> Dataset:
        texts = []
        for row in rows:
            conversation = [{"role": "system", "content": SYSTEM_PROMPT}, *row["messages"]]
            texts.append(tokenizer.apply_chat_template(
                conversation, tokenize=False, add_generation_prompt=False
            ))
        dataset = Dataset.from_dict({"text": texts})
        def tokenize(batch):
            return tokenizer(batch["text"], truncation=True, max_length=args.max_length, padding=False)
        return dataset.map(tokenize, batched=True, remove_columns=["text"])

    train_dataset = encode_rows(train_rows)
    eval_dataset = encode_rows(eval_rows)

    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.float32,
        low_cpu_mem_usage=True,
        attn_implementation="sdpa",
    )
    model.config.use_cache = False
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(
        r=8,
        lora_alpha=16,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
    ))
    model.print_trainable_parameters()
    (args.output_dir / "cvna-virtual-core-report.json").write_text(
        json.dumps(core_report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8"
    )

    class TimeLimit(TrainerCallback):
        def __init__(self):
            self.started = None
        def on_train_begin(self, args, state, control, **kwargs):
            self.started = time.monotonic()
            return control
        def on_step_end(self, args, state, control, **kwargs):
            if self.started is not None and time.monotonic() - self.started >= int(os.getenv("CODEMASTER_CPU_MAX_SECONDS", "3600")):
                control.should_save = True
                control.should_training_stop = True
            return control

    class CausalCollator:
        def __call__(self, features):
            batch = tokenizer.pad(features, padding=True, return_tensors="pt")
            labels = batch["input_ids"].clone()
            labels[batch["attention_mask"] == 0] = -100
            batch["labels"] = labels
            return batch

    training_args = TrainingArguments(
        output_dir=str(args.output_dir),
        use_cpu=True,
        bf16=use_bf16,
        fp16=False,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        gradient_accumulation_steps=16,
        num_train_epochs=args.epochs,
        learning_rate=1e-4,
        warmup_ratio=0.03,
        logging_steps=5,
        save_strategy="steps",
        save_steps=10,
        save_total_limit=3,
        eval_strategy="steps",
        eval_steps=10,
        gradient_checkpointing=True,
        optim="adamw_torch",
        dataloader_num_workers=0,
        dataloader_pin_memory=False,
        group_by_length=True,
        report_to="none",
        remove_unused_columns=False,
    )
    os.environ["CODEMASTER_CPU_MAX_SECONDS"] = str(args.max_seconds)
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
        data_collator=CausalCollator(),
        callbacks=[TimeLimit()],
    )
    checkpoints = []
    for candidate in args.output_dir.glob("checkpoint-*"):
        state_file = candidate / "trainer_state.json"
        if state_file.is_file() and (candidate / "optimizer.pt").is_file():
            try:
                step = int(json.loads(state_file.read_text(encoding="utf-8")).get("global_step", 0))
                checkpoints.append((step, candidate))
            except Exception:
                continue
    resume = max(checkpoints, key=lambda item: item[0])[1] if checkpoints else None

    started = time.monotonic()
    trainer.train(resume_from_checkpoint=str(resume) if resume else None)
    metrics = trainer.evaluate()
    trainer.save_model(str(args.output_dir))
    trainer.save_state()
    elapsed = time.monotonic() - started

    eval_loss = metrics.get("eval_loss")
    if not isinstance(eval_loss, (int, float)) or not torch.isfinite(torch.tensor(float(eval_loss))):
        raise RuntimeError("Évaluation CPU invalide : adaptateur non certifiable.")

    complete = trainer.state.global_step >= trainer.state.max_steps
    state = {
        "backend": "cvna-cpu-onednn",
        "accelerator": virtual_core.report(),
        "thread_tuning": {
            "selected_threads": core_report["selected_threads"],
            "measured_gflops": core_report["measured_gflops"],
            "tuning_ms": core_report["tuning_ms"],
        },
        "native_runtime_settings": native_settings,
        "training_complete": bool(complete),
        "global_step": trainer.state.global_step,
        "max_steps": trainer.state.max_steps,
        "epoch": trainer.state.epoch,
        "elapsed_seconds": round(elapsed, 2),
        "eval_loss": float(eval_loss),
        "bf16": use_bf16,
        "virtual_tensor_core": core_report,
        "resources": resources,
        "train_examples": len(train_rows),
        "eval_examples": len(eval_rows),
        "eval_sha256": sha256(args.data_dir / "eval.jsonl"),
        "base_model": args.model,
        "promotion_eligible": False,
        "promotion_note": "CPU pilot adapter requires controlled same-split comparison and compatibility checks before promotion.",
    }
    (args.output_dir / "cvna-cpu-training-state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(state, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
