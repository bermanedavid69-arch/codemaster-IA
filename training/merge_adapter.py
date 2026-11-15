from __future__ import annotations

import gc
from pathlib import Path
import os

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from pipeline_checks import ArtifactValidationError, check_safetensors, ensure_free_space, log_event, safe_save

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
    adapter_weights = ADAPTER_DIR / "adapter_model.safetensors"
    if not adapter_weights.is_file():
        raise ArtifactValidationError(f"Poids de l'adaptateur absents : {adapter_weights}")
    check_safetensors(adapter_weights)
    ensure_free_space(MERGED_DIR.parent, 8)

    # L'entraînement a tourné dans le même processus : on libère la mémoire GPU avant de fusionner.
    gc.collect()
    torch.cuda.empty_cache()

    tokenizer = AutoTokenizer.from_pretrained(ADAPTER_DIR)
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    tuned = PeftModel.from_pretrained(base, ADAPTER_DIR)
    merged = tuned.merge_and_unload()
    safe_save(
        lambda: merged.save_pretrained(MERGED_DIR, safe_serialization=True, max_shard_size="2GB"),
        "le modèle fusionné", MERGED_DIR,
    )
    safe_save(lambda: tokenizer.save_pretrained(MERGED_DIR), "le tokenizer fusionné", MERGED_DIR)
    shards = sorted(MERGED_DIR.glob("*.safetensors"))
    if not shards:
        raise ArtifactValidationError(f"Aucun fichier .safetensors écrit dans {MERGED_DIR}.")
    for shard in shards:
        check_safetensors(shard)
    log_event("merge_finished", merged_dir=str(MERGED_DIR), shards=len(shards))
    print(f"Modèle fusionné enregistré dans : {MERGED_DIR}")


if __name__ == "__main__":
    main()
