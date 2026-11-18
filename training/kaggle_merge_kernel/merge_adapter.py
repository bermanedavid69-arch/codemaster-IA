from __future__ import annotations

from importlib import invalidate_caches
import importlib.util
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import subprocess
import sys


def _remove_unsupported_torchao() -> dict:
    """Remove TorchAO and verify distribution, import spec and loaded modules are absent."""
    loaded = sorted(name for name in sys.modules if name == "torchao" or name.startswith("torchao."))
    if loaded:
        raise RuntimeError("TorchAO est déjà chargé dans ce processus : " + ", ".join(loaded[:20])
                           + ". Utilise un interpréteur Python neuf.")
    try:
        installed = version("torchao")
    except PackageNotFoundError:
        installed = None
    output = ""
    if installed is not None:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "uninstall", "-y", "torchao"],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            check=False, timeout=180,
        )
        output = result.stdout[-3000:]
    invalidate_caches()
    try:
        remaining = version("torchao")
    except PackageNotFoundError:
        remaining = None
    try:
        spec = importlib.util.find_spec("torchao")
        if spec is not None:
            import site
            import sysconfig
            import shutil
            allowed_roots = {Path(p).resolve() for p in site.getsitepackages()}
            purelib = sysconfig.get_paths().get("purelib")
            if purelib:
                allowed_roots.add(Path(purelib).resolve())
            for location in list(spec.submodule_search_locations or []):
                package_dir = Path(location).resolve()
                if package_dir.name == "torchao" and package_dir.parent in allowed_roots:
                    shutil.rmtree(package_dir)
            invalidate_caches()
            spec = importlib.util.find_spec("torchao")
    except (ImportError, ValueError) as exc:
        raise RuntimeError(f"Vérification importlib de TorchAO impossible : {exc}") from exc
    if remaining is not None or spec is not None:
        raise RuntimeError(
            f"TorchAO reste présent après désinstallation : distribution={remaining!r}, "
            f"module={getattr(spec, 'origin', None)!r}.\n{output}"
        )
    try:
        import packaging
        from packaging.version import Version
        packaging_version = packaging.__version__
        Version("0.16.0")
    except Exception as exc:
        raise RuntimeError("packaging est absent ou inutilisable avant le chargement de PEFT.") from exc
    return {"before": installed, "after": remaining, "import_spec": None,
            "loaded_modules": loaded, "packaging": packaging_version, "verified_absent": True}

# This must run before importing torch or PEFT so PEFT cannot register its
# incompatible optional TorchAO LoRA dispatcher during module initialization.
TORCHAO_AUDIT = _remove_unsupported_torchao()

import gc
import os

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

def _assert_torchao_absent(stage: str) -> None:
    loaded = sorted(name for name in sys.modules if name == "torchao" or name.startswith("torchao."))
    if loaded:
        raise RuntimeError(f"TorchAO modules loaded at {stage}: {loaded[:20]!r}")
    try:
        dist = version("torchao")
    except PackageNotFoundError:
        dist = None
    spec = importlib.util.find_spec("torchao")
    if dist is not None or spec is not None:
        raise RuntimeError(
            f"TorchAO réapparu au stade {stage} : distribution={dist!r}, "
            f"module={getattr(spec, 'origin', None)!r}, modules={loaded[:20]!r}"
        )


_assert_torchao_absent("après import de torch/PEFT/Transformers")

ROOT = Path(__file__).resolve().parent
BASE_MODEL = os.getenv("CODEMASTER_BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
ADAPTER_DIR = Path(os.getenv("CODEMASTER_ADAPTER_DIR", str(ROOT / "outputs" / "codemaster-lora")))
MERGED_DIR = Path(os.getenv("CODEMASTER_MERGED_DIR", str(ROOT / "outputs" / "codemaster-merged")))


def main() -> None:
    if not TORCHAO_AUDIT["verified_absent"]:
        raise RuntimeError("Le contrôle de suppression TorchAO n’est pas validé.")
    if not torch.cuda.is_available():
        raise RuntimeError(
            "La fusion doit être exécutée sur une machine GPU distante, pas sur le PC 4 Go."
        )
    if not ADAPTER_DIR.is_dir():
        raise FileNotFoundError(f"Adaptateur absent : {ADAPTER_DIR}")
    if not (ADAPTER_DIR / "adapter_config.json").is_file():
        raise FileNotFoundError(f"Configuration LoRA absente dans : {ADAPTER_DIR}")
    if not list(ADAPTER_DIR.glob("adapter_model*")):
        raise FileNotFoundError(f"Poids LoRA absents : {ADAPTER_DIR}")

    from safetensors import safe_open
    import json
    adapter_config = json.loads((ADAPTER_DIR / "adapter_config.json").read_text(encoding="utf-8"))
    if str(adapter_config.get("peft_type", "")).upper() != "LORA":
        raise RuntimeError("L'adaptateur récupéré n'est pas un adaptateur LoRA.")
    adapter_base = str(adapter_config.get("base_model_name_or_path") or "").rstrip("/")
    if adapter_base and adapter_base != BASE_MODEL.rstrip("/"):
        raise RuntimeError(f"Adaptateur entraîné sur {adapter_base}, base demandée {BASE_MODEL}.")
    safe_files = list(ADAPTER_DIR.glob("adapter_model*.safetensors"))
    if not safe_files:
        raise FileNotFoundError("Poids adapter_model*.safetensors absents.")
    checked_tensors = 0
    for safe_file in safe_files:
        with safe_open(str(safe_file), framework="pt", device="cpu") as sf:
            for key in sf.keys():
                tensor = sf.get_tensor(key)
                if tensor.numel() == 0 or not torch.isfinite(tensor).all().item():
                    raise RuntimeError(f"Poids LoRA invalide : {safe_file.name}:{key}")
                checked_tensors += 1
    if checked_tensors == 0:
        raise RuntimeError("Aucun tenseur LoRA valide trouvé.")
    try:
        tokenizer = AutoTokenizer.from_pretrained(ADAPTER_DIR)
    except (OSError, ValueError):
        tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL)
    base = AutoModelForCausalLM.from_pretrained(
        BASE_MODEL,
        torch_dtype=torch.float16,
        device_map="auto",
    )
    tuned = PeftModel.from_pretrained(base, ADAPTER_DIR, is_trainable=False)
    _assert_torchao_absent("après chargement de l'adaptateur PEFT")
    merged = tuned.merge_and_unload(safe_merge=True)
    staging = MERGED_DIR.with_name(MERGED_DIR.name + ".staging")
    if staging.exists():
        import shutil
        shutil.rmtree(staging)
    merged.save_pretrained(staging, safe_serialization=True, max_shard_size="2GB")
    tokenizer.save_pretrained(staging)
    weight_files = list(staging.glob("*.safetensors"))
    if not (staging / "config.json").is_file() or not weight_files:
        raise RuntimeError("La fusion a échoué : config.json ou poids safetensors absents.")
    del merged, tuned, base
    gc.collect()
    torch.cuda.empty_cache()

    # Reload the saved artifact and run a real forward pass. A successful save
    # alone is not enough to declare the merge valid.
    check_tokenizer = AutoTokenizer.from_pretrained(staging)
    check_model = AutoModelForCausalLM.from_pretrained(
        staging, torch_dtype=torch.float16, device_map="auto",
    )
    check_model.eval()
    prompt = check_tokenizer("CodeMaster fusion verification", return_tensors="pt")
    input_device = next(check_model.parameters()).device
    prompt = {key: value.to(input_device) for key, value in prompt.items()}
    with torch.inference_mode():
        output = check_model(**prompt)
        generated = check_model.generate(**prompt, max_new_tokens=8, do_sample=False)
    if not torch.isfinite(output.logits).all().item():
        raise RuntimeError("Le modèle fusionné chargé produit des logits non finis.")
    if output.logits.shape[0] != 1 or output.logits.shape[-1] < 1000:
        raise RuntimeError("La vérification d'inférence du modèle fusionné a retourné une forme invalide.")
    generated_count = int(generated.shape[1] - prompt["input_ids"].shape[1])
    if generated_count < 1:
        raise RuntimeError("Le modèle fusionné rechargé n'a généré aucun nouveau token.")
    (staging / "merge-report.json").write_text(
        json.dumps({"status":"passed","base_model":BASE_MODEL,"adapter_tensors_checked":checked_tensors,
                    "generated_tokens":generated_count,"torchao":TORCHAO_AUDIT}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if MERGED_DIR.exists():
        import shutil
        backup = MERGED_DIR.with_name(MERGED_DIR.name + ".previous")
        if backup.exists():
            shutil.rmtree(backup)
        MERGED_DIR.rename(backup)
        try:
            staging.rename(MERGED_DIR)
        except Exception:
            if backup.exists() and not MERGED_DIR.exists():
                backup.rename(MERGED_DIR)
            raise
        shutil.rmtree(backup)
    else:
        staging.rename(MERGED_DIR)
    print(f"Fusion validée : poids sauvegardés, rechargés et forward pass réussi dans {MERGED_DIR}")


if __name__ == "__main__":
    main()
