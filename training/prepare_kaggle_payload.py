from __future__ import annotations
import argparse, json, shutil
from pathlib import Path
from check_dataset_quality import validate_quality

ROOT = Path(__file__).resolve().parent
TRAINING_FILES = ("train_qlora.py", "merge_adapter.py", "prepare_dataset.py", "check_dataset_quality.py")

def prepare(username: str, output: Path) -> Path:
    if not username or "/" in username or "\\" in username:
        raise ValueError("Nom d'utilisateur Kaggle invalide.")
    pilot = ROOT / "data" / "pilot"
    validate_quality(pilot)
    if output.exists():
        shutil.rmtree(output)
    data_dir = output / "data"
    data_dir.mkdir(parents=True)
    for name in ("train.jsonl", "eval.jsonl", "manifest.json"):
        shutil.copy2(pilot / name, data_dir / name)
    for name in TRAINING_FILES:
        shutil.copy2(ROOT / name, output / name)
    metadata = {
        "title": "CodeMaster Private Training Data",
        "id": f"{username}/codemaster-training-data-v2",
        "licenses": [{"name": "other"}],
        "description": "Private CodeMaster pilot corpus and QLoRA training scripts. Private use only; do not redistribute.",
    }
    (output / "dataset-metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Dataset pilote privé préparé : {output}")
    return output

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.username, args.output)
