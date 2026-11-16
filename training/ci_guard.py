#!/usr/bin/env python3
"""CodeMaster CI/Kaggle preflight guard. Never prints credentials."""
from __future__ import annotations
import argparse, json, os, shutil, subprocess, sys, time, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def run(cmd, *, timeout=90, allow_missing=False, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            p = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
        except FileNotFoundError:
            if allow_missing:
                return 127, "command not installed"
            raise
        except subprocess.TimeoutExpired as exc:
            if attempt < attempts:
                time.sleep(5 * attempt)
                continue
            raise RuntimeError(f"Commande expirée après {timeout}s : {cmd[0]}") from exc
        if p.returncode == 0:
            return p.returncode, p.stdout.strip()
        output = p.stdout[-4000:]
        transient = any(term in output.lower() for term in (
            "temporarily unavailable", "connection reset", "connection timed out",
            "gateway timeout", "service unavailable", "too many requests", "429", "502", "503", "504"
        ))
        if transient and attempt < attempts:
            time.sleep(5 * attempt)
            continue
        raise RuntimeError(f"Commande échouée ({p.returncode}) : {' '.join(cmd)}\\n{output}")
    raise RuntimeError(f"Commande échouée après {attempts} tentatives : {cmd[0]}")
def repo_guard():
    required = [
        ".github/workflows/train-kaggle.yml",
        ".github/workflows/recover-training.yml",
        ".github/workflows/validate-training.yml",
        ".github/workflows/recover-lora-gguf.yml",
        "training/train_qlora.py",
        "training/merge_adapter.py",
        "training/kaggle_kernel/train.py",
        "training/kaggle_kernel/preflight.py",
        "training/promote_best_model.py",
        "training/test_promote_best_model.py",
        "training/test_merge_adapter_guard.py",
    ]
    missing = [p for p in required if not (ROOT / p).is_file()]
    if missing:
        raise RuntimeError("Fichiers requis absents : " + ", ".join(missing))
    try:
        import yaml
    except ImportError as exc:
        raise RuntimeError("PyYAML requis pour valider les workflows.") from exc
    workflows = {}
    for name in required[:4]:
        path = ROOT / name
        try:
            workflows[name] = yaml.safe_load(path.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RuntimeError(f"YAML invalide dans {name}: {exc}") from exc
    train = workflows[".github/workflows/train-kaggle.yml"]
    jobs = train.get("jobs") or {}
    if "train" not in jobs:
        raise RuntimeError("Le workflow Kaggle ne contient plus le job train.")
    workflow_source = (ROOT / ".github/workflows/train-kaggle.yml").read_text(encoding="utf-8")
    if "UNKNOWN_POLLS" not in workflow_source or "Trois réponses Kaggle consécutives" not in workflow_source:
        raise RuntimeError("Surveillance Kaggle sans limite de réponses inconnues : risque de blocage jusqu'au timeout.")
    steps = jobs["train"].get("steps") or []
    step_names = [str(s.get("name", "")) for s in steps]
    for expected in ("Check Kaggle credentials", "Install Kaggle CLI",
                     "Configure ephemeral Kaggle credentials",
                     "Restore persistent training checkpoint",
                     "Check GPU allocation and submit only when no session is active",
                     "Download and verify model artifacts",
                     "Persist resumable checkpoint for the next GPU session"):
        if expected not in step_names:
            raise RuntimeError(f"Étape de garde absente du workflow : {expected}")
    source = (ROOT / "training/kaggle_kernel/train.py").read_text(encoding="utf-8")
    for token in ("torch.cuda.is_available()", "optimizer.pt", "trainer_state.json", "preflight.py"):
        if token not in source:
            raise RuntimeError(f"Protection Kaggle manquante dans train.py : {token}")
    promotion = (ROOT / "training/promote_best_model.py").read_text(encoding="utf-8")
    if "candidate.get(\"training_complete\") is not True" not in promotion:
        raise RuntimeError("Promotion non protégée : un entraînement incomplet pourrait devenir champion.")
    promotion_tests = (ROOT / "training/test_promote_best_model.py").read_text(encoding="utf-8")
    if "test_incomplete_training_is_never_promoted" not in promotion_tests:
        raise RuntimeError("Test de non-promotion des checkpoints incomplets absent.")
    merge = (ROOT / "training/merge_adapter.py").read_text(encoding="utf-8")
    merge_lines = merge.splitlines()
    guard_lines = [index for index, line in enumerate(merge_lines) if line == "_remove_unsupported_torchao()"]
    guard_position = guard_lines[-1] if guard_lines else -1
    torch_position = next((index for index, line in enumerate(merge_lines) if line == "import torch"), -1)
    peft_position = next((index for index, line in enumerate(merge_lines) if line == "from peft import PeftModel"), -1)
    if min(guard_position, torch_position, peft_position) < 0 or not (guard_position < torch_position and guard_position < peft_position):
        raise RuntimeError("L’appel autonome du garde TorchAO doit précéder les imports torch et PEFT dans merge_adapter.py.")
    constraints = (ROOT / "training/constraints-kaggle.txt").read_text(encoding="utf-8")
    for pin in ("transformers==4.57.6", "peft==0.19.0", "accelerate==1.12.0", "bitsandbytes==0.50.2", "datasets==3.6.0"):
        if pin not in constraints:
            raise RuntimeError("Version Kaggle non figée ou incorrecte : " + pin)
    for token in ("merge_and_unload(safe_merge=True)", "torch.isfinite", "check_model = AutoModelForCausalLM.from_pretrained(", "check_model(**prompt)", "check_model.generate("):
        if token not in merge:
            raise RuntimeError(f"Vérification de fusion absente : {token}")
    recovery = workflows[".github/workflows/recover-lora-gguf.yml"]
    recovery_source = (ROOT / ".github/workflows/recover-lora-gguf.yml").read_text(encoding="utf-8")
    for token in ("pip", "uninstall", "-y", "torchao", "PeftModel.from_pretrained", "adapter_config.json", "adapter_model.*", "max_new_tokens=12"):
        if token not in recovery_source:
            raise RuntimeError("Protection manquante dans recover-lora-gguf.yml : " + token)
    if "workflow_dispatch" not in recovery:
        raise RuntimeError("Le workflow de récupération doit rester lançable manuellement.")
    print(json.dumps({"guard":"repo","status":"passed","checked_files":len(required),
                      "workflow_steps":len(step_names)}, ensure_ascii=False))

def kaggle_guard():
    username = os.getenv("KAGGLE_USERNAME", "").strip()
    token = os.getenv("KAGGLE_API_TOKEN", "").strip()
    if not username or not token:
        raise RuntimeError("KAGGLE_USERNAME ou KAGGLE_API_TOKEN absent (valeur masquée).")
    if shutil.which("kaggle") is None:
        raise RuntimeError("Kaggle CLI introuvable.")
    _, version = run(["kaggle", "--version"])
    # Authenticated read-only call; never echo credentials or config.
    _, identity = run(["kaggle", "kernels", "list", "--mine", "--page", "1"])
    print(json.dumps({"guard":"kaggle","status":"authenticated",
                      "cli":version,"account_check":"passed"}, ensure_ascii=False))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=("repo","kaggle"),required=True)
    args=parser.parse_args()
    (repo_guard if args.mode=="repo" else kaggle_guard)()

if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"CODEMASTER_GUARD_FAILURE: {exc}",file=sys.stderr)
        raise SystemExit(2)
