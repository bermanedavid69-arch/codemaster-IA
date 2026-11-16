from __future__ import annotations

from importlib import invalidate_caches
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import subprocess
import sys


def _remove_unsupported_torchao() -> None:
    """Remove the incompatible optional torchao build before PEFT is imported."""
    try:
        installed = version("torchao")
    except PackageNotFoundError:
        return

    from packaging.version import Version
    if Version(installed) >= Version("0.16.0"):
        return

    result = subprocess.run(
        [sys.executable, "-m", "pip", "uninstall", "-y", "torchao"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    invalidate_caches()
    if result.returncode != 0:
        raise RuntimeError("Échec explicite de la désinstallation de torchao (code " + str(result.returncode) + ") : " + result.stdout[-3000:])
    try:
        remaining = version("torchao")
    except PackageNotFoundError:
        return
    raise RuntimeError(
        "PEFT ne peut pas utiliser torchao "
        + remaining
        + " (version minimale requise : 0.16.0) et sa désinstallation a échoué. "
        + result.stdout[-3000:]
    )


# This must run before importing torch or PEFT so PEFT cannot register its
# incompatible optional TorchAO LoRA dispatcher during module initialization.
_remove_unsupported_torchao()

import gc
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
    if not ADAPTER_DIR.is_dir():
        raise FileNotFoundError(f"Adaptateur absent : {ADAPTER_DIR}")
    if not (ADAPTER_DIR / "adapter_config.json").is_file():
        raise FileNotFoundError(f"Configuration LoRA absente dans : {ADAPTER_DIR}")
    if not list(ADAPTER_DIR.glob("adapter_model.*")):
        raise FileNotFoundError(f"Poids LoRA absents : {ADAPTER_DIR}")

    import json
    adapter_config = json.loads((ADAPTER_DIR / "adapter_config.json").read_text(encoding="utf-8"))
    adapter_base = adapter_config.get("base_model_name_or_path")
    if not adapter_base or adapter_base.rstrip("/") != BASE_MODEL.rstrip("/"):
        raise RuntimeError(f"Modèle de base incompatible : adaptateur={adapter_base!r}, attendu={BASE_MODEL!r}.")
    tokenizer = AutoTokenizer.from_pretrained(ADAPTER_DIR)
    if tokenizer.eos_token_id is None:
        raise RuntimeError("Le tokenizer de l’adaptateur ne fournit pas eos_token_id.")
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    tuned = PeftModel.from_pretrained(base, ADAPTER_DIR, is_trainable=False)
    merged = tuned.merge_and_unload(safe_merge=True)
    merged.save_pretrained(MERGED_DIR, safe_serialization=True, max_shard_size="2GB")
    tokenizer.save_pretrained(MERGED_DIR)
    weight_files = list(MERGED_DIR.glob("*.safetensors"))
    if not (MERGED_DIR / "config.json").is_file() or not weight_files:
        raise RuntimeError("La fusion a échoué : config.json ou poids safetensors absents.")
    del merged, tuned, base
    gc.collect()
    torch.cuda.empty_cache()

    # Reload the saved artifact and run a real forward pass. A successful save
    # alone is not enough to declare the merge valid.
    check_tokenizer = AutoTokenizer.from_pretrained(MERGED_DIR)
    check_model = AutoModelForCausalLM.from_pretrained(
        MERGED_DIR, torch_dtype=torch.float16, device_map="auto",
    )
    check_model.eval()
    prompt = check_tokenizer("CodeMaster fusion verification", return_tensors="pt")
    input_device = next(check_model.parameters()).device
    prompt = {key: value.to(input_device) for key, value in prompt.items()}
    with torch.inference_mode():
        output = check_model(**prompt)
    if not torch.isfinite(output.logits).all().item():
        raise RuntimeError("Le modèle fusionné chargé produit des logits non finis.")
    if output.logits.shape[0] != 1 or output.logits.shape[-1] < 1000:
        raise RuntimeError("La vérification d'inférence du modèle fusionné a retourné une forme invalide.")
    generated = check_model.generate(**prompt, max_new_tokens=12, do_sample=False)
    generated_text = check_tokenizer.decode(generated[0][prompt["input_ids"].shape[1]:], skip_special_tokens=True)
    print("Texte généré après rechargement :", repr(generated_text), flush=True)
    if not generated_text.strip():
        raise RuntimeError("Le modèle fusionné rechargé n’a généré aucun texte.")
    print(f"Fusion validée : poids sauvegardés, rechargés, logits finis et génération réussie dans {MERGED_DIR}", flush=True)


if __name__ == "__main__":
    main()
