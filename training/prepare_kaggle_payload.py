from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from check_dataset_quality import validate_quality

ROOT = Path(__file__).resolve().parent
TRAINING_FILES = (
    "train_qlora.py",
    "merge_adapter.py",
    "prepare_dataset.py",
    "check_dataset_quality.py",
    "merge_training_data.py",
)


def prepare(username: str, output: Path) -> Path:
    if not username or "/" in username or "\\" in username:
        raise ValueError("Nom d'utilisateur Kaggle invalide.")
    validate_quality(ROOT / "data")
    if output.exists():
        shutil.rmtree(output)
    data_dir = output / "data"
    data_dir.mkdir(parents=True)
    shutil.copy2(ROOT / "data" / "eval.jsonl", data_dir / "eval.jsonl")
    # Sources nécessaires à la reconstruction déterministe du corpus sur Kaggle.
    for source_name in ("train.jsonl", "deep_dark_web_navigation_enriched_100.jsonl", "corpus_manifest.json", "cybersecurity_hacking_series_01_1000_part1.jsonl", "cybersecurity_hacking_series_01_1000_part2.jsonl", "cybersecurity_hacking_series_02_1000_part1.jsonl", "cybersecurity_hacking_series_02_1000_part2.jsonl", "cybersecurity_hacking_series_03_1000_part1.jsonl", "cybersecurity_hacking_series_03_1000_part2.jsonl", "cybersecurity_hacking_series_04_1000_part1.jsonl", "cybersecurity_hacking_series_04_1000_part2.jsonl", "cybersecurity_hacking_series_05_1000_part1.jsonl", "cybersecurity_hacking_series_05_1000_part2.jsonl", "cybersecurity_hacking_series_06_1000_part1.jsonl", "cybersecurity_hacking_series_06_1000_part2.jsonl", "cybersecurity_hacking_series_07_1000_part1.jsonl", "cybersecurity_hacking_series_07_1000_part2.jsonl", "cybersecurity_hacking_series_08_1000_part1.jsonl", "cybersecurity_hacking_series_08_1000_part2.jsonl", "cybersecurity_hacking_series_09_1000_part1.jsonl", "cybersecurity_hacking_series_09_1000_part2.jsonl", "cybersecurity_hacking_series_10_1000_part1.jsonl", "cybersecurity_hacking_series_10_1000_part2.jsonl"):
        shutil.copy2(ROOT / "data" / source_name, data_dir / source_name)
    for shard in sorted((ROOT / "data").glob("merged_training_*.jsonl")):
        shutil.copy2(shard, data_dir / shard.name)
    for filename in TRAINING_FILES:
        shutil.copy2(ROOT / filename, output / filename)

    metadata = {
        "title": "CodeMaster Private Training Data",
        "id": f"{username}/codemaster-training-data",
        "licenses": [{"name": "other"}],
        "description": (
            "Private training corpus and training scripts owned by the CodeMaster project owner. "
            "All rights reserved. Private use only; do not redistribute."
        ),
    }
    (output / "dataset-metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Dataset privé préparé : {output}")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.username, args.output)
