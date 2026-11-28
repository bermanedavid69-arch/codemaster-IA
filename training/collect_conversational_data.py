from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

SOURCES = [
    {
        "id": "angeluriot/french_instruct",
        "revision": "main",
        "license": "MIT",
        "kind": "french_instruct",
    },
    {
        "id": "CATIE-AQ/everyday-conversations-llama3.1-2k-in-french",
        "revision": "main",
        "license": "Apache-2.0",
        "kind": "messages",
    },
]

EXCLUDED_SOURCES = {
    "OpenAssistant/oasst1": (
        "Apache-2.0; French subset already represented inside French Instruct "
        "(255 documents), so a second import would be redundant."
    ),
    "DailyDialog": (
        "CC BY-NC-SA 4.0; kept out of the general training corpus because it "
        "imposes non-commercial and share-alike conditions."
    ),
    "OpenLLM-France/Claire-Dialogue-French-0.1": (
        "CC BY-NC-SA 4.0 and gated access requiring acceptance of conditions; "
        "not imported into the general corpus."
    ),
    "FrancophonIA/french-conversational": (
        "Movie-subtitle dataset (2.88 GB) has no clear dataset license in its "
        "card; excluded pending rights confirmation."
    ),
}


def clean_text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"\s+", " ", value).strip()


def convert_record(row: dict, kind: str) -> list[dict] | None:
    conversation = row.get("conversation") if kind == "french_instruct" else row.get("messages")
    if not isinstance(conversation, list):
        return None

    messages = []
    for turn in conversation:
        if not isinstance(turn, dict):
            continue
        role = str(turn.get("role", "")).strip().casefold()
        content = clean_text(turn.get("text", turn.get("content", "")))
        if role not in {"user", "assistant"} or not content:
            continue
        if messages and messages[-1]["role"] == role:
            messages[-1]["content"] += "\n" + content
        else:
            messages.append({"role": role, "content": content})

    if len(messages) < 2 or messages[0]["role"] != "user" or messages[-1]["role"] != "assistant":
        return None
    for index, message in enumerate(messages):
        if message["role"] != ("user" if index % 2 == 0 else "assistant"):
            return None
        if len(message["content"]) < 2:
            return None

    context = clean_text(row.get("context", "")) if kind == "french_instruct" else ""
    if context:
        messages[0]["content"] = "Contexte : " + context + "\n\n" + messages[0]["content"]
    return messages


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("training/data/collected_external"))
    parser.add_argument("--max-records-per-source", type=int, default=0, help="0 = all eligible conversations")
    args = parser.parse_args()

    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit("Dependency missing: install datasets==3.6.0") from exc

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output = args.output_dir / "conversations_fr_external.jsonl"
    seen = set()
    counts = Counter()
    source_counts = {}

    with output.open("w", encoding="utf-8", newline="\n") as handle:
        for source in SOURCES:
            source_id = source["id"]
            print(f"Downloading {source_id} ({source['license']})", flush=True)
            dataset = load_dataset(source_id, revision=source["revision"], split="train")
            kept_for_source = 0
            for row in dataset:
                counts[f"{source_id}:downloaded"] += 1
                if source["kind"] == "french_instruct":
                    author = str(row.get("author", "")).casefold()
                    style = str(row.get("style", "")).casefold()
                    if author != "human" and style not in {"human", "human-style"}:
                        counts[f"{source_id}:filtered_nonhuman"] += 1
                        continue
                else:
                    author = "dataset"
                    style = "synthetic_everyday_dialogue"

                messages = convert_record(row, source["kind"])
                if messages is None:
                    counts[f"{source_id}:invalid"] += 1
                    continue
                serialized = json.dumps(messages, ensure_ascii=False, sort_keys=True)
                digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
                if digest in seen:
                    counts[f"{source_id}:duplicate"] += 1
                    continue
                seen.add(digest)
                record = {
                    "messages": messages,
                    "metadata": {
                        "source": source_id,
                        "source_revision": source["revision"],
                        "license": source["license"],
                        "author": author or None,
                        "style": style or None,
                        "conversation_turns": len(messages) // 2,
                    },
                }
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                kept_for_source += 1
                counts[f"{source_id}:kept"] += 1
                if args.max_records_per_source and kept_for_source >= args.max_records_per_source:
                    break
            source_counts[source_id] = kept_for_source

    manifest = {
        "corpus_revision": "conversational-fr-v2",
        "output": str(output),
        "total_examples": sum(source_counts.values()),
        "source_counts": source_counts,
        "counts": dict(counts),
        "excluded_sources_and_reasons": EXCLUDED_SOURCES,
        "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "deduplication": "SHA-256 of normalized complete role/content conversation across all imported sources",
        "validation": "non-empty alternating user/assistant messages, user first, assistant last",
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2), flush=True)
    if manifest["total_examples"] < 1000:
        raise RuntimeError(f"Insufficient eligible data: {manifest['total_examples']} conversations")


if __name__ == "__main__":
    main()
