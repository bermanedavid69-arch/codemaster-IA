#!/usr/bin/env python3
"""GPU, corpus, disk and checkpoint preflight executed inside Kaggle."""
from __future__ import annotations
import argparse, importlib.metadata, json, os, shutil, sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--dataset-dir",required=True)
    ap.add_argument("--output-dir",default="/kaggle/working/codemaster-lora")
    args=ap.parse_args()
    import importlib.util
    from importlib.metadata import PackageNotFoundError, version
    try:
        torchao_dist = version("torchao")
    except PackageNotFoundError:
        torchao_dist = None
    try:
        torchao_spec = importlib.util.find_spec("torchao")
    except (ImportError, ValueError) as exc:
        raise RuntimeError(f"Impossible de vérifier TorchAO : {exc}") from exc
    loaded_torchao = sorted(name for name in sys.modules if name == "torchao" or name.startswith("torchao."))
    if torchao_dist is not None or torchao_spec is not None or loaded_torchao:
        raise RuntimeError(f"TorchAO doit être absent : dist={torchao_dist!r}, spec={getattr(torchao_spec, 'origin', None)!r}, modules={loaded_torchao!r}")
    import packaging
    import torch
    root=Path(args.dataset_dir)
    data=root/"data"
    for name in ("train.jsonl","eval.jsonl","manifest.json"):
        if not (data/name).is_file():
            raise RuntimeError(f"Corpus incomplet : {data/name} absent.")
    counts={}
    for name in ("train.jsonl","eval.jsonl"):
        count=0
        with (data/name).open(encoding="utf-8") as f:
            for line_no,line in enumerate(f,1):
                if not line.strip(): continue
                item=json.loads(line)
                if not isinstance(item.get("messages"),list) or not item["messages"]:
                    raise RuntimeError(f"{name}:{line_no}: messages absent ou vide.")
                count+=1
        if count==0: raise RuntimeError(f"{name} est vide.")
        counts[name]=count
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA indisponible : aucun entraînement ne doit commencer.")
    props=torch.cuda.get_device_properties(0)
    if props.total_memory < 12*1024**3:
        raise RuntimeError(f"GPU trop petit : {props.total_memory/1024**3:.1f} GiB, minimum 12 GiB.")
    free_disk=shutil.disk_usage("/kaggle/working").free
    if free_disk < 10*1024**3:
        raise RuntimeError(f"Disque insuffisant : {free_disk/1024**3:.1f} GiB libres, minimum 10 GiB.")
    # Small real CUDA allocation catches a broken CUDA runtime before model download.
    probe=torch.zeros((1024,1024),device="cuda",dtype=torch.float16)
    torch.cuda.synchronize()
    del probe
    packages={}
    for name in ("transformers","datasets","peft","bitsandbytes","accelerate","safetensors","packaging"):
        try: packages[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            raise RuntimeError(f"Dépendance absente : {name}")
    try:
        import importlib.util
        if importlib.util.find_spec("torchao") is not None:
            raise RuntimeError("torchao est installé : conflit potentiel avec PEFT, arrêt préventif.")
    except ModuleNotFoundError:
        pass
    out=Path(args.output_dir); out.mkdir(parents=True,exist_ok=True)
    checkpoints=[]
    for state_file in Path("/kaggle/input").rglob("trainer_state.json"):
        cp=state_file.parent
        if cp.name.startswith("checkpoint-") and (cp/"optimizer.pt").is_file():
            try: step=int(json.loads(state_file.read_text(encoding="utf-8")).get("global_step",0))
            except Exception: continue
            checkpoints.append({"step":step,"path":str(cp)})
    report={"status":"passed","gpu":torch.cuda.get_device_name(0),
            "gpu_memory_gib":round(props.total_memory/1024**3,2),
            "free_disk_gib":round(free_disk/1024**3,2),"examples":counts,
            "packages":packages,"torchao":{"distribution":torchao_dist,"import_spec":None,"loaded_modules":loaded_torchao,"verified_absent":True},"resumable_checkpoints":len(checkpoints),
            "latest_checkpoint":max(checkpoints,key=lambda x:x["step"]) if checkpoints else None}
    (out/"preflight-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))

if __name__=="__main__":
    main()
