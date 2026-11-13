from __future__ import annotations

from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent
BASE_MODEL = "mylesgoose/Llama-3.2-1B-Instruct-abliterated"
ADAPTER_DIR = ROOT / "outputs" / "codemaster-lora"
MERGED_DIR = ROOT / "outputs" / "codemaster-merged"


def main() -> None:
    if not torch.cuda.is_available():
        raise RuntimeError(
            "La fusion doit être exécutée sur une machine GPU distante, pas sur le PC 4 Go."
        )
    if not ADAPTER_DIR.exists():
        raise FileNotFoundError(f"Adaptateur absent : {ADAPTER_DIR}")

    tokenizer = AutoTokenizer.from_pretrained(ADAPTER_DIR)
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    tuned = PeftModel.from_pretrained(base, ADAPTER_DIR)
    merged = tuned.merge_and_unload()
    merged.save_pretrained(MERGED_DIR, safe_serialization=True, max_shard_size="2GB")
    tokenizer.save_pretrained(MERGED_DIR)
    print(f"Modèle fusionné enregistré dans : {MERGED_DIR}")


if __name__ == "__main__":
    main()
