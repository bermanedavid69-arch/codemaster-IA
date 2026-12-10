# CodeMaster University Course Library Toolkit

This toolkit bootstraps and audits the `Cours CodeMaster` library. It deliberately separates public course discovery, direct-file downloading, document extraction, retrieval indexing, and fine-tuning dataset authoring.

## Safety and integrity

- Only download direct file URLs explicitly entered in `manifest.csv`; landing pages are not downloaded as course files.
- Record the source URL, SHA-256, MIME type, size, retrieval time, declared license, and training-use status.
- `UNKNOWN` or `REVIEW_REQUIRED` licenses are not eligible for fine-tuning ingestion.
- Do not bypass logins, paywalls, rate limits, robots restrictions, or access controls.
- Do not treat a downloaded document as proof that CodeMaster learned its contents.
- The toolkit never starts model training or changes the model weights.

## Setup

From the repository root:

```bash
python -m venv .venv
# Windows CMD
.venv\\Scripts\\activate.bat
pip install -r tools/course_library/requirements.txt
```

## Commands

```bash
python tools/course_library/pipeline.py init
python tools/course_library/pipeline.py audit
python tools/course_library/pipeline.py download
python tools/course_library/pipeline.py extract
```

Edit `manifest.csv` before `download`. Each row must contain a direct `download_url`, a unique `id`, a supported file format, and a reviewed license. `training_use` must be explicitly set to `ALLOWED` before extracted material can be considered for training.

`extract` creates source-grounded text chunks for RAG, not synthetic Q&A. Fine-tuning examples must be authored or transformed only where the license permits, checked for correctness, and split by source/course before augmentation to prevent leakage.

## Status

This is an initial, non-destructive toolkit. It does not claim the full course collection or curriculum is complete. See the generated `Cours CodeMaster/` reports for actual counts and blockers.
