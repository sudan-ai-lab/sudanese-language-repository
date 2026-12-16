import hashlib
import json
import random
import re
from pathlib import Path

PUBLIC_DIR = Path("data/public")
OUT_DIR = Path("data/processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)

DERIVED_PATTERN = re.compile(r"(\s*\([^)]+\)|\s*\[[^\]]+\]|\s*—\s*.+)$")


def norm(text: str) -> str:
    return " ".join(str(text or "").split()).strip().lower()


def is_derived_term(term: str) -> bool:
    return bool(DERIVED_PATTERN.search(str(term or "").strip()))


def build_qa_pair(row: dict) -> tuple[str, str]:
    term = str(row.get("term") or row.get("word") or "").strip()
    meaning = str(row.get("meaning") or "").strip()
    usage = str(row.get("usage") or "").strip()
    topic = str(row.get("topic") or "عام").strip()
    example = str(row.get("example") or "").strip()

    digest = hashlib.md5(norm(term).encode("utf-8")).hexdigest()
    variant = int(digest[:4], 16) % 4

    if variant == 0:
        instruction = f"ما معنى الكلمة أو العبارة السودانية «{term}»؟ وكيف تُستخدم في الكلام؟"
        parts = [f"معنى «{term}» في اللهجة السودانية: {meaning}."]
        if usage:
            parts.append(f"موضع الاستخدام: {usage}.")
        if example:
            parts.append(f"مثال سوداني: «{example}».")
    elif variant == 1:
        instruction = f"اشرح باختصار دلالة «{term}» ضمن مجال ({topic}) في اللهجة السودانية مع مثال."
        parts = [f"في سياق ({topic})، تشير «{term}» إلى: {meaning}."]
        if example:
            parts.append(f"مثال من الحديث اليومي: «{example}».")
        if usage:
            parts.append(f"وتُقال عادةً {usage}.")
    elif variant == 2:
        instruction = f"كيف يوظف السودانيون تعبير «{term}» في حياتهم اليومية؟"
        parts = [f"يُستخدم تعبير «{term}» للدلالة على {meaning}."]
        if usage:
            parts.append(f"السياق الشائع: {usage}.")
        if example:
            parts.append(f"كقولهم: «{example}».")
    else:
        instruction = f"أعطني تعريفاً واضحاً ومثالاً عملياً للمفردة السودانية: {term}"
        parts = [f"التعريف: {meaning}."]
        if usage:
            parts.append(f"الاستخدام: {usage}.")
        if example:
            parts.append(f"المثال: «{example}».")

    return instruction, "\n".join(parts)


def main():
    seen = set()
    records = []
    core_count = 0
    derived_count = 0

    for path in sorted(PUBLIC_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue

            term = str(obj.get("term") or obj.get("word") or "").strip()
            meaning = str(obj.get("meaning") or "").strip()
            if not term or not meaning:
                continue

            key = norm(term)
            if key in seen:
                continue
            seen.add(key)

            if is_derived_term(term):
                derived_count += 1
            else:
                core_count += 1

            instruction, output = build_qa_pair(obj)
            records.append({
                "id": obj.get("id", ""),
                "term": term,
                "topic": obj.get("topic", "عام"),
                "is_derived": is_derived_term(term),
                "instruction": instruction,
                "output": output,
                "messages": [
                    {"role": "user", "content": instruction},
                    {"role": "assistant", "content": output},
                ],
            })

    rng = random.Random(42)
    rng.shuffle(records)

    val_size = max(1, int(len(records) * 0.10))
    val_records = records[:val_size]
    train_records = records[val_size:]

    train_path = OUT_DIR / "sft_train.jsonl"
    val_path = OUT_DIR / "sft_val.jsonl"

    train_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in train_records) + "\n",
        encoding="utf-8",
    )
    val_path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in val_records) + "\n",
        encoding="utf-8",
    )

    print(f"إجمالي العينات الفريدة الجاهزة لـ SFT: {len(records)}")
    print(f"المفردات الأساسية المستقلة: {core_count} | الصيغ السياقية الموسّعة: {derived_count}")
    print(f"التدريب (sft_train.jsonl): {len(train_records)} | التحقق (sft_val.jsonl): {len(val_records)}")


if __name__ == "__main__":
    main()
