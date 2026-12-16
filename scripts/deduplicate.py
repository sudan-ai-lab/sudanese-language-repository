import argparse
import json
import re
from pathlib import Path
from typing import Any


def normalize_text(text: str) -> str:
    """توحيد النص العربي لتسهيل اكتشاف التكرار اللفظي وشبه المكرر."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"[^\w\s\u0600-\u06FF]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def extract_primary_text(rec: dict[str, Any]) -> str:
    """استخراج النص الأساسي للسجل بغض النظر عن اختلاف اسم الحقل."""
    for key in ("term", "word", "phrase", "text", "meaning", "translation"):
        val = rec.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            rec["_line_no"] = line_no
            records.append(rec)
    return records


def deduplicate_records(
    existing_records: list[dict[str, Any]],
    candidate_records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """فصل السجلات الفريدة عن السجلات المكررة مقارنة بالسجلات الحالية والسابقة ضمن الدفعة."""
    seen_ids: set[str] = set()
    seen_texts: set[str] = set()

    for rec in existing_records:
        rec_id = str(rec.get("id", "")).strip()
        if rec_id:
            seen_ids.add(rec_id)
        norm = normalize_text(extract_primary_text(rec))
        if norm:
            seen_texts.add(norm)

    unique_out: list[dict[str, Any]] = []
    duplicates_out: list[dict[str, Any]] = []

    for rec in candidate_records:
        clean_rec = {k: v for k, v in rec.items() if not k.startswith("_")}
        rec_id = str(clean_rec.get("id", "")).strip()
        norm = normalize_text(extract_primary_text(clean_rec))

        is_dup_id = bool(rec_id and rec_id in seen_ids)
        is_dup_text = bool(norm and norm in seen_texts)

        if is_dup_id or is_dup_text:
            duplicates_out.append({
                "reason": "duplicate_id" if is_dup_id else "duplicate_normalized_text",
                "record": clean_rec,
            })
        else:
            if rec_id:
                seen_ids.add(rec_id)
            if norm:
                seen_texts.add(norm)
            unique_out.append(clean_rec)

    return unique_out, duplicates_out


def main() -> None:
    parser = argparse.ArgumentParser(description="Detect duplicate or near-duplicate SLR JSONL records.")
    parser.add_argument("--input", required=True, help="Path to candidate JSONL file")
    parser.add_argument("--public-dir", default="data/public", help="Directory containing existing public JSONL files")
    parser.add_argument("--output", default=None, help="Optional path to save deduplicated JSONL output")
    parser.add_argument("--dupes-output", default=None, help="Optional path to save detected duplicates report")
    args = parser.parse_args()

    existing: list[dict[str, Any]] = []
    pub_dir = Path(args.public_dir)
    if pub_dir.exists():
        for p in sorted(pub_dir.glob("*.jsonl")):
            existing.extend(load_jsonl(p))

    candidates = load_jsonl(Path(args.input))
    unique_recs, dup_recs = deduplicate_records(existing, candidates)

    print(f"Total candidates : {len(candidates)}")
    print(f"Unique records   : {len(unique_recs)}")
    print(f"Duplicates found : {len(dup_recs)}")

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with out_path.open("w", encoding="utf-8") as f:
            for item in unique_recs:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        print(f"Saved unique records to: {out_path}")

    if args.dupes_output:
        dup_path = Path(args.dupes_output)
        dup_path.parent.mkdir(parents=True, exist_ok=True)
        with dup_path.open("w", encoding="utf-8") as f:
            for item in dup_recs:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        print(f"Saved duplicates report to: {dup_path}")


if __name__ == "__main__":
    main()
