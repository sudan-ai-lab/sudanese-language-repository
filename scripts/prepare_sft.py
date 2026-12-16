import argparse
import os
import json
from pathlib import Path
from typing import Any


def pick_field(rec: dict[str, Any], keys: tuple[str, ...]) -> str:
    for k in keys:
        val = rec.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def build_sft_rows(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    seen_pairs: set[tuple[str, str]] = set()

    for rec in records:
        term = pick_field(rec, ("term", "raw_text", "word", "phrase", "text"))
        meaning = pick_field(rec, ("meaning", "translation_text", "gloss", "definition"))
        if not term or not meaning:
            continue

        region = pick_field(rec, ("region_label", "region")) or "sudan_general"
        module = pick_field(rec, ("module",)) or "lexicon"
        example = pick_field(rec, ("example", "context", "usage_example"))

        key = (term, meaning)
        if key in seen_pairs:
            continue
        seen_pairs.add(key)

        instruction = f"اشرح معنى واستخدام المفردة أو العبارة السودانية التالية ({region} · {module}): {term}"
        answer_parts = [f"المعنى: {meaning}"]
        if example:
            answer_parts.append(f"مثال سياقي: {example}")

        rows.append({
            "instruction": instruction,
            "input": term,
            "output": "\n".join(answer_parts),
        })

    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert SLR public JSONL records into SFT JSONL dataset.")
    parser.add_argument("--public-dir", default="data/public", help="Directory with public JSONL files")
    default_tmp = str(Path(os.environ.get("PREFIX", ".")) / "tmp" / "slr_sft_train.jsonl")
    parser.add_argument("--output", default=default_tmp, help="Output SFT JSONL file path")
    args = parser.parse_args()

    pub_dir = Path(args.public_dir)
    all_records: list[dict[str, Any]] = []
    if pub_dir.exists():
        for path in sorted(pub_dir.glob("*.jsonl")):
            with path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    all_records.append(json.loads(line))

    sft_rows = build_sft_rows(all_records)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for row in sft_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Loaded {len(all_records)} public records -> generated {len(sft_rows)} SFT training rows at {out_path}")


if __name__ == "__main__":
    main()
