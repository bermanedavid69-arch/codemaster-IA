#!/usr/bin/env python3
"""CodeMaster Model Forge: validate, merge LoRA, convert and verify GGUF artifacts.

This tool orchestrates upstream Hugging Face PEFT/Transformers and llama.cpp.
It does not implement a new tensor format or bypass their model compatibility rules.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable

GGUF_MAGIC = b"GGUF"
DEFAULT_BASE = "Qwen/Qwen2.5-1.5B-Instruct"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_file(path: Path, description: str) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"{description} absent ou vide : {path}")


def adapter_preflight(adapter: Path, base_model: str) -> dict:
    config_path = adapter / "adapter_config.json"
    require_file(config_path, "adapter_config.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    weights = [p for pattern in ("adapter_model.safetensors", "adapter_model.bin")
               for p in adapter.glob(pattern) if p.is_file() and p.stat().st_size > 0]
    if not weights:
        raise ValueError("Aucun poids adapter_model.safetensors ou adapter_model.bin valide.")
    configured_base = config.get("base_model_name_or_path")
    if configured_base and configured_base.rstrip("/") != base_model.rstrip("/"):
        raise ValueError(
            f"Modèle de base incompatible : adaptateur={configured_base!r}, demandé={base_model!r}"
        )
    if not config.get("peft_type"):
        raise ValueError("Le champ peft_type manque dans adapter_config.json.")
    return {
        "adapter": str(adapter.resolve()),
        "base_model": base_model,
        "peft_type": config["peft_type"],
        "weight_files": [p.name for p in weights],
        "weight_bytes": sum(p.stat().st_size for p in weights),
    }


def run_checked(command: list[str], *, cwd: Path | None = None) -> None:
    print("$ " + " ".join(command), flush=True)
    subprocess.run(command, cwd=str(cwd) if cwd else None, check=True)


def merge_adapter(adapter: Path, output: Path, base_model: str, allow_cpu: bool) -> None:
    adapter_preflight(adapter, base_model)
    try:
        import torch
        from peft import PeftModel
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError(
            "Dépendances manquantes. Installez requirements.txt dans un environnement Python propre."
        ) from exc

    if not torch.cuda.is_available() and not allow_cpu:
        raise RuntimeError(
            "Aucun GPU CUDA détecté. La fusion du modèle 1,5B est déconseillée sur un PC 4 Go. "
            "Utilisez une machine GPU ou --allow-cpu uniquement sur une machine suffisamment équipée."
        )
    output.mkdir(parents=True, exist_ok=True)
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32
    model = AutoModelForCausalLM.from_pretrained(
        base_model, torch_dtype=dtype, device_map="auto" if torch.cuda.is_available() else None,
        low_cpu_mem_usage=True,
    )
    tokenizer = AutoTokenizer.from_pretrained(base_model)
    peft_model = PeftModel.from_pretrained(model, str(adapter), is_trainable=False)
    merged = peft_model.merge_and_unload(safe_merge=True)
    merged.save_pretrained(output, safe_serialization=True, max_shard_size="2GB")
    tokenizer.save_pretrained(output)
    del merged, peft_model, model
    import gc
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    config = output / "config.json"
    weights = list(output.glob("*.safetensors")) + list(output.glob("pytorch_model*.bin"))
    require_file(config, "config.json fusionné")
    if not weights:
        raise RuntimeError("Aucun poids du modèle fusionné n'a été écrit.")
    check_tokenizer = AutoTokenizer.from_pretrained(output)
    check_model = AutoModelForCausalLM.from_pretrained(
        output, torch_dtype=dtype, device_map="auto" if torch.cuda.is_available() else None,
        low_cpu_mem_usage=True,
    )
    check_model.eval()
    sample = check_tokenizer("CodeMaster merge verification", return_tensors="pt")
    device = next(check_model.parameters()).device
    sample = {key: value.to(device) for key, value in sample.items()}
    with torch.inference_mode():
        logits = check_model(**sample).logits
    if not torch.isfinite(logits).all().item():
        raise RuntimeError("Le modèle fusionné renvoie des valeurs non finies.")
    print(f"MERGE_OK: modèle rechargé et forward pass valide ({logits.shape}).", flush=True)


def locate_llama_tools(llama_cpp: Path) -> tuple[Path, Path, Path]:
    converter = llama_cpp / "convert_hf_to_gguf.py"
    candidates = [
        llama_cpp / "build" / "bin" / "llama-quantize",
        llama_cpp / "build" / "bin" / "Release" / "llama-quantize",
    ]
    cli_candidates = [
        llama_cpp / "build" / "bin" / "llama-cli",
        llama_cpp / "build" / "bin" / "Release" / "llama-cli",
    ]
    quantizer = next((p for p in candidates if p.is_file()), None)
    cli = next((p for p in cli_candidates if p.is_file()), None)
    require_file(converter, "convert_hf_to_gguf.py")
    if quantizer is None:
        raise FileNotFoundError("llama-quantize introuvable : compilez la cible llama-quantize.")
    if cli is None:
        raise FileNotFoundError("llama-cli introuvable : compilez aussi la cible llama-cli pour le test.")
    return converter, quantizer, cli


def validate_gguf(path: Path, minimum_bytes: int = 100_000_000) -> dict:
    require_file(path, "GGUF")
    with path.open("rb") as stream:
        magic = stream.read(4)
    if magic != GGUF_MAGIC:
        raise ValueError(f"Signature GGUF incorrecte : {magic!r}")
    size = path.stat().st_size
    if size < minimum_bytes:
        raise ValueError(f"Fichier GGUF anormalement petit : {size} octets.")
    return {"file": path.name, "bytes": size, "sha256": sha256_file(path)}


def convert_model(merged: Path, output: Path, llama_cpp: Path, quant: str, keep_f16: bool) -> None:
    require_file(merged / "config.json", "config.json du modèle fusionné")
    converter, quantizer, cli = locate_llama_tools(llama_cpp)
    output.mkdir(parents=True, exist_ok=True)
    stem = "codemaster"
    f16 = output / f"{stem}-f16.gguf"
    quantized = output / f"{stem}-{quant.lower()}.gguf"
    run_checked([sys.executable, str(converter), str(merged), "--outfile", str(f16), "--outtype", "f16"])
    validate_gguf(f16)
    run_checked([str(quantizer), str(f16), str(quantized), quant])
    quant_info = validate_gguf(quantized)
    run_checked([str(cli), "-m", str(quantized), "-p", "Réponds simplement : CodeMaster est prêt.", "-n", "12", "--no-display-prompt"])
    if not keep_f16:
        f16.unlink()
    manifest = {
        "project": "CodeMaster AI",
        "base_model": DEFAULT_BASE,
        "merged_model": str(merged.resolve()),
        "gguf": quant_info,
        "quantization": quant,
        "runtime_smoke_test": "passed",
        "f16_retained": keep_f16,
    }
    (output / "codemaster-model-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("GGUF_OK: conversion, signature, SHA-256 et chargement llama.cpp validés.", flush=True)


def verify_artifacts(merged: Path, gguf: Path) -> dict:
    require_file(merged / "config.json", "config.json fusionné")
    model_weights = list(merged.glob("*.safetensors")) + list(merged.glob("pytorch_model*.bin"))
    if not model_weights:
        raise ValueError("Poids du modèle fusionné introuvables.")
    gguf_info = validate_gguf(gguf)
    return {
        "merged_config": str((merged / "config.json").resolve()),
        "merged_weight_files": [p.name for p in model_weights],
        "gguf": gguf_info,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CodeMaster Model Forge")
    sub = parser.add_subparsers(dest="command", required=True)
    pre = sub.add_parser("preflight", help="Vérifier l'adaptateur et le modèle de base")
    pre.add_argument("--adapter", type=Path, required=True)
    pre.add_argument("--base", default=DEFAULT_BASE)
    merge = sub.add_parser("merge", help="Fusionner un adaptateur LoRA")
    merge.add_argument("--adapter", type=Path, required=True)
    merge.add_argument("--output", type=Path, required=True)
    merge.add_argument("--base", default=DEFAULT_BASE)
    merge.add_argument("--allow-cpu", action="store_true")
    convert = sub.add_parser("convert", help="Convertir le modèle fusionné en GGUF")
    convert.add_argument("--merged", type=Path, required=True)
    convert.add_argument("--output", type=Path, required=True)
    convert.add_argument("--llama-cpp", type=Path, required=True)
    convert.add_argument("--quant", default="Q4_K_M", choices=["Q4_K_M", "Q5_K_M", "Q8_0"])
    convert.add_argument("--keep-f16", action="store_true")
    verify = sub.add_parser("verify", help="Vérifier les artefacts déjà produits")
    verify.add_argument("--merged", type=Path, required=True)
    verify.add_argument("--gguf", type=Path, required=True)
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "preflight":
            print(json.dumps(adapter_preflight(args.adapter, args.base), ensure_ascii=False, indent=2))
        elif args.command == "merge":
            merge_adapter(args.adapter, args.output, args.base, args.allow_cpu)
        elif args.command == "convert":
            convert_model(args.merged, args.output, args.llama_cpp, args.quant, args.keep_f16)
        elif args.command == "verify":
            print(json.dumps(verify_artifacts(args.merged, args.gguf), ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERREUR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
