from __future__ import annotations

from pathlib import Path
import os

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
ADAPTER_DIR = Path(os.getenv("CODEMASTER_ADAPTER_DIR", str(ROOT / "outputs" / "codemaster-lora")))
MERGED_DIR = Path(os.getenv("CODEMASTER_MERGED_DIR", str(ROOT / "outputs" / "codemaster-merged")))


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
    if not (MERGED_DIR / "config.json").is_file() or not list(MERGED_DIR.glob("*.safetensors")):
        raise RuntimeError("La fusion a échoué : config.json ou poids safetensors absents.")
    print(f"Modèle fusionné et vérifié dans : {MERGED_DIR}")


if __name__ == "__main__":
    main()
