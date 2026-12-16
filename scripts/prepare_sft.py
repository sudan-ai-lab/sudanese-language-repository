import argparse
import json
import random
from pathlib import Path


def clean_str(val) -> str:
    return " ".join(str(val or "").split()).strip()


def norm_key(val: str) -> str:
    s = clean_str(val).lower()
    for a, b in [("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه")]:
        s = s.replace(a, b)
    return s


def extract_record(obj: dict) -> dict | None:
    term = clean_str(
        obj.get("term")
        or obj.get("word")
        or obj.get("headword")
        or obj.get("phrase")
        or obj.get("text")
    )
    meaning = clean_str(
        obj.get("meaning")
        or obj.get("gloss")
        or obj.get("definition")
        or obj.get("translation")
    )
    usage = clean_str(
        obj.get("usage") or obj.get("context") or "تُستخدم في الحديث اليومي السوداني"
    )
    example = clean_str(obj.get("example") or obj.get("sentence"))
    region = clean_str(obj.get("region") or "sudan_general")
    topic = clean_str(obj.get("topic") or obj.get("module") or "lexicon")

    if len(term) < 2 or not meaning:
        return None

    answer_parts = [f"المعنى: {meaning}."]
    if usage:
        u_clean = usage.removeprefix("يُستخدم في ").strip()
        answer_parts.append(f"الاستخدام: {u_clean}.")
    if example:
        answer_parts.append(f"مثال: {example}")

    instruction = f"اشرح معنى وكيفية استخدام المفردة أو العبارة السودانية التالية: «{term}»"
    if region and region != "sudan_general":
        instruction += f" (الإقليم: {region})"

    output_text = " ".join(answer_parts)

    return {
        "id": clean_str(obj.get("id")) or f"sft-{abs(hash(norm_key(term))) % 10**9}",
        "term": term,
        "topic": topic,
        "region": region,
        "instruction": instruction,
        "input": "",
        "output": output_text,
        "messages": [
            {"role": "user", "content": instruction},
            {"role": "assistant", "content": output_text},
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Prepare SFT dataset from SLR public JSONL files.")
    parser.add_argument("--input-dir", default="data/public", help="Directory containing public JSONL files")
    parser.add_argument("--output-dir", default="data/processed", help="Directory for SFT train/val outputs")
    parser.add_argument("--val-ratio", type=float, default=0.1, help="Validation split ratio")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    in_dir = Path(args.input_dir)
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    seen = set()
    samples = []

    for p in sorted(in_dir.glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            rec = extract_record(obj)
            if not rec:
                continue
            key = norm_key(rec["term"])
            if key in seen:
                continue
            seen.add(key)
            samples.append(rec)

    rng = random.Random(args.seed)
    rng.shuffle(samples)

    val_size = max(1, int(len(samples) * args.val_ratio)) if len(samples) > 10 else 0
    val_samples = samples[:val_size]
    train_samples = samples[val_size:]

    train_path = out_dir / "sft_train.jsonl"
    val_path = out_dir / "sft_val.jsonl"

    with train_path.open("w", encoding="utf-8") as f:
        for row in train_samples:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    with val_path.open("w", encoding="utf-8") as f:
        for row in val_samples:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"إجمالي العينات الفريدة الجاهزة لـ SFT: {len(samples)}")
    print(f"التدريب (sft_train.jsonl): {len(train_samples)} | التحقق (sft_val.jsonl): {len(val_samples)}")


if __name__ == "__main__":
    main()
