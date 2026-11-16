from __future__ import annotations

import argparse
import json
import math
import shutil
from pathlib import Path


def read_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"Fichier requis absent : {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def valid_model(folder: Path) -> bool:
    return (
        (folder / "config.json").is_file()
        and any(folder.glob("*.safetensors"))
    )


def compare(candidate: dict, incumbent: dict | None) -> tuple[bool, str]:
    score = candidate.get("eval_loss")
    if not isinstance(score, (int, float)) or not math.isfinite(score):
        return False, "candidate_eval_loss_missing_or_invalid"
    if not candidate.get("eval_dataset_sha256") or not candidate.get("base_model"):
        return False, "candidate_comparison_metadata_missing"
    if incumbent is None:
        return True, "initial_champion"
    if incumbent.get("base_model") != candidate.get("base_model"):
        return False, "base_model_mismatch_requires_controlled_benchmark"
    if incumbent.get("eval_dataset_sha256") != candidate.get("eval_dataset_sha256"):
        return False, "evaluation_set_changed_requires_controlled_benchmark"
    old_score = incumbent.get("eval_loss")
    if not isinstance(old_score, (int, float)) or not math.isfinite(old_score):
        return False, "incumbent_score_missing_or_invalid"
    if score >= old_score - 0.001:
        return False, "incumbent_remains_better_or_candidate_gain_too_small"
    return True, "candidate_has_lower_eval_loss"


def decide(candidate: dict, incumbent: dict | None) -> tuple[bool, str]:
    if candidate.get("training_complete") is not True:
        return False, "training_incomplete_checkpoint_saved_for_resume"
    return compare(candidate, incumbent)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--username", required=True)
    args = parser.parse_args()

    candidate_root = args.candidate
    candidate_manifest = read_json(candidate_root / "codemaster-training-manifest.json")
    candidate_model = candidate_root / "codemaster-merged"
    candidate_adapter = candidate_root / "codemaster-lora"
    if not valid_model(candidate_model):
        raise RuntimeError("Candidate refusé : modèle fusionné incomplet.")
    if not (candidate_adapter / "adapter_config.json").is_file() or not any(candidate_adapter.glob("adapter_model.*")):
        raise RuntimeError("Candidate refusé : adaptateur LoRA incomplet.")

    incumbent_manifest_path = args.registry / "best-model-manifest.json"
    incumbent = read_json(incumbent_manifest_path) if incumbent_manifest_path.is_file() else None
    promote, reason = decide(candidate_manifest, incumbent)

    result = {
        "promoted": promote,
        "reason": reason,
        "candidate_eval_loss": candidate_manifest.get("eval_loss"),
        "incumbent_eval_loss": incumbent.get("eval_loss") if incumbent else None,
        "eval_dataset_sha256": candidate_manifest.get("eval_dataset_sha256"),
    }
    if promote:
        if args.output.exists():
            shutil.rmtree(args.output)
        merged_out = args.output / "best-model" / "merged"
        adapter_out = args.output / "best-model" / "adapter"
        shutil.copytree(candidate_model, merged_out)
        shutil.copytree(candidate_adapter, adapter_out)
        (args.output / "best-model-manifest.json").write_text(
            json.dumps(candidate_manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        metadata = {
            "title": "CodeMaster AI Best Model Registry",
            "id": f"{args.username}/codemaster-best-model",
            "licenses": [{"name": "other"}],
            "description": "Private registry containing only the best validated CodeMaster model. Do not redistribute.",
        }
        (args.output / "dataset-metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    result_path = args.output.parent / "promotion-result.json"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    result_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
