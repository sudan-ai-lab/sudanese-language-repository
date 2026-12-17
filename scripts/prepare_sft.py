import hashlib
import json
import random
import re
from pathlib import Path

PUBLIC_DIR = Path("data/public")
PROCESSED_DIR = Path("data/processed")
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

RELATIONS_FILE = PROCESSED_DIR / "lexical_relations.jsonl"
TRAIN_FILE = PROCESSED_DIR / "sft_train.jsonl"
VAL_FILE = PROCESSED_DIR / "sft_val.jsonl"


def normalize_term(text: str) -> str:
    text = str(text or "")
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = re.sub(r"[إأآا]", "ا", text)
    text = text.replace("ى", "ي").replace("ة", "ه")
    return " ".join(text.split()).strip().lower()


def load_entries() -> list[dict]:
    entries = []
    seen = set()
    for path in sorted(PUBLIC_DIR.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except Exception:
                continue
            term = str(row.get("term") or row.get("word") or "").strip()
            meaning = str(row.get("meaning") or "").strip()
            if not term or not meaning:
                continue
            key = normalize_term(term)
            if not key or key in seen:
                continue
            seen.add(key)

            rec_id = str(row.get("id") or "").strip()
            usage = str(row.get("usage") or "").strip()
            topic = str(row.get("topic") or "عام").strip()
            example = str(row.get("example") or "").strip()
            is_derived = bool(row.get("is_derived", False)) or ("slr-var" in rec_id or "var" in rec_id)

            entries.append({
                "id": rec_id or f"slr-{len(entries)+1:05d}",
                "term": term,
                "norm_term": key,
                "meaning": meaning,
                "usage": usage,
                "topic": topic,
                "example": example,
                "is_derived": is_derived,
            })
    return entries


def load_relations() -> dict[str, list[dict]]:
    rel_map: dict[str, list[dict]] = {}
    if not RELATIONS_FILE.exists():
        return rel_map
    for line in RELATIONS_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except Exception:
            continue
        key = normalize_term(row.get("term") or "")
        related = row.get("related") or []
        if key and isinstance(related, list) and related:
            rel_map[key] = related
    return rel_map


def build_single_sample(entry: dict) -> dict:
    term = entry["term"]
    meaning = entry["meaning"]
    usage = entry["usage"] or "في الحديث السوداني اليومي"
    topic = entry["topic"]
    example = entry["example"]

    digest = hashlib.md5(f"{entry['id']}:{term}".encode("utf-8")).hexdigest()
    variant = int(digest[:4], 16) % 4

    if variant == 0:
        instruction = f"ما معنى الكلمة أو العبارة السودانية «{term}»؟ وكيف تُستخدم في الكلام؟"
    elif variant == 1:
        instruction = f"اشرح دلالة التعبير السوداني «{term}» في مجال ({topic}) وأعطِ مثالاً واقعياً."
    elif variant == 2:
        instruction = f"متى يستعمل السودانيون عبارة «{term}» وما المقصود بها؟"
    else:
        instruction = f"عرّف المفردة أو المثل السوداني «{term}» ووضّح سياق استعماله."

    lines = [
        f"معنى «{term}» في اللهجة السودانية: {meaning}.",
        f"موضع الاستخدام: {usage}.",
    ]
    if example:
        lines.append(f"مثال سوداني: «{example}».")

    output = "\n".join(lines)
    return {
        "id": entry["id"],
        "term": term,
        "topic": topic,
        "sample_type": "definition_usage",
        "is_derived": entry["is_derived"],
        "instruction": instruction,
        "output": output,
        "messages": [
            {"role": "user", "content": instruction},
            {"role": "assistant", "content": output},
        ],
    }


def build_relational_sample(entry: dict, by_norm: dict[str, dict], rel_list: list[dict]) -> dict | None:
    for rel_item in rel_list:
        other_norm = normalize_term(rel_item.get("term") or "")
        other = by_norm.get(other_norm)
        if not other or other["norm_term"] == entry["norm_term"]:
            continue

        term_a = entry["term"]
        term_b = other["term"]
        instruction = (
            f"ما العلاقة الدلالية أو السياقية بين التعبير السوداني «{term_a}» "
            f"والتعبير السوداني «{term_b}»؟ وكيف يتشابهان أو يختلفان في الاستعمال؟"
        )
        output = (
            f"يتقارب التعبيران السودانيان «{term_a}» و«{term_b}» ضمن مجال «{entry['topic']}» من حيث الدلالة العامة أو السياق.\n"
            f"• «{term_a}»: يعني ({entry['meaning']})، ويُستخدم {entry['usage'] or 'في السياقات اليومية'}.\n"
            f"• «{term_b}»: يعني ({other['meaning']})، ويُستخدم {other['usage'] or 'في السياقات اليومية'}."
        )
        return {
            "id": f"{entry['id']}--rel--{other['id']}",
            "term": f"{term_a} | {term_b}",
            "topic": entry["topic"],
            "sample_type": "lexical_relation",
            "is_derived": entry["is_derived"] or other["is_derived"],
            "instruction": instruction,
            "output": output,
            "messages": [
                {"role": "user", "content": instruction},
                {"role": "assistant", "content": output},
            ],
        }
    return None


def main():
    entries = load_entries()
    rel_map = load_relations()
    by_norm = {e["norm_term"]: e for e in entries}

    samples = []
    rel_count = 0
    for entry in entries:
        samples.append(build_single_sample(entry))
        rel_list = rel_map.get(entry["norm_term"])
        if rel_list:
            rel_sample = build_relational_sample(entry, by_norm, rel_list)
            if rel_sample:
                samples.append(rel_sample)
                rel_count += 1

    rng = random.Random(42)
    rng.shuffle(samples)

    val_size = max(1, int(len(samples) * 0.10))
    val_samples = samples[:val_size]
    train_samples = samples[val_size:]

    with TRAIN_FILE.open("w", encoding="utf-8") as f:
        for s in train_samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    with VAL_FILE.open("w", encoding="utf-8") as f:
        for s in val_samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    core_count = sum(1 for e in entries if not e["is_derived"])
    derived_count = sum(1 for e in entries if e["is_derived"])

    print(f"إجمالي المدخلات الفريدة: {len(entries)} (أساسية مستقلة: {core_count} | سياقية موسّعة: {derived_count})")
    print(f"عينات العلاقات الدلالية المولّدة: {rel_count}")
    print(f"إجمالي عينات SFT النهائية: {len(samples)} | التدريب: {len(train_samples)} | التحقق: {len(val_samples)}")


if __name__ == "__main__":
    main()
