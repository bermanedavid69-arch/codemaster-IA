from __future__ import annotations
import os
from pathlib import Path
from check_dataset_quality import validate_quality

ROOT = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("CODEMASTER_DATA_DIR", str(ROOT / "data" / "pilot")))

def main() -> None:
    result = validate_quality(DATA_DIR)
    print(
        "Préparation validée sans modifier les sources : "
        f"{result['train_examples']} exemples train et {result['eval_examples']} eval."
    )

if __name__ == "__main__":
    main()
