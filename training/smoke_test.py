"""Mini-cycle d'entraînement GPU (quelques pas) exécuté AVANT la session longue.

Vérifie sur le vrai matériel : chargement 4 bits NF4, configuration LoRA, gradient checkpointing,
accumulation, évaluation, sauvegarde d'un checkpoint puis rechargement de l'adaptateur.
Si l'une de ces étapes échoue, le kernel s'arrête avant de consommer les 3 heures d'entraînement.
"""
from __future__ import annotations
import gc, inspect, json, os, shutil
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, PeftModel, get_peft_model, prepare_model_for_kbit_training
from transformers import (
    AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig,
    DataCollatorForLanguageModeling, Trainer, TrainingArguments,
)

from check_dataset_quality import read_jsonl
from pipeline_checks import PipelineError, log_event

DATA_DIR = Path(os.environ["CODEMASTER_DATA_DIR"])
WORK_DIR = Path(os.getenv("CODEMASTER_SMOKE_DIR", "/kaggle/working/smoke"))
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")


def main() -> None:
    if not torch.cuda.is_available():
        raise PipelineError("Test de fumée : aucun GPU CUDA.")
    shutil.rmtree(WORK_DIR, ignore_errors=True)
    WORK_DIR.mkdir(parents=True)
    tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, use_fast=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                               bnb_4bit_compute_dtype=torch.float16, bnb_4bit_use_double_quant=True)
    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, quantization_config=quant, device_map="auto", torch_dtype=torch.float16)
    model.config.use_cache = False
    model = prepare_model_for_kbit_training(model, use_gradient_checkpointing=True)
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, bias="none",
                                             task_type="CAUSAL_LM", target_modules=["q_proj", "k_proj", "v_proj", "o_proj"]))
    rows = read_jsonl(DATA_DIR / "train.jsonl")[:32]
    evals = read_jsonl(DATA_DIR / "eval.jsonl")[:8]

    def prep(items):
        ds = Dataset.from_list([{"text": tokenizer.apply_chat_template(r["messages"], tokenize=False)} for r in items])
        return ds.map(lambda b: tokenizer(b["text"], truncation=True, max_length=1024), batched=True, remove_columns=["text"])

    eval_key = "eval_strategy" if "eval_strategy" in inspect.signature(TrainingArguments.__init__).parameters else "evaluation_strategy"
    args = TrainingArguments(
        output_dir=str(WORK_DIR / "out"), per_device_train_batch_size=1, per_device_eval_batch_size=2,
        gradient_accumulation_steps=2, max_steps=4, learning_rate=2e-4, logging_steps=1,
        save_strategy="steps", save_steps=2, eval_steps=2, fp16=True, gradient_checkpointing=True,
        gradient_checkpointing_kwargs={"use_reentrant": False}, optim="paged_adamw_8bit",
        report_to="none", remove_unused_columns=False, **{eval_key: "steps"},
    )
    trainer = Trainer(model=model, args=args, train_dataset=prep(rows), eval_dataset=prep(evals),
                      data_collator=DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=False))
    trainer.train()
    checkpoints = sorted((WORK_DIR / "out").glob("checkpoint-*"))
    if not checkpoints:
        raise PipelineError("Test de fumée : aucun checkpoint écrit.")
    losses = [h["loss"] for h in trainer.state.log_history if "loss" in h]
    if not losses or any(x != x for x in losses):  # NaN
        raise PipelineError(f"Test de fumée : loss invalide {losses}")
    adapter = WORK_DIR / "adapter"
    model.save_pretrained(adapter)
    if not (adapter / "adapter_model.safetensors").is_file():
        raise PipelineError("Test de fumée : adaptateur non sauvegardé.")
    peak = torch.cuda.max_memory_allocated() / 1024**3

    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()
    base = AutoModelForCausalLM.from_pretrained(BASE_MODEL, quantization_config=quant, device_map="auto", torch_dtype=torch.float16)
    reloaded = PeftModel.from_pretrained(base, adapter)
    batch = tokenizer("Bonjour", return_tensors="pt").to(reloaded.device)
    out = reloaded.generate(**batch, max_new_tokens=8)
    if out.shape[-1] <= batch["input_ids"].shape[-1]:
        raise PipelineError("Test de fumée : l'adaptateur rechargé ne génère rien.")
    log_event("smoke_test_ok", losses=losses, checkpoints=len(checkpoints), peak_gpu_gb=round(peak, 2))
    del reloaded, base
    gc.collect()
    torch.cuda.empty_cache()
    shutil.rmtree(WORK_DIR, ignore_errors=True)  # ne pas polluer les artefacts finaux


if __name__ == "__main__":
    main()
