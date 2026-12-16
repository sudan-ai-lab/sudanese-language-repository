import argparse
import json
import os
from pathlib import Path
from typing import Any


def pick_field(rec: dict[str, Any], keys: tuple[str, ...]) -> str:
    for k in keys:
        val = rec.get(k)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def build_sft_rows(records: list[dict[str, Any]], include_messages: bool = True) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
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
        output_text = "\n".join(answer_parts)

        row: dict[str, Any] = {
            "instruction": instruction,
            "input": term,
            "output": output_text,
        }

        if include_messages:
            row["messages"] = [
                {
                    "role": "system",
                    "content": "أنت مساعد لغوي متخصص في اللهجة السودانية (apd) لمستودع SLR المفتوح.",
                },
                {"role": "user", "content": instruction},
                {"role": "assistant", "content": output_text},
            ]

        rows.append(row)

    return rows


def main() -> None:
    default_tmp = str(Path(os.environ.get("PREFIX", ".")) / "tmp" / "slr_sft_train.jsonl")
    parser = argparse.ArgumentParser(description="Convert SLR public JSONL records into SFT JSONL dataset.")
    parser.add_argument("--public-dir", default="data/public", help="Directory with public JSONL files")
    parser.add_argument("--output", default=default_tmp, help="Output SFT JSONL file path")
    parser.add_argument("--no-messages", action="store_true", help="Omit chat messages field from output rows")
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

    sft_rows = build_sft_rows(all_records, include_messages=not args.no_messages)
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for row in sft_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Loaded {len(all_records)} public records -> generated {len(sft_rows)} SFT training rows at {out_path}")


if __name__ == "__main__":
    main()
