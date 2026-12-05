import json, os, shutil, subprocess, sys
out, user = sys.argv[1], os.environ["KAGGLE_USERNAME"]
os.makedirs(out, exist_ok=True)
shutil.copy("training/practice/practice_engine.py", out + "/practice_kernel.py")
best = user + "/codemaster-best-model"
has = subprocess.run(["kaggle", "datasets", "status", best], capture_output=True).returncode == 0
meta = {"id": user + "/codemaster-practice", "title": "CodeMaster practice", "code_file": "practice_kernel.py",
        "language": "python", "kernel_type": "script", "is_private": True, "enable_gpu": True, "enable_internet": True,
        "dataset_sources": [best] if has else [], "competition_sources": [], "kernel_sources": []}
json.dump(meta, open(out + "/kernel-metadata.json", "w"), indent=2)
