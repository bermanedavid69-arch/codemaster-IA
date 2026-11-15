from __future__ import annotations
import argparse, json, shutil
from pathlib import Path
from check_dataset_quality import validate_quality
from pipeline_checks import (
    DATASET_SLUG, PROTECTED_MIN_COUNTS, REQUIRED_SCRIPTS, verify_dataset_contents,
)

ROOT = Path(__file__).resolve().parent
TRAINING_FILES = tuple(REQUIRED_SCRIPTS)
# Le titre doit produire exactement le slug de l'identifiant (kaggle_sync.slugify) :
# « CodeMaster Training Data » -> codemaster-training-data.
DATASET_TITLE = "CodeMaster Training Data"

def prepare(username: str, output: Path) -> Path:
    if not username or "/" in username or "\\" in username:
        raise ValueError("Nom d'utilisateur Kaggle invalide.")
    pilot = ROOT / "data" / "pilot"
    validate_quality(pilot, protected=PROTECTED_MIN_COUNTS)
    if output.exists():
        shutil.rmtree(output)
    data_dir = output / "data"
    data_dir.mkdir(parents=True)
    for name in ("train.jsonl", "eval.jsonl", "manifest.json"):
        shutil.copy2(pilot / name, data_dir / name)
    if (pilot / "quality_report.md").is_file():
        shutil.copy2(pilot / "quality_report.md", data_dir / "quality_report.md")
    for name in TRAINING_FILES:
        shutil.copy2(ROOT / name, output / name)
    metadata = {
        "title": DATASET_TITLE,
        "id": f"{username}/{DATASET_SLUG}",
        "licenses": [{"name": "other"}],
        "description": "Private CodeMaster pilot corpus and QLoRA training scripts. Private use only; do not redistribute.",
    }
    (output / "dataset-metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = verify_dataset_contents(output)
    print(f"Dataset pilote privé préparé : {output}")
    print(f"Vérifié localement : {summary['train_examples']} train, {summary['eval_examples']} eval, "
          f"{summary['protected_in_train']} exemples d'outils, empreinte {summary['fingerprint'][:12]}…")
    return output

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.username, args.output)
